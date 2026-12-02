"""名单核验业务层：导入建作业、查询、运行/取消、行结果与 trace 读取。

职责边界：文件解析、脏行标记、作业与行结果落库；判定逻辑在规则内核与执行器。
导入期发现缺公司名的脏行直接标 ``UNABLE + INPUT_NAME_MISSING``（FR-01 逐行容错）。
"""

from __future__ import annotations

import csv
import io
from datetime import UTC, date, datetime
from pathlib import Path
from typing import Any

from fastapi import UploadFile
from sqlalchemy import update
from sqlalchemy.ext.asyncio import AsyncSession

from app.common.enums import RET
from app.core.base_schema import AuthSchema, PageResultSchema
from app.core.exceptions import CustomException
from app.core.logger import logger
from app.utils.common_util import search_to_dict
from app.utils.excel_util import ExcelUtil

from .config import ALLOWED_SUFFIXES, MAX_FILE_SIZE, MAX_IMPORT_ROWS, RULE_VERSION
from .crud import VerifyJobCRUD, VerifyRowCRUD, VerifyTraceCRUD
from .kernel.reasons import ReasonCode
from .model import VerifyJobModel
from .schema import (
    VerifyJobOutSchema,
    VerifyJobQueryParam,
    VerifyRowOutSchema,
    VerifyRowQueryParam,
    VerifyTraceOutSchema,
)
from .stream import publish


def _normalize_header(value: object) -> str:
    """表头归一：去空白/下划线/连字符并转小写，兼容中英文列名。"""
    return str(value).strip().lower().replace(" ", "").replace("_", "").replace("-", "")


_NAME_HEADERS = {
    _normalize_header(item)
    for item in ("name", "company_name", "legal_name", "ent_name", "公司名称", "企业名称", "公司名", "名称")
}
_COUNTRY_HEADERS = {
    _normalize_header(item)
    for item in ("country", "jurisdiction", "国家", "辖区", "国家/地区", "国家地区")
}


def _pick_column(headers: list[str], candidates: set[str]) -> str | None:
    """按归一化表头匹配出真实列名；找不到返回 None。"""
    for header in headers:
        if header and _normalize_header(header) in candidates:
            return header
    return None


def _clean_text(value: Any) -> str:
    """单元格值转字符串：None → 空串，整数型 float 去掉 ``.0``。"""
    if value is None:
        return ""
    if isinstance(value, float) and value.is_integer():
        value = int(value)
    return str(value).strip()


def _read_csv(contents: bytes) -> tuple[list[str], list[tuple[int, dict[str, Any]]]]:
    """解析 CSV：首行为表头，返回（表头, [(源文件行号, 行字典)]）。"""
    text: str | None = None
    for encoding in ("utf-8-sig", "gb18030"):
        try:
            text = contents.decode(encoding)
            break
        except UnicodeDecodeError:
            continue
    if text is None:
        raise CustomException(msg="文件编码无法识别，请使用 UTF-8 编码的 CSV", code=RET.UNPROCESSABLE_ENTITY.code)

    try:
        reader = csv.reader(io.StringIO(text))
        header_values = next(reader, None)
        if header_values is None:
            return [], []
        headers = [str(item).strip() for item in header_values]
        rows: list[tuple[int, dict[str, Any]]] = []
        for row_no, values in enumerate(reader, start=2):
            record = {header: values[index] for index, header in enumerate(headers) if header and index < len(values)}
            rows.append((row_no, record))
        return headers, rows
    except csv.Error as exc:
        logger.warning("CSV 解析失败: {}", exc)
        raise CustomException(msg="CSV 解析失败，请检查文件格式", code=RET.UNPROCESSABLE_ENTITY.code) from exc


async def _read_xlsx(contents: bytes) -> tuple[list[str], list[tuple[int, dict[str, Any]]]]:
    """解析 XLSX：复用底座 ExcelUtil（线程池内解析），返回（表头, [(源文件行号, 行字典)]）。"""
    try:
        records = await ExcelUtil.aread_excel_to_dicts(contents)
    except Exception as exc:
        logger.warning("XLSX 解析失败: {}", exc)
        raise CustomException(msg="XLSX 解析失败，请检查文件格式", code=RET.UNPROCESSABLE_ENTITY.code) from exc

    headers: list[str] = []
    for record in records:
        for key in record:
            if key not in headers:
                headers.append(key)
    rows = [(index + 2, record) for index, record in enumerate(records)]
    return headers, rows


