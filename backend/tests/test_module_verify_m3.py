"""M3 首批接口测试：上传建作业、作业列表分页、作业详情。

覆盖 FR-01（CSV/xlsx 导入、逐行容错）、FR-09（列表筛选分页）、FR-10（权限）。
测试库为 conftest 提供的临时 SQLite + Mock Redis，不触碰开发库。
"""

from __future__ import annotations

import asyncio
import io
import json
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
from openpyxl import Workbook
from sqlalchemy import select

from app.config.setting import settings
from app.core.database import async_db_session
from app.plugin.module_verify.kernel import MatchIndex, decide
from app.plugin.module_verify.model import VerifyRowModel
from app.plugin.module_verify.stream import publish, verify_stream_manager

LOGIN_PATH = "/system/auth/login"


@pytest.fixture(autouse=True)
def _disable_operation_log() -> Iterator[None]:
    """关闭写接口的操作日志落库。

    OperationLogRoute 在 BackgroundTask 中另开连接写日志；SQLite 下会与请求事务
    争抢写锁并等待 busy_timeout（30s），导致测试串行变慢。日志落库本身由底座
    的日志测试覆盖，这里只验证业务接口。
    """
    original = settings.OPERATION_RECORD_METHOD
    settings.OPERATION_RECORD_METHOD = []
    yield
    settings.OPERATION_RECORD_METHOD = original


def _login(client, username: str, password: str) -> dict[str, str]:
    """登录并返回鉴权头。"""
    resp = client.post(LOGIN_PATH, data={"username": username, "password": password})
    assert resp.status_code == 200, f"{username} 登录失败: {resp.text}"
    return {"Authorization": f"Bearer {resp.json()['data']['access_token']}"}


def _admin_headers(client) -> dict[str, str]:
    return _login(client, "admin", "admin123")


def _csv_bytes(text: str) -> bytes:
    """带 BOM 的 UTF-8 CSV，贴近 Excel 实际导出。"""
    return text.encode("utf-8-sig")


def _xlsx_bytes(rows: list[list[Any]]) -> bytes:
    wb = Workbook()
    ws = wb.active
    for row in rows:
        ws.append(row)
    buffer = io.BytesIO()
    wb.save(buffer)
    wb.close()
    return buffer.getvalue()


def _create_job(
    client,
    headers: dict[str, str],
    name: str,
    content: bytes,
    filename: str = "名单.csv",
    data: dict[str, str] | None = None,
) -> dict[str, Any]:
    payload = {"name": name, **(data or {})}
    resp = client.post(
        "/verify/job",
        headers=headers,
        files={"file": (filename, content, "text/csv" if filename.endswith(".csv") else "application/octet-stream")},
        data=payload,
    )
    assert resp.status_code == 201, resp.text
    return resp.json()["data"]


# ---------------------------------------------------------------------------
# 导入与建作业
# ---------------------------------------------------------------------------


def test_create_job_from_csv(test_client) -> None:
    """CSV 建作业：中文表头、缺名行保留、可选国家列。"""
    headers = _admin_headers(test_client)
    content = _csv_bytes("公司名称,国家\n上海测试有限公司,CN\n,CN\n北京样例有限公司,\n")

    job = _create_job(
        test_client,
        headers,
        "M3 CSV 作业",
        content,
        data={"data_date": "2026-12-01"},
    )

    assert job["name"] == "M3 CSV 作业"
    assert job["status"] == "PENDING"
    assert job["total_rows"] == 3
    assert job["data_date"] == "2026-12-01"
    assert job["rule_version"] == "r1"
    assert job["run_mode"] == "fresh"
    assert job["uuid"]


def test_create_job_from_xlsx_uses_filename_as_name(test_client) -> None:
    """XLSX 建作业：未传名称时用文件名去扩展名。"""
    headers = _admin_headers(test_client)
    content = _xlsx_bytes([["name", "country"], ["Acme Ltd", "US"], ["Beta Co", ""]])

    job = _create_job(
        test_client,
        headers,
        "",
        content,
        filename="xlsx-test.xlsx",
    )

    assert job["name"] == "xlsx-test"
    assert job["total_rows"] == 2


