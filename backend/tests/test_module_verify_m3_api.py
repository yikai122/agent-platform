"""M3 接口用例：上传导入、词法三档、列表/详情/行筛选与三路径权限。

参考数据用临时 SQLite 快照替换（不触网），数据集版本仍走真实 manifest 链路。
"""

from __future__ import annotations

import csv
import io
import uuid
import zipfile
from pathlib import Path

import pytest
from openpyxl import Workbook

import app.plugin.module_verify.service as service_module
from app.common.enums import RET
from app.plugin.module_verify.adapters.gleif_ingest import build_index
from app.plugin.module_verify.adapters.reference_data import SqliteReferenceDataAdapter
from app.plugin.module_verify.kernel import reasons

LOGIN_PATH = "/system/auth/login"
HEADER = ["公司名称", "国家/地区"]
REFERENCE_ROWS = [
    ["529900T8BM49AURSDO55", "ACME CO., LTD.", "US", "ACTIVE"],
    ["5493001KJTIIGC8Y1R12", "Acme Holdings LLC", "US", "ACTIVE"],
    ["815600F58F7382929F40", "腾讯科技（深圳）有限公司", "CN", "ACTIVE"],
]


def _login(client, username: str, password: str) -> dict[str, str]:
    resp = client.post(LOGIN_PATH, data={"username": username, "password": password})
    assert resp.status_code == 200, f"{username} 登录失败: {resp.text}"
    return {"Authorization": f"Bearer {resp.json()['data']['access_token']}"}


def _csv_bytes(rows: list[list[str]], header: list[str] | None = None) -> bytes:
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(header or HEADER)
    writer.writerows(rows)
    return buffer.getvalue().encode("utf-8-sig")


def _xlsx_bytes(rows: list[list[str]]) -> bytes:
    workbook = Workbook()
    sheet = workbook.active
    sheet.append(HEADER)
    for row in rows:
        sheet.append(row)
    buffer = io.BytesIO()
    workbook.save(buffer)
    workbook.close()
    return buffer.getvalue()


@pytest.fixture(scope="session")
def snapshot_dir(tmp_path_factory) -> Path:
    base = tmp_path_factory.mktemp("gleif-m3")
    csv_path = base / "lei2.csv"
    with csv_path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["LEI", "Entity.LegalName", "Entity.LegalJurisdiction", "Entity.Status"])
        writer.writerows(REFERENCE_ROWS)
    zip_path = base / "lei2-42911.zip"
    with zipfile.ZipFile(zip_path, "w") as archive:
        archive.write(csv_path, "lei2-test.csv")
    build_index(
        zip_path,
        base,
        jurisdictions=frozenset({"CN", "US"}),
        content_date="2026-12-02 09:00:01",
        cdf_version="LEI_3.1",
        source_file_id=42911,
    )
    return base


@pytest.fixture
def reference_adapter(snapshot_dir: Path):
    adapter = SqliteReferenceDataAdapter(snapshot_dir)
    yield adapter
    adapter.close()


@pytest.fixture(autouse=True)
def patch_reference_adapter(monkeypatch, reference_adapter):
    monkeypatch.setattr(service_module, "get_reference_adapter", lambda data_dir=None: reference_adapter)


def _create_job(client, headers: dict[str, str], content: bytes, filename: str, name: str) -> dict:
    resp = client.post(
        "/verify/job",
        files={"file": (filename, content, "text/csv")},
        data={"name": name},
        headers=headers,
    )
    assert resp.status_code == 200, resp.text
    return resp.json()


def test_create_job_requires_authentication(test_client) -> None:
    resp = test_client.post(
        "/verify/job",
        files={"file": ("list.csv", _csv_bytes([["Acme", "US"]]), "text/csv")},
    )
    assert resp.status_code == 401, resp.text


def test_create_job_rejects_user_without_permission(test_client) -> None:
    headers = _login(test_client, "user", "123456")
    resp = test_client.post(
        "/verify/job",
        files={"file": ("list.csv", _csv_bytes([["Acme", "US"]]), "text/csv")},
        headers=headers,
    )
    assert resp.status_code == 403, resp.text


def test_create_job_rejects_unsupported_and_empty_file(test_client) -> None:
    headers = _login(test_client, "admin", "admin123")

    unsupported = test_client.post(
        "/verify/job",
        files={"file": ("list.txt", b"company\nAcme\n", "text/plain")},
        headers=headers,
    )
    assert unsupported.status_code == 400 and unsupported.json()["success"] is False

    empty = test_client.post(
        "/verify/job",
        files={"file": ("list.csv", b"", "text/csv")},
        headers=headers,
    )
    assert empty.status_code == 400


def test_create_job_rejects_header_without_name_column(test_client) -> None:
    headers = _login(test_client, "admin", "admin123")
    payload = _csv_bytes([["Acme", "US"]], header=["代号", "国家/地区"])
    resp = test_client.post(
        "/verify/job",
        files={"file": ("list.csv", payload, "text/csv")},
        headers=headers,
    )
    assert resp.status_code == 400
    assert "公司名称" in resp.json()["msg"]