def _parse_records(
    headers: list[str], rows: list[tuple[int, dict[str, Any]]]
) -> list[tuple[int, str, str | None]]:
    """把原始行收敛为 (行号, 公司名, 国家)；缺名行保留，空行跳过。"""
    name_key = _pick_column(headers, _NAME_HEADERS)
    if not name_key:
        raise CustomException(
            msg="文件缺少公司名称列（支持 name / company_name / 公司名称 / 企业名称）",
            code=RET.UNPROCESSABLE_ENTITY.code,
        )
    country_key = _pick_column(headers, _COUNTRY_HEADERS)
    parsed: list[tuple[int, str, str | None]] = []
    for row_no, record in rows:
        raw_name = _clean_text(record.get(name_key))[:255]
        raw_country = _clean_text(record.get(country_key)) if country_key else ""
        if not raw_name and not raw_country:
            continue
        country = raw_country.upper()
        # 超长辖区视为异常值，按“未知辖区”处理（不阻断整行导入）
        if len(country) > 10:
            country = ""
        parsed.append((row_no, raw_name, country or None))

    if not parsed:
        raise CustomException(msg="文件中没有有效数据", code=RET.UNPROCESSABLE_ENTITY.code)
    if len(parsed) > MAX_IMPORT_ROWS:
        raise CustomException(
            msg=f"单次导入不能超过 {MAX_IMPORT_ROWS} 行，请拆分文件后重试",
            code=RET.UNPROCESSABLE_ENTITY.code,
        )
    return parsed


