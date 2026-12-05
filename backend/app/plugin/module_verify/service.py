"""名单核验业务层（M3）：导入建作业、词法判定、列表与详情查询。

M3 的判定在导入请求内同步完成（无 run/cancel 接口，M4 再引入执行器）；
每行独立落库，坏行给原因码而不丢弃，单行失败不连累整批。
"""

from __future__ import annotations

import asyncio
import csv
import io
import re
import time
from dataclasses import dataclass
from datetime import UTC, date, datetime
from pathlib import Path
from typing import Any

from fastapi import UploadFile
from openpyxl import load_workbook
from sqlalchemy.ext.asyncio import AsyncSession

from app.common.enums import RET
from app.core.base_schema import AuthSchema, PageResultSchema
from app.core.exceptions import CustomException
from app.core.logger import logger
from app.plugin.module_verify.adapters.reference_data import (
    INDEX_FILE,
    DatasetMeta,
    ReferenceDataAdapter,
    get_reference_adapter,
)
from app.plugin.module_verify.config import get_verify_settings
from app.plugin.module_verify.crud import VerifyDatasetCRUD, VerifyJobCRUD, VerifyRowCRUD
from app.plugin.module_verify.kernel import reasons
from app.plugin.module_verify.kernel.decide import Decision, Thresholds, decide
from app.plugin.module_verify.kernel.match import Candidate, rank_candidates
from app.plugin.module_verify.model import VerifyDatasetModel, VerifyJobModel, VerifyRowModel, VerifyTraceModel
from app.plugin.module_verify.schema import (
    VerifyJobDetailOutSchema,
    VerifyJobOutSchema,
    VerifyJobQueryParam,
    VerifyRowOutSchema,
    VerifyRowQueryParam,
)
from app.utils.common_util import search_to_dict, uuid4_str

MAX_FILE_BYTES = 10 * 1024 * 1024
MAX_ROWS = 10_000
SUPPORTED_SUFFIXES = {".csv", ".xlsx"}
_CHUNK_SIZE = 256 * 1024
_EVIDENCE_TOP_CANDIDATES = 5

_HEADER_ALIASES: dict[str, frozenset[str]] = {
    "name": frozenset(
        {
            "公司名称",
            "企业名称",
            "公司名",
            "名称",
            "entityname",
            "entitylegalname",
            "companyname",
            "legalname",
            "name",
        }
    ),
    "country": frozenset(
        {
            "国家",
            "辖区",
            "国家地区",
            "国家或地区",
            "country",
            "jurisdiction",
            "entitylegaljurisdiction",
            "legaljurisdiction",
            "countrycode",
        }
    ),
}


@dataclass(frozen=True, slots=True)
class ParsedRow:
    """导入行：只保留判定所需字段，row_no 为源文件行号（表头为第 1 行）。"""

    row_no: int
    raw_name: str
    raw_country: str | None


@dataclass(frozen=True, slots=True)
class RowDecision:
    """判定结果 + 落库依据。"""

    decision: Decision
    evidence: dict[str, Any]


def _normalize_header(cell: Any) -> str:
    text = str(cell or "").strip().casefold()
    return re.sub(r"[^0-9a-z\u4e00-\u9fff]", "", text)


def _detect_header(cells: list[Any]) -> tuple[int, int | None]:
    """定位公司名列与辖区列；缺公司名列直接报错，不猜列序。"""
    normalized = [_normalize_header(cell) for cell in cells]
    name_index = next((index for index, value in enumerate(normalized) if value in _HEADER_ALIASES["name"]), None)
    if name_index is None:
        raise CustomException(
            msg="未识别到公司名称列，表头需包含：公司名称/企业名称/name/legalname 等",
            code=RET.PARAMERR.code,
        )
    country_index = next((index for index, value in enumerate(normalized) if value in _HEADER_ALIASES["country"]), None)
    return name_index, country_index


def _too_many_rows() -> CustomException:
    return CustomException(msg=f"单次最多导入 {MAX_ROWS} 行", code=RET.PARAMERR.code)