def test_create_job_produces_three_verdicts(test_client) -> None:
    headers = _login(test_client, "admin", "admin123")
    job_name = f"e2e_m3_{uuid.uuid4().hex[:8]}"
    payload = _csv_bytes(
        [
            ["ACME CO., LTD.", "US"],
            ["Acme Holdings", "CN"],
            ["Totally Unknown Entity", "US"],
            ["", "US"],
        ]
    )

    body = _create_job(test_client, headers, payload, "list.csv", job_name)
    assert body["code"] == RET.OK.code
    job = body["data"]
    assert job["name"] == job_name
    assert job["status"] == "DONE"
    assert job["total_rows"] == 4
    assert job["data_source"] == "GLEIF"
    assert job["dataset_version"].startswith("gleif-lei2-")
    assert job["data_version"] == "2026-12-02 09:00:01"
    assert job["rule_version"] == "r1"

    rows_resp = test_client.get(
        "/verify/row",
        params={"job_id": job["id"], "page_size": 100},
        headers=headers,
    )
    assert rows_resp.status_code == 200, rows_resp.text
    items = rows_resp.json()["data"]["items"]
    assert [item["row_no"] for item in items] == [2, 3, 4, 5]
    by_row = {item["row_no"]: item for item in items}

    assert by_row[2]["verdict"] == "AUTO"
    assert by_row[2]["lei"] == "529900T8BM49AURSDO55"
    assert by_row[2]["candidate_source"] == "lexical"
    assert by_row[2]["trace_id"]
    assert by_row[2]["evidence"]["thresholds"]["auto"] == 0.92

    assert by_row[3]["verdict"] == "MULTI"
    assert by_row[3]["reason_code"] == reasons.COUNTRY_MISMATCH

    assert by_row[4]["verdict"] == "UNABLE"
    assert by_row[4]["reason_code"] == reasons.NO_CANDIDATE

    assert by_row[5]["verdict"] == "UNABLE"
    assert by_row[5]["reason_code"] == reasons.INPUT_NAME_MISSING

    detail = test_client.get(f"/verify/job/{job['id']}", headers=headers)
    assert detail.status_code == 200, detail.text
    counts = detail.json()["data"]["counts"]
    assert counts == {"AUTO": 1, "MULTI": 1, "UNABLE": 2}
    assert detail.json()["data"]["decided_rows"] == 4

    listed = test_client.get("/verify/job", params={"name": job_name}, headers=headers)
    assert listed.status_code == 200, listed.text
    assert listed.json()["data"]["total"] == 1


def test_row_filters_and_validation(test_client) -> None:
    headers = _login(test_client, "admin", "admin123")
    job = _create_job(test_client, headers, _csv_bytes([["ACME CO., LTD.", "US"], ["Nope Inc", "US"]]), "f.csv", f"e2e_m3_{uuid.uuid4().hex[:8]}")["data"]

    only_unable = test_client.get(
        "/verify/row",
        params={"job_id": job["id"], "verdict": "UNABLE"},
        headers=headers,
    )
    assert only_unable.status_code == 200
    assert only_unable.json()["data"]["total"] == 1

    missing_job = test_client.get("/verify/row", headers=headers)
    assert missing_job.status_code == 422

    bad_verdict = test_client.get(
        "/verify/row",
        params={"job_id": job["id"], "verdict": "MAYBE"},
        headers=headers,
    )
    assert bad_verdict.status_code == 422

    not_found = test_client.get("/verify/row", params={"job_id": 999_999_999}, headers=headers)
    assert not_found.status_code == 404


def test_job_detail_not_found(test_client) -> None:
    headers = _login(test_client, "admin", "admin123")
    resp = test_client.get("/verify/job/999999999", headers=headers)
    assert resp.status_code == 404


def test_xlsx_import(test_client) -> None:
    headers = _login(test_client, "admin", "admin123")
    payload = _xlsx_bytes([["ACME CO., LTD.", "US"], ["腾讯科技（深圳）有限公司", "CN"]])
    resp = test_client.post(
        "/verify/job",
        files={"file": ("list.xlsx", payload, "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")},
        data={"name": f"e2e_m3_{uuid.uuid4().hex[:8]}"},
        headers=headers,
    )
    assert resp.status_code == 200, resp.text
    assert resp.json()["data"]["total_rows"] == 2


def test_dataset_is_idempotent_across_jobs(test_client) -> None:
    headers = _login(test_client, "admin", "admin123")
    first = _create_job(test_client, headers, _csv_bytes([["ACME CO., LTD.", "US"]]), "a.csv", f"e2e_m3_{uuid.uuid4().hex[:8]}")["data"]
    second = _create_job(test_client, headers, _csv_bytes([["Acme Holdings", "US"]]), "b.csv", f"e2e_m3_{uuid.uuid4().hex[:8]}")["data"]
    assert first["dataset_version"] == second["dataset_version"]


def test_create_job_conflicts_when_snapshot_missing(test_client, monkeypatch) -> None:
    headers = _login(test_client, "admin", "admin123")
    monkeypatch.setattr(service_module, "get_reference_adapter", lambda data_dir=None: None)
    resp = test_client.post(
        "/verify/job",
        files={"file": ("list.csv", _csv_bytes([["Acme", "US"]]), "text/csv")},
        headers=headers,
    )
    assert resp.status_code == RET.CONFLICT.code, resp.text
    body = resp.json()
    assert body["success"] is False
    assert body["data"]["reason_code"] == reasons.DATA_SOURCE_UNAVAILABLE