class VerifyService:
    """名单核验服务。"""

    def __init__(self, auth: AuthSchema, db: AsyncSession) -> None:
        self.auth = auth
        self.db = db

    async def create_job(self, file: UploadFile, name: str | None, data_date: date | None) -> VerifyJobOutSchema:
        """上传名单并创建作业（PENDING），行结果同步落库。"""
        filename = file.filename or ""
        suffix = Path(filename).suffix.lower()
        if suffix not in ALLOWED_SUFFIXES:
            raise CustomException(msg="仅支持 .csv 或 .xlsx 文件", code=RET.UNPROCESSABLE_ENTITY.code)

        contents = await file.read()
        if not contents:
            raise CustomException(msg="上传文件为空", code=RET.UNPROCESSABLE_ENTITY.code)
        if len(contents) > MAX_FILE_SIZE:
            raise CustomException(msg="文件超过 10MB 限制，请压缩或拆分后重试", code=RET.UNPROCESSABLE_ENTITY.code)

        if suffix == ".csv":
            headers, rows = _read_csv(contents)
        else:
            headers, rows = await _read_xlsx(contents)

        parsed = _parse_records(headers, rows)

        job_name = (name or "").strip() or Path(filename).stem.strip() or "未命名作业"
        job = await VerifyJobCRUD(self.auth, self.db).create(
            {
                "name": job_name[:255],
                "status": "PENDING",
                "total_rows": len(parsed),
                "data_date": data_date,
                "rule_version": RULE_VERSION,
                "run_mode": "fresh",
            }
        )

        now = datetime.now(UTC)
        row_dicts = [
            {
                "job_id": job.id,
                "row_no": row_no,
                "raw_name": raw_name,
                "raw_country": country,
                "verdict": None if raw_name else "UNABLE",
                "reason_code": None if raw_name else ReasonCode.INPUT_NAME_MISSING,
                "decided_at": None if raw_name else now,
            }
            for row_no, raw_name, country in parsed
        ]
        await VerifyRowCRUD(self.auth, self.db).create_bulk(row_dicts)

        return VerifyJobOutSchema.model_validate(job)

    async def page_job(
        self,
        page_no: int,
        page_size: int,
        search: VerifyJobQueryParam | None = None,
        order_by: list[dict] | None = None,
    ) -> PageResultSchema[VerifyJobOutSchema]:
        """分页查询作业。"""
        return await VerifyJobCRUD(self.auth, self.db).page(
            offset=(page_no - 1) * page_size,
            limit=page_size,
            order_by=order_by or [{"id": "desc"}],
            search=search_to_dict(search),
            out_schema=VerifyJobOutSchema,
        )

    async def detail_job(self, id: int) -> VerifyJobOutSchema:
        """获取作业详情。"""
        job = await VerifyJobCRUD(self.auth, self.db).get_or_404(id=id, msg="作业不存在")
        return VerifyJobOutSchema.model_validate(job)

    async def page_rows(
        self,
        page_no: int,
        page_size: int,
        search: VerifyRowQueryParam,
        order_by: list[dict] | None = None,
    ) -> PageResultSchema[VerifyRowOutSchema]:
        """分页查询行结果，支持按结论/原因码/公司名筛选。"""
        return await VerifyRowCRUD(self.auth, self.db).page(
            offset=(page_no - 1) * page_size,
            limit=page_size,
            order_by=order_by or [{"row_no": "asc"}],
            search=search_to_dict(search),
            out_schema=VerifyRowOutSchema,
        )

    async def row_trace(self, id: int) -> list[VerifyTraceOutSchema]:
        """读取单行 trace（step_no 升序）；行不存在返回 404。"""
        await VerifyRowCRUD(self.auth, self.db).get_or_404(id=id, msg="行结果不存在")
        traces = await VerifyTraceCRUD(self.auth, self.db).list_by_row(id)
        return [VerifyTraceOutSchema.model_validate(trace) for trace in traces]

    async def run_job(self, id: int, mode: str) -> VerifyJobOutSchema:
        """把 PENDING 作业原子置为 RUNNING；后台执行器由 controller 调度。

        首次运行仅允许 ``fresh``：当前没有 trace，replay 无从重放（409 REPLAY_MISMATCH 语义）。
        """
        job = await VerifyJobCRUD(self.auth, self.db).get_or_404(id=id, msg="作业不存在")
        if job.status != "PENDING":
            raise CustomException(msg="仅 PENDING 状态的作业可运行，终态重跑请新建作业", code=RET.CONFLICT.code)
        if mode != "fresh":
            raise CustomException(msg="首次运行必须为 fresh（当前无 trace 可 replay）", code=RET.CONFLICT.code)

        result = await self.db.execute(
            update(VerifyJobModel)
            .where(
                VerifyJobModel.id == id,
                VerifyJobModel.status == "PENDING",
                VerifyJobModel.is_deleted.is_(False),
            )
            .values(status="RUNNING", run_mode="fresh", cancel_requested=False, finished_at=None)
        )
        if result.rowcount != 1:
            raise CustomException(msg="作业状态已变化，请刷新后重试", code=RET.CONFLICT.code)

        # 先构造响应，再提交 RUNNING 供后台执行器读取；提交后不再访问 ORM 对象。
        job.status = "RUNNING"
        job.run_mode = "fresh"
        job.cancel_requested = False
        job.finished_at = None
        result_dict = VerifyJobOutSchema.model_validate(job)
        await self.db.commit()
        return result_dict

    async def cancel_job(self, id: int) -> VerifyJobOutSchema:
        """取消作业：PENDING 直接终态；RUNNING 置协作式取消标志，由执行器在检查点停止。"""
        job = await VerifyJobCRUD(self.auth, self.db).get_or_404(id=id, msg="作业不存在")
        if job.status in {"DONE", "FAILED", "CANCELLED"}:
            raise CustomException(msg="作业已结束，无法取消", code=RET.CONFLICT.code)

        values: dict[str, Any] = {"cancel_requested": True}
        expected_status = job.status
        cancelled_at: datetime | None = None
        if job.status == "PENDING":
            cancelled_at = datetime.now(UTC)
            values.update({"status": "CANCELLED", "finished_at": cancelled_at})

        result = await self.db.execute(
            update(VerifyJobModel)
            .where(
                VerifyJobModel.id == id,
                VerifyJobModel.status == expected_status,
                VerifyJobModel.is_deleted.is_(False),
            )
            .values(**values)
        )
        if result.rowcount != 1:
            raise CustomException(msg="作业状态已变化，请刷新后重试", code=RET.CONFLICT.code)

        job.cancel_requested = True
        if cancelled_at is not None:
            job.status = "CANCELLED"
            job.finished_at = cancelled_at
        result_dict = VerifyJobOutSchema.model_validate(job)
        await self.db.commit()
        await publish("job.cancel_requested", id)
        if cancelled_at is not None:
            await publish("job.finished", id, status="CANCELLED", elapsed_ms=0)
        return result_dict