async def test_import_marks_row_without_name_as_unable(test_client) -> None:
    """逐行容错：缺公司名的行标 UNABLE + INPUT_NAME_MISSING，其余行留待执行器判定。"""
    headers = _admin_headers(test_client)
    content = _csv_bytes("name,country\nAlpha Ltd,CN\n,CN\nGamma Ltd,CN\n")
    job = _create_job(test_client, headers, "M3 脏行作业", content)

    async with async_db_session() as db:
        rows = (
            await db.scalars(
                select(VerifyRowModel)
                .where(VerifyRowModel.job_id == job["id"])
                .order_by(VerifyRowModel.row_no.asc())
            )
        ).all()

    assert [row.verdict for row in rows] == [None, "UNABLE", None]
    assert rows[1].reason_code == "INPUT_NAME_MISSING"
    assert rows[1].raw_name == ""
    assert rows[1].decided_at is not None


def test_create_job_rejects_invalid_extension(test_client) -> None:
    headers = _admin_headers(test_client)
    resp = test_client.post(
        "/verify/job",
        headers=headers,
        files={"file": ("名单.txt", b"name\nAcme\n", "text/plain")},
    )
    assert resp.status_code == 422, resp.text
    assert resp.json()["success"] is False


def test_create_job_rejects_missing_name_column(test_client) -> None:
    headers = _admin_headers(test_client)
    resp = test_client.post(
        "/verify/job",
        headers=headers,
        files={"file": ("名单.csv", _csv_bytes("country\nCN\n"), "text/csv")},
    )
    assert resp.status_code == 422, resp.text


def test_create_job_rejects_empty_file(test_client) -> None:
    headers = _admin_headers(test_client)
    resp = test_client.post(
        "/verify/job",
        headers=headers,
        files={"file": ("empty.csv", b"", "text/csv")},
    )
    assert resp.status_code == 422, resp.text


def test_create_job_rejects_no_valid_rows(test_client) -> None:
    headers = _admin_headers(test_client)
    resp = test_client.post(
        "/verify/job",
        headers=headers,
        files={"file": ("empty.csv", _csv_bytes("公司名称,国家\n\n"), "text/csv")},
    )
    assert resp.status_code == 422, resp.text


# ---------------------------------------------------------------------------
# 列表与详情
# ---------------------------------------------------------------------------


def test_list_jobs_with_filter(test_client) -> None:
    """列表分页 + 名称模糊筛选。"""
    headers = _admin_headers(test_client)
    _create_job(test_client, headers, "列表筛选作业-唯一名", _csv_bytes("name\nAcme Ltd\n"))

    resp = test_client.get(
        "/verify/job",
        headers=headers,
        params={"page_no": 1, "page_size": 10, "name": "列表筛选作业-唯一名"},
    )
    assert resp.status_code == 200, resp.text
    body = resp.json()["data"]
    assert body["total"] == 1
    assert body["items"][0]["name"] == "列表筛选作业-唯一名"


def test_get_job_detail_and_not_found(test_client) -> None:
    headers = _admin_headers(test_client)
    job = _create_job(test_client, headers, "详情作业", _csv_bytes("name\nAcme Ltd\nBeta Ltd\n"))

    resp = test_client.get(f"/verify/job/{job['id']}", headers=headers)
    assert resp.status_code == 200, resp.text
    assert resp.json()["data"]["total_rows"] == 2

    missing = test_client.get("/verify/job/999999", headers=headers)
    assert missing.status_code == 404, missing.text


# ---------------------------------------------------------------------------
# 权限
# ---------------------------------------------------------------------------


def test_create_job_requires_permission(test_client) -> None:
    """普通用户没有 module_verify:job:create，直调上传接口应 403。"""
    headers = _login(test_client, "user", "123456")
    resp = test_client.post(
        "/verify/job",
        headers=headers,
        files={"file": ("名单.csv", _csv_bytes("name\nAcme Ltd\n"), "text/csv")},
    )
    assert resp.status_code == 403, resp.text


def test_list_jobs_requires_permission(test_client) -> None:
    """普通用户没有 module_verify:job:query，列表接口应 403。"""
    headers = _login(test_client, "user", "123456")
    resp = test_client.get("/verify/job", headers=headers)
    assert resp.status_code == 403, resp.text


