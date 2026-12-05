"""runs 资源契约：严格 JSON、权限与所有者隔离、分页与旧上传路由关闭。

插件执行器不在测试中启动（conftest 覆盖应用 lifespan），因此新运行保持 queued；
执行链、Trace 与回放由对应测试文件覆盖，本文件只验证提交与查询契约。
"""

from __future__ import annotations

import uuid

import pytest
from sqlalchemy import delete, select, update

import app.plugin.module_verify.service as service_module
from app.common.enums import RET
from app.core.database import async_db_session
from app.modules.system.user.model import UserModel
from app.plugin.module_verify.config import VerifySettings
from app.plugin.module_verify.model import VerifyBudgetModel, VerifyJobModel
from app.plugin.module_verify.samples import SampleReferenceAdapter

LOGIN_PATH = "/system/auth/login"
SAMPLE_AUTO = {"sample_id": "auto"}


def _login(client, username: str, password: str) -> dict[str, str]:
    """登录并返回鉴权头。"""
    resp = client.post(LOGIN_PATH, data={"username": username, "password": password})
    assert resp.status_code == 200, f"{username} 登录失败: {resp.text}"
    return {"Authorization": f"Bearer {resp.json()['data']['access_token']}"}


@pytest.fixture
def admin(test_client) -> dict[str, str]:
    """超管鉴权头：具备 module_verify:* 全部权限。"""
    return _login(test_client, "admin", "admin123")


@pytest.fixture(autouse=True)
def reset_run_state(test_client):
    """每个用例重置提交配额与运行状态。

    同一所有者同时只允许一个活动运行（active_owner 唯一），且幂等键只对未释放的运行生效；
    因此用例开始前释放活动名额并清空幂等键，避免用例之间互相干扰。
    """

    async def _reset() -> None:
        async with async_db_session() as db:
            await db.execute(delete(VerifyBudgetModel).where(VerifyBudgetModel.scope_key.like("request:%")))
            await db.execute(
                update(VerifyJobModel)
                .where(VerifyJobModel.contract_version == "runs-v2")
                .values(status="failed", error_code="TEST_RESET", active_owner=None, dedupe_key=None,
                        lease_token=None, lease_expires_at=None)
            )
            await db.commit()

    test_client.portal.call(_reset)
    yield


def _release(test_client, run_id: str) -> None:
    """把运行标记为失败并释放活动名额，模拟执行器收尾后的可再次提交状态。"""

    async def _fail() -> None:
        async with async_db_session() as db:
            await db.execute(
                update(VerifyJobModel)
                .where(VerifyJobModel.uuid == run_id)
                .values(status="failed", error_code="TEST_RELEASED", active_owner=None, dedupe_key=None)
            )
            await db.commit()

    test_client.portal.call(_fail)


def _create(test_client, headers: dict[str, str], payload: dict) -> dict:
    """提交一次运行并返回 data 段，同时校验统一响应信封。"""
    resp = test_client.post("/verify/runs", json=payload, headers=headers)
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["code"] == RET.OK.code
    assert body["success"] is True
    assert body["status_code"] == 200
    return body["data"]


def test_runs_require_authentication(test_client) -> None:
    """未携带令牌时提交、列表与详情均返回 401。"""
    assert test_client.post("/verify/runs", json=SAMPLE_AUTO).status_code == 401
    assert test_client.get("/verify/runs").status_code == 401
    assert test_client.get(f"/verify/runs/{uuid.uuid4()}").status_code == 401


def test_runs_reject_user_without_permission(test_client) -> None:
    """普通用户没有 module_verify:job:* 权限，提交与查询均返回 403。"""
    headers = _login(test_client, "user", "123456")
    assert test_client.post("/verify/runs", json=SAMPLE_AUTO, headers=headers).status_code == 403
    assert test_client.get("/verify/runs", headers=headers).status_code == 403


@pytest.mark.parametrize(
    "payload",
    [
        {"sample_id": "auto", "model": "gpt"},
        {"sample_id": "auto", "name": "Example Acme Ltd"},
        {},
        {"name": "   "},
        {"name": "Example Acme Ltd", "lei": "529900T8BM49AURSDO56"},
        {"name": "Example Acme Ltd", "country": "ZZ"},
        {"name": "x" * 256},
    ],
    ids=["extra-field", "mixed-input", "empty-body", "blank-name", "bad-lei", "bad-country", "name-too-long"],
)
def test_create_run_rejects_invalid_payload(test_client, admin, payload) -> None:
    """多余字段、样例与自定义混用、空白名称、错误 LEI/辖区与超长名称均返回 422。"""
    resp = test_client.post("/verify/runs", json=payload, headers=admin)
    assert resp.status_code == 422, resp.text
    assert resp.json()["success"] is False


def test_create_run_queues_sample_and_is_idempotent(test_client, admin) -> None:
    """预置样例入队为 queued，版本字段公开且重复提交返回同一运行。"""
    first = _create(test_client, admin, SAMPLE_AUTO)
    assert first["status"] == "queued"
    assert first["result"] is None
    assert first["error"] is None
    assert first["review_revision"] == 0
    assert first["current_review"] is None
    assert first["input"] == {"name": "Example Acme Ltd", "country": "US", "lei": None}
    assert uuid.UUID(first["run_id"])
    assert uuid.UUID(first["trace_id"])

    versions = first["versions"]
    assert versions["contract"] == "runs-v2"
    assert versions["rule"] == "r2"
    assert versions["trace"] == "trace-v2"
    assert versions["sample_set"] == "demo-v2"
    assert versions["dataset"] == "synthetic-demo-v2"
    assert set(versions["models"][0]) == {"model", "endpoint_hash", "priced", "configured"}
    assert len(versions["models"][0]["endpoint_hash"]) == 64

    second = _create(test_client, admin, SAMPLE_AUTO)
    assert second["run_id"] == first["run_id"]

    detail = test_client.get(f"/verify/runs/{first['run_id']}", headers=admin)
    assert detail.status_code == 200, detail.text
    assert detail.json()["data"]["run_id"] == first["run_id"]