def _decode_csv(content: bytes) -> str:
    for encoding in ("utf-8-sig", "gb18030"):
        try:
            return content.decode(encoding)
        except UnicodeDecodeError:
            continue
    raise CustomException(msg="文件编码不支持，请使用 UTF-8 或 GB18030", code=RET.PARAMERR.code)


def _parse_csv(content: bytes) -> list[ParsedRow]:
    text = _decode_csv(content)
    try:
        dialect = csv.Sniffer().sniff(text[:4096], delimiters=",;\t|")
    except csv.Error:
        dialect = csv.excel

    parsed: list[ParsedRow] = []
    name_index: int | None = None
    country_index: int | None = None
    for line_no, cells in enumerate(csv.reader(io.StringIO(text), dialect), start=1):
        if name_index is None:
            name_index, country_index = _detect_header(cells)
            continue
        if not any(str(cell or "").strip() for cell in cells):
            continue  # 整行空白不算数据行
        if len(parsed) >= MAX_ROWS:
            raise _too_many_rows()
        raw_name = str(cells[name_index] or "").strip() if name_index < len(cells) else ""
        raw_country = ""
        if country_index is not None and country_index < len(cells):
            raw_country = str(cells[country_index] or "").strip()
        parsed.append(ParsedRow(row_no=line_no, raw_name=raw_name, raw_country=raw_country or None))

    if name_index is None:
        raise CustomException(msg="文件为空或缺少表头", code=RET.PARAMERR.code)
    return parsed


def _parse_xlsx(content: bytes) -> list[ParsedRow]:
    try:
        workbook = load_workbook(io.BytesIO(content), read_only=True, data_only=True)
    except CustomException:
        raise
    except Exception as exc:  # noqa: BLE001 - 统一转为可读的导入错误
        logger.warning("XLSX 解析失败: {}", exc)
        raise CustomException(msg="Excel 文件解析失败，请确认文件未损坏", code=RET.PARAMERR.code) from exc

    parsed: list[ParsedRow] = []
    name_index: int | None = None
    country_index: int | None = None
    try:
        sheet = workbook.active
        for line_no, cells in enumerate(sheet.iter_rows(values_only=True), start=1):
            values = ["" if cell is None else str(cell) for cell in cells]
            if name_index is None:
                name_index, country_index = _detect_header(values)
                continue
            if not any(value.strip() for value in values):
                continue
            if len(parsed) >= MAX_ROWS:
                raise _too_many_rows()
            raw_name = values[name_index].strip() if name_index < len(values) else ""
            raw_country = values[country_index].strip() if country_index is not None and country_index < len(values) else ""
            parsed.append(ParsedRow(row_no=line_no, raw_name=raw_name, raw_country=raw_country or None))
    finally:
        workbook.close()

    if name_index is None:
        raise CustomException(msg="文件为空或缺少表头", code=RET.PARAMERR.code)
    return parsed


def _parse_date(version: str | None) -> date | None:
    if not version:
        return None
    for pattern in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d"):
        try:
            return datetime.strptime(version, pattern).date()
        except ValueError:
            continue
    return None


def _evaluate_rows(
    rows: list[ParsedRow],
    adapter: ReferenceDataAdapter,
    thresholds: Thresholds,
    candidate_limit: int,
) -> list[RowDecision]:
    """纯计算：检索候选 → 打分排序 → 三档判定。在线程中执行，避免阻塞事件循环。"""
    results: list[RowDecision] = []
    for item in rows:
        entities = adapter.search(item.raw_name, item.raw_country, limit=candidate_limit)
        candidates = [
            Candidate(lei=entity.lei, name=entity.name, jurisdiction=entity.jurisdiction, source="lexical")
            for entity in entities
        ]
        scored = rank_candidates(item.raw_name, candidates)
        decision = decide(item.raw_name, item.raw_country, scored, thresholds)
        evidence = {
            "thresholds": {
                "auto": thresholds.auto,
                "multi": thresholds.multi,
                "gap": thresholds.gap,
                "max_candidates": thresholds.max_candidates,
            },
            "candidate_count": len(scored),
            "top_candidates": [
                {
                    "lei": entry.candidate.lei,
                    "name": entry.candidate.name,
                    "jurisdiction": entry.candidate.jurisdiction,
                    "score": entry.score,
                    "source": entry.candidate.source,
                }
                for entry in scored[:_EVIDENCE_TOP_CANDIDATES]
            ],
        }
        results.append(RowDecision(decision=decision, evidence=evidence))
    return results