# ---------------------------------------------------------------------------
# 运行 / 取消 / 行结果
# ---------------------------------------------------------------------------

_GLEIF_FILE = Path(__file__).resolve().parents[1] / "app" / "plugin" / "module_verify" / "eval" / "data" / "gleif_cn_1000.json"


def _auto_record() -> dict[str, Any]:
    """从评测数据中挑一条规则内核可稳定判为 AUTO 且 LEI 正确的样本。"""
    records = json.loads(_GLEIF_FILE.read_text(encoding="utf-8"))
    index = MatchIndex(records)
    for record in records:
        if not record.get("legal_name"):
            continue
        candidates = index.search(record["legal_name"], "CN", top_k=5)
        decision = decide(record["legal_name"], "CN", candidates)
        if decision.verdict == "AUTO" and candidates and candidates[0].lei == record["lei"]:
            return record
    raise AssertionError("评测数据中找不到可稳定 AUTO 的样本")


def _create_gleif_job(client, headers: dict[str, str]) -> tuple[dict[str, Any], dict[str, Any]]:
    """建一个含 1 条精确命中 + 1 条缺名脏行的作业。"""
    record = _auto_record()
    content = _csv_bytes(f"公司名称,国家\n{record['legal_name']},CN\n,CN\n")
    job = _create_job(client, headers, f"运行作业-{record['lei']}", content)
    return job, record


def _run_job(client, headers: dict[str, str], job_id: int, mode: str = "fresh"):
    return client.post(f"/verify/job/{job_id}/run", headers=headers, json={"mode": mode})


def test_run_job_executes_rules_and_writes_rows(test_client) -> None:
    """运行作业：202 返回，后台规则执行完成，行结果落三档结论。"""
    headers = _admin_headers(test_client)
    job, record = _create_gleif_job(test_client, headers)

    resp = _run_job(test_client, headers, job["id"])
    assert resp.status_code == 202, resp.text
    assert resp.json()["data"]["status"] == "RUNNING"

    detail = test_client.get(f"/verify/job/{job['id']}", headers=headers).json()["data"]
    assert detail["status"] == "DONE"
    assert detail["model_calls"] == 0
    assert detail["finished_at"] is not None
    assert detail["elapsed_ms"] >= 0

    rows = test_client.get("/verify/row", headers=headers, params={"job_id": job["id"], "page_size": 10}).json()["data"]
    assert rows["total"] == 2
    auto_row = next(item for item in rows["items"] if item["raw_name"] == record["legal_name"])
    assert auto_row["verdict"] == "AUTO"
    assert auto_row["lei"] == record["lei"]
    dirty_row = next(item for item in rows["items"] if item["raw_name"] == "")
    assert dirty_row["verdict"] == "UNABLE"
    assert dirty_row["reason_code"] == "INPUT_NAME_MISSING"


def test_record_filter_by_verdict(test_client) -> None:
    """行结果支持按结论筛选。"""
    headers = _admin_headers(test_client)
    job, _ = _create_gleif_job(test_client, headers)
    assert _run_job(test_client, headers, job["id"]).status_code == 202

    resp = test_client.get(
        "/verify/row",
        headers=headers,
        params={"job_id": job["id"], "verdict": "UNABLE", "page_size": 10},
    )
    assert resp.status_code == 200, resp.text
    body = resp.json()["data"]
    assert body["total"] == 1
    assert all(item["verdict"] == "UNABLE" for item in body["items"])


def test_run_job_twice_conflict(test_client) -> None:
    """终态作业重复运行返回 409（重跑应新建作业）。"""
    headers = _admin_headers(test_client)
    job, _ = _create_gleif_job(test_client, headers)
    assert _run_job(test_client, headers, job["id"]).status_code == 202

    again = _run_job(test_client, headers, job["id"])
    assert again.status_code == 409, again.text


def test_run_replay_rejected_for_first_run(test_client) -> None:
    """首次运行指定 replay：无 trace 可重放，返回 409。"""
    headers = _admin_headers(test_client)
    job, _ = _create_gleif_job(test_client, headers)

    resp = _run_job(test_client, headers, job["id"], mode="replay")
    assert resp.status_code == 409, resp.text
    detail = test_client.get(f"/verify/job/{job['id']}", headers=headers).json()["data"]
    assert detail["status"] == "PENDING"