def test_create_run_accepts_custom_input(test_client, admin, monkeypatch) -> None:
    """自定义输入保留原始空白，辖区归一化，样例集标记为空。"""
    monkeypatch.setattr(service_module, "get_reference_adapter", lambda data_dir=None: SampleReferenceAdapter())
    data = _create(test_client, admin, {"name": " Example Acme Ltd ", "country": "united states", "lei": "529900T8BM49AURSDO55"})
    assert data["input"] == {"name": " Example Acme Ltd ", "country": "US", "lei": "529900T8BM49AURSDO55"}
    assert data["versions"]["sample_set"] is None
    assert data["versions"]["dataset"] == "synthetic-demo-v2"


def test_create_run_rejects_unknown_sample(test_client, admin) -> None:
    """未登记的样例编号返回 404。"""
    resp = test_client.post("/verify/runs", json={"sample_id": "missing"}, headers=admin)
    assert resp.status_code == 404, resp.text
    assert resp.json()["success"] is False


def test_create_run_conflicts_when_rule_version_unavailable(test_client, admin, monkeypatch) -> None:
    """规则版本不可用时拒绝入队，返回 409。"""
    monkeypatch.setattr(service_module, "get_verify_settings", lambda: VerifySettings(_env_file=None, rule_version="r1"))
    resp = test_client.post("/verify/runs", json=SAMPLE_AUTO, headers=admin)
    assert resp.status_code == 409, resp.text
    assert resp.json()["success"] is False


def test_second_active_run_is_rejected(test_client, admin) -> None:
    """同一所有者同时只允许一个活动运行，第二个不同输入返回 429。"""
    _create(test_client, admin, SAMPLE_AUTO)
    resp = test_client.post("/verify/runs", json={"sample_id": "multi"}, headers=admin)
    assert resp.status_code == 429, resp.text
    assert resp.json()["success"] is False


def test_list_runs_paginates_and_filters_by_status(test_client, admin) -> None:
    """列表支持分页与状态过滤，非法分页或状态值返回 422。"""
    released = _create(test_client, admin, SAMPLE_AUTO)["run_id"]
    _release(test_client, released)
    _create(test_client, admin, {"sample_id": "multi"})

    page = test_client.get("/verify/runs", params={"page_no": 1, "page_size": 1}, headers=admin)
    assert page.status_code == 200, page.text
    data = page.json()["data"]
    assert data["page_no"] == 1
    assert data["page_size"] == 1
    assert len(data["items"]) == 1
    assert data["total"] >= 2
    assert data["has_next"] is True

    queued = test_client.get("/verify/runs", params={"status": "queued", "page_size": 100}, headers=admin).json()["data"]
    assert queued["total"] >= 1
    assert all(item["status"] == "queued" for item in queued["items"])

    completed = test_client.get("/verify/runs", params={"status": "completed", "page_size": 100}, headers=admin).json()["data"]
    assert all(item["status"] == "completed" for item in completed["items"])

    assert test_client.get("/verify/runs", params={"page_size": 0}, headers=admin).status_code == 422
    assert test_client.get("/verify/runs", params={"status": "done"}, headers=admin).status_code == 422


def test_run_detail_rejects_unknown_and_malformed_id(test_client, admin) -> None:
    """未知运行返回 404，非法标识格式返回 422。"""
    assert test_client.get(f"/verify/runs/{uuid.uuid4()}", headers=admin).status_code == 404
    assert test_client.get("/verify/runs/not-a-uuid", headers=admin).status_code == 422


def test_run_detail_is_scoped_to_owner(test_client, admin) -> None:
    """运行归属他人时，当前所有者查询不到详情与 Trace。"""
    run_id = _create(test_client, admin, {"sample_id": "unable"})["run_id"]

    async def _reassign() -> None:
        async with async_db_session() as db:
            other = await db.scalar(select(UserModel.id).where(UserModel.username == "user"))
            await db.execute(update(VerifyJobModel).where(VerifyJobModel.uuid == run_id).values(created_id=other))
            await db.commit()

    test_client.portal.call(_reassign)
    assert test_client.get(f"/verify/runs/{run_id}", headers=admin).status_code == 404
    assert test_client.get(f"/verify/runs/{run_id}/trace", headers=admin).status_code == 404


def test_retry_rejects_run_that_is_not_failed(test_client, admin) -> None:
    """只有失败运行可显式重试，其余状态返回 409。"""
    run_id = _create(test_client, admin, SAMPLE_AUTO)["run_id"]
    resp = test_client.post(f"/verify/runs/{run_id}/retry", headers=admin)
    assert resp.status_code == 409, resp.text
    assert resp.json()["success"] is False


def test_legacy_upload_routes_are_closed(test_client, admin) -> None:
    """旧批量上传与行查询路由已下线，不保留兼容层。"""
    assert test_client.post("/verify/job", files={"file": ("list.csv", b"name\nAcme\n", "text/csv")}, headers=admin).status_code == 404
    assert test_client.get("/verify/job", headers=admin).status_code == 404
    assert test_client.get("/verify/row", params={"job_id": 1}, headers=admin).status_code == 404
    assert test_client.post("/verify/row", headers=admin).status_code == 404