class VerifyJobService:
    """作业服务：导入、判定、查询。"""

    def __init__(self, auth: AuthSchema, db: AsyncSession) -> None:
        self.auth = auth
        self.db = db

    # ── 导入 ──────────────────────────────────────────────────────────

    async def _read_upload(self, file: UploadFile) -> bytes:
        suffix = Path(file.filename or "").suffix.lower()
        if suffix not in SUPPORTED_SUFFIXES:
            raise CustomException(msg="仅支持 .csv 与 .xlsx 文件", code=RET.PARAMERR.code)
        chunks: list[bytes] = []
        total = 0
        while True:
            chunk = await file.read(_CHUNK_SIZE)
            if not chunk:
                break
            total += len(chunk)
            if total > MAX_FILE_BYTES:
                raise CustomException(msg="文件超过 10MB 上限", code=RET.PARAMERR.code)
            chunks.append(chunk)
        if total == 0:
            raise CustomException(msg="文件为空", code=RET.PARAMERR.code)
        return b"".join(chunks)

    async def _parse_upload(self, file: UploadFile) -> list[ParsedRow]:
        content = await self._read_upload(file)
        suffix = Path(file.filename or "").suffix.lower()
        parsed = _parse_csv(content) if suffix == ".csv" else _parse_xlsx(content)
        if not parsed:
            raise CustomException(msg="文件没有可导入的数据行", code=RET.PARAMERR.code)
        return parsed

    async def _ensure_dataset(self, meta: DatasetMeta, data_dir: Path) -> VerifyDatasetModel:
        """按 dataset_id 幂等落数据清单，作业与导出的版本字段可回指。"""
        dataset_crud = VerifyDatasetCRUD(self.auth, self.db)
        existing = await dataset_crud.get(dataset_id=meta.dataset_id)
        if existing is not None:
            return existing
        model = VerifyDatasetModel(
            dataset_id=meta.dataset_id,
            name=meta.name,
            source=meta.source,
            version=meta.version,
            snapshot_path=str(data_dir / INDEX_FILE),
            checksum=meta.checksum,
            record_count=meta.record_count,
            indexed_count=meta.indexed_count,
            jurisdictions=list(meta.jurisdictions),
            truth_source=meta.truth_source,
            labeler="GLEIF",
            reviewer="n/a",
            license=meta.license,
            status="active",
        )
        self.db.add(model)
        await self.db.flush()
        return model

    async def create(self, *, file: UploadFile, name: str | None = None) -> VerifyJobOutSchema:
        """导入名单并同步完成词法判定；单行坏数据落原因码，不中断整批。"""
        parsed = await self._parse_upload(file)
        settings = get_verify_settings()
        adapter = get_reference_adapter(settings.data_path)
        if adapter is None:
            raise CustomException(
                msg="参考数据快照缺失，请先构建 GLEIF 快照",
                code=RET.CONFLICT.code,
                data={"reason_code": reasons.DATA_SOURCE_UNAVAILABLE},
            )
        meta = adapter.meta()
        thresholds = Thresholds(
            auto=settings.auto_threshold,
            multi=settings.multi_threshold,
            gap=settings.auto_gap,
            max_candidates=settings.max_candidates,
        )

        started = time.perf_counter()
        decisions = await asyncio.to_thread(_evaluate_rows, parsed, adapter, thresholds, settings.candidate_limit)
        elapsed_ms = int((time.perf_counter() - started) * 1000)
        now = datetime.now(UTC)
        dataset = await self._ensure_dataset(meta, settings.data_path)

        job_name = (name or "").strip() or Path(file.filename or "未命名作业").stem or "未命名作业"
        job = VerifyJobModel(
            name=job_name[:255],
            status="DONE",
            total_rows=len(parsed),
            data_source=meta.source,
            data_date=_parse_date(meta.version),
            data_version=meta.version,
            dataset_version=dataset.dataset_id,
            rule_version=settings.rule_version,
            index_version=meta.version,
            config_snapshot={**settings.snapshot(), "candidate_limit": settings.candidate_limit},
            run_mode="fresh",
            created_id=self.auth.user.id or None,
            finished_at=now,
            elapsed_ms=elapsed_ms,
        )
        self.db.add(job)
        await self.db.flush()

        rows: list[VerifyRowModel] = []
        trace_ids: list[str] = []
        for item, result in zip(parsed, decisions, strict=True):
            trace_id = uuid4_str()
            trace_ids.append(trace_id)
            rows.append(
                VerifyRowModel(
                    job_id=job.id,
                    row_no=item.row_no,
                    raw_name=item.raw_name[:255],
                    raw_country=item.raw_country,
                    verdict=result.decision.verdict,
                    reason_code=result.decision.reason_code,
                    status="COMPLETED",
                    lei=result.decision.lei,
                    matched_name=result.decision.matched_name,
                    matched_jurisdiction=result.decision.matched_jurisdiction,
                    score=result.decision.score,
                    candidate_source=result.decision.candidate_source,
                    rule_version=settings.rule_version,
                    data_source=meta.source,
                    data_version=meta.version,
                    index_version=meta.version,
                    dataset_version=dataset.dataset_id,
                    trace_id=trace_id,
                    attempt_no=1,
                    max_attempts=reasons.ROW_MAX_ATTEMPTS,
                    evidence=result.evidence,
                    decided_at=now,
                )
            )
        self.db.add_all(rows)
        await self.db.flush()

        # 规则阶段 trace：M3 只有 DECIDE 一步，M4 在同一 trace_id 下追加 Agent 步骤
        self.db.add_all(
            [
                VerifyTraceModel(
                    trace_id=trace_ids[index],
                    job_id=job.id,
                    row_id=rows[index].id,
                    attempt_no=1,
                    step_no=1,
                    iteration=1,
                    phase="decide",
                    decided_by="rule",
                    decision={
                        "verdict": decisions[index].decision.verdict,
                        "reason_code": decisions[index].decision.reason_code,
                        "score": decisions[index].decision.score,
                    },
                    verdict_attempt=False,
                )
                for index in range(len(rows))
            ]
        )
        await self.db.flush()
        await self.db.refresh(job)
        logger.info("作业导入完成：job_id={} rows={} elapsed_ms={} dataset={}", job.id, len(rows), elapsed_ms, dataset.dataset_id)
        return VerifyJobOutSchema.model_validate(job)

    # ── 查询 ──────────────────────────────────────────────────────────

    async def page(
        self,
        page_no: int,
        page_size: int,
        search: VerifyJobQueryParam | None,
        order_by: list[dict[str, str]] | None = None,
    ) -> PageResultSchema[VerifyJobOutSchema]:
        return await VerifyJobCRUD(self.auth, self.db).page(
            offset=(page_no - 1) * page_size,
            limit=page_size,
            order_by=order_by or [{"created_time": "desc"}],
            search=search_to_dict(search, {}),
            out_schema=VerifyJobOutSchema,
        )

    async def detail(self, id: int) -> VerifyJobDetailOutSchema:
        job_crud = VerifyJobCRUD(self.auth, self.db)
        job = await job_crud.get_or_404(id=id, msg="作业不存在")
        counts = await job_crud.count_verdicts(id)
        result = VerifyJobDetailOutSchema.model_validate(job)
        result.counts = counts
        result.decided_rows = sum(counts.values())
        return result

    async def row_page(
        self,
        page_no: int,
        page_size: int,
        search: VerifyRowQueryParam,
        order_by: list[dict[str, str]] | None = None,
    ) -> PageResultSchema[VerifyRowOutSchema]:
        await VerifyJobCRUD(self.auth, self.db).get_or_404(id=search.job_id, msg="作业不存在")
        return await VerifyRowCRUD(self.auth, self.db).page(
            offset=(page_no - 1) * page_size,
            limit=page_size,
            order_by=order_by or [{"row_no": "asc"}],
            search=search_to_dict(search, {}),
            out_schema=VerifyRowOutSchema,
        )