def test_run_invalid_mode_rejected(test_client) -> None:
    headers = _admin_headers(test_client)
    job, _ = _create_gleif_job(test_client, headers)
    resp = _run_job(test_client, headers, job["id"], mode="bogus")
    assert resp.status_code == 422, resp.text


def test_cancel_pending_job(test_client) -> None:
    """取消 PENDING 作业直接落 CANCELLED；终态再取消返回 409。"""
    headers = _admin_headers(test_client)
    job, _ = _create_gleif_job(test_client, headers)

    resp = test_client.post(f"/verify/job/{job['id']}/cancel", headers=headers)
    assert resp.status_code == 200, resp.text
    data = resp.json()["data"]
    assert data["status"] == "CANCELLED"
    assert data["cancel_requested"] is True
    assert data["finished_at"] is not None

    again = test_client.post(f"/verify/job/{job['id']}/cancel", headers=headers)
    assert again.status_code == 409, again.text

    run_again = _run_job(test_client, headers, job["id"])
    assert run_again.status_code == 409, run_again.text


def test_record_and_run_require_permission(test_client) -> None:
    """普通用户没有 run/cancel/query 权限，相关接口应 403。"""
    headers = _login(test_client, "user", "123456")
    assert test_client.get("/verify/row", headers=headers, params={"job_id": 1}).status_code == 403
    assert test_client.post("/verify/job/1/run", headers=headers, json={"mode": "fresh"}).status_code == 403
    assert test_client.post("/verify/job/1/cancel", headers=headers).status_code == 403
    assert test_client.get("/verify/row/1/trace", headers=headers).status_code == 403
    assert test_client.get("/verify/job/1/events", headers=headers).status_code == 403


# ---------------------------------------------------------------------------
# trace 与 SSE
# ---------------------------------------------------------------------------


def test_row_trace_written_after_run(test_client) -> None:
    """运行后每行写 1 条 rule trace，正常行与脏行都可回放。"""
    headers = _admin_headers(test_client)
    job, record = _create_gleif_job(test_client, headers)
    assert _run_job(test_client, headers, job["id"]).status_code == 202

    rows = test_client.get("/verify/row", headers=headers, params={"job_id": job["id"], "page_size": 10}).json()["data"]
    auto_row = next(item for item in rows["items"] if item["raw_name"] == record["legal_name"])
    dirty_row = next(item for item in rows["items"] if item["raw_name"] == "")

    auto_trace = test_client.get(f"/verify/row/{auto_row['id']}/trace", headers=headers).json()["data"]
    assert len(auto_trace) == 1
    assert auto_trace[0]["step_no"] == 1
    assert auto_trace[0]["iteration"] == 1
    assert auto_trace[0]["decided_by"] == "rule"
    assert auto_trace[0]["verdict_attempt"] is False
    assert auto_trace[0]["output"]["verdict"] == "AUTO"
    assert auto_trace[0]["output"]["lei"] == record["lei"]
    assert auto_trace[0]["decision"]["rule_version"] == "r1"
    assert auto_trace[0]["input"]["candidates"]

    dirty_trace = test_client.get(f"/verify/row/{dirty_row['id']}/trace", headers=headers).json()["data"]
    assert dirty_trace[0]["output"]["verdict"] == "UNABLE"
    assert dirty_trace[0]["output"]["reason_code"] == "INPUT_NAME_MISSING"

    missing = test_client.get("/verify/row/999999/trace", headers=headers)
    assert missing.status_code == 404, missing.text


async def test_publish_carries_job_id_and_event() -> None:
    """SSE 广播载荷包含 event + job_id，供事件端点过滤。"""
    queue: asyncio.Queue = asyncio.Queue()
    verify_stream_manager.connect(1, queue)
    try:
        await publish("row.decided", 42, row_id=7, verdict="AUTO")
        message = queue.get_nowait()
        assert message == {"event": "row.decided", "job_id": 42, "row_id": 7, "verdict": "AUTO"}
    finally:
        verify_stream_manager.disconnect(1, queue)
