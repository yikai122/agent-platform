"""执行器契约：原子领取、租约续期、崩溃收尾、迟到写入与手动重试。

模型预算与价格未配置，执行链按设计零外调（termination=MODEL_NOT_CONFIGURED），
本文件只验证队列与租约不变量，不验证真实模型行为。
"""

from __future__ import annotations

import asyncio
from datetime import timedelta

import pytest
from sqlalchemy import delete, update

import app.plugin.module_verify.executor as executor_module
from app.common.enums import RET
from app.core.database import async_db_session
from app.plugin.module_verify.executor import VerifyExecutor
from app.plugin.module_verify.model import VerifyBudgetModel, VerifyJobModel

LOGIN_PATH = "/system/auth/login"
SAMPLE_AUTO = {"sample_id": "auto"}


def _login(client, username: str, password: str) -> dict[str, str]:
    """登录并返回鉴权头。"""
    resp = client.post(LOGIN_PATH, data={"username": username, "password": password})
    assert resp.status_code == 200, f"{username} 登录失败: {resp.text}"
    return {"Authorization": f"Bearer {resp.json()['data']['access_token']}"}


@pytest.fixture
def admin(test_client) -> dict[str, str]:
    """超管鉴权头。"""
    return _login(test_client, "admin", "admin123")


@pytest.fixture(autouse=True)
def reset_run_state(test_client):
    """每个用例释放活动名额、清空幂等键并重置提交配额。"""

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


def _create(test_client, headers: dict[str, str], payload: dict) -> dict:
    """提交一次运行并返回 data 段。"""
    resp = test_client.post("/verify/runs", json=payload, headers=headers)
    assert resp.status_code == 200, resp.text
    assert resp.json()["code"] == RET.OK.code
    return resp.json()["data"]


def test_claim_then_execute_completes_run(test_client, admin) -> None:
    """领取后进入 running，执行完成落终态、结果与 Trace，且零外调。"""
    run = _create(test_client, admin, SAMPLE_AUTO)
    assert run["status"] == "queued"

    async def _work() -> None:
        executor = VerifyExecutor()
        claim = await executor.claim()
        assert claim is not None
        await executor.execute(*claim)

    test_client.portal.call(_work)

    detail = test_client.get(f"/verify/runs/{run['run_id']}", headers=admin).json()["data"]
    assert detail["status"] == "completed"
    assert detail["error"] is None
    assert detail["result"]["final"]["verdict"] == "AUTO"
    assert detail["result"]["agent_used"] is False
    assert detail["result"]["termination_reason"] == "baseline_auto"
    assert detail["usage"]["model_calls"] == 0
    assert detail["usage"]["tool_calls"] == 0

    trace = test_client.get(f"/verify/runs/{run['run_id']}/trace", headers=admin).json()["data"]
    assert trace["complete"] is True
    assert [step["phase"] for step in trace["steps"]] == ["normalize", "block", "decide", "emit"]


def test_claim_is_atomic_for_single_queued_run(test_client, admin) -> None:
    """两个执行器并发领取同一排队运行时只有一个成功。"""
    _create(test_client, admin, SAMPLE_AUTO)

    async def _work() -> list:
        first, second = VerifyExecutor(), VerifyExecutor()
        return list(await asyncio.gather(first.claim(), second.claim()))

    claims = test_client.portal.call(_work)
    assert sum(1 for claim in claims if claim is not None) == 1


def test_reap_finishes_expired_lease_and_releases_slot(test_client, admin) -> None:
    """租约过期的 running 运行被收尾为失败，用量标记未知，且活动名额可再次使用。"""
    run = _create(test_client, admin, SAMPLE_AUTO)

    async def _work() -> int:
        executor = VerifyExecutor()
        job_id, _token = await executor.claim()
        async with async_db_session() as db:
            job = await db.get(VerifyJobModel, job_id)
            expired = job.lease_expires_at - timedelta(seconds=120)
            await db.execute(update(VerifyJobModel).where(VerifyJobModel.id == job_id).values(lease_expires_at=expired))
            await db.commit()
        await executor.reap()
        return job_id

    test_client.portal.call(_work)

    detail = test_client.get(f"/verify/runs/{run['run_id']}", headers=admin).json()["data"]
    assert detail["status"] == "failed"
    assert detail["error"]["code"] == "EXECUTOR_CRASH"
    assert detail["usage"]["unknown"] is True

    again = _create(test_client, admin, SAMPLE_AUTO)
    assert again["run_id"] != run["run_id"]
    assert again["status"] == "queued"


def test_late_write_is_rejected_after_lease_lost(test_client, admin) -> None:
    """执行中途租约被夺走后，迟到的 Trace 与终态写入都不得落库。"""
    _create(test_client, admin, SAMPLE_AUTO)

    async def _work() -> int:
        executor = VerifyExecutor()
        job_id, token = await executor.claim()
        real = executor_module.execute_verification

        async def _steal(*args, **kwargs):
            async with async_db_session() as db:
                await db.execute(update(VerifyJobModel).where(VerifyJobModel.id == job_id).values(lease_token="stolen-token"))
                await db.commit()
            return await real(*args, **kwargs)

        executor_module.execute_verification = _steal
        try:
            await executor.execute(job_id, token)
        finally:
            executor_module.execute_verification = real
        return job_id

    job_id = test_client.portal.call(_work)

    async def _state() -> tuple:
        async with async_db_session() as db:
            job = await db.get(VerifyJobModel, job_id)
            return job.status, job.result_data, job.lease_token

    status, result_data, lease_token = test_client.portal.call(_state)
    assert status == "running"
    assert result_data is None
    assert lease_token == "stolen-token"


def test_retry_creates_single_new_run_for_failed_run(test_client, admin) -> None:
    """失败运行可手动重试，重复重试返回同一条新运行。"""
    run_id = _create(test_client, admin, SAMPLE_AUTO)["run_id"]

    async def _fail() -> None:
        async with async_db_session() as db:
            await db.execute(
                update(VerifyJobModel)
                .where(VerifyJobModel.uuid == run_id)
                .values(status="failed", error_code="EXECUTOR_CRASH", active_owner=None, dedupe_key=None)
            )
            await db.commit()

    test_client.portal.call(_fail)

    first = test_client.post(f"/verify/runs/{run_id}/retry", headers=admin)
    assert first.status_code == 200, first.text
    new_id = first.json()["data"]["run_id"]
    assert new_id != run_id
    assert first.json()["data"]["status"] == "queued"

    second = test_client.post(f"/verify/runs/{run_id}/retry", headers=admin)
    assert second.status_code == 200, second.text
    assert second.json()["data"]["run_id"] == new_id
