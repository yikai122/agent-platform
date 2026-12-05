"""限流与预算账本契约：提交配额、调用点预留/结算、未知用量与重试计量。

价格以微美元/token 记账，预算以美元配置；未知用量保留预留额，不虚报零成本。
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest
from sqlalchemy import delete, select, update

import app.plugin.module_verify.budget as budget_module
import app.plugin.module_verify.service as service_module
from app.common.enums import RET
from app.core.database import async_db_session
from app.plugin.module_verify.budget import BudgetExhausted, CallLedger, rate_limit
from app.plugin.module_verify.config import VerifySettings
from app.plugin.module_verify.model import VerifyBudgetModel, VerifyJobModel, VerifyUsageModel
from app.plugin.module_verify.runtime.provider import ModelProfile

LOGIN_PATH = "/system/auth/login"
SAMPLE_AUTO = {"sample_id": "auto"}
LEASE = "lease-token"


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
def reset_ledger(test_client):
    """每个用例清空预算、用量与运行状态，避免跨用例累计。"""

    async def _reset() -> None:
        async with async_db_session() as db:
            await db.execute(delete(VerifyUsageModel))
            await db.execute(delete(VerifyBudgetModel))
            await db.execute(
                update(VerifyJobModel)
                .where(VerifyJobModel.contract_version == "runs-v2")
                .values(status="failed", error_code="TEST_RESET", active_owner=None, dedupe_key=None,
                        lease_token=None, lease_expires_at=None)
            )
            await db.commit()

    test_client.portal.call(_reset)
    yield


def _create(test_client, headers: dict[str, str]) -> dict:
    """提交一次运行并返回 data 段。"""
    resp = test_client.post("/verify/runs", json=SAMPLE_AUTO, headers=headers)
    assert resp.status_code == 200, resp.text
    assert resp.json()["code"] == RET.OK.code
    return resp.json()["data"]


def _running_job(test_client, headers: dict[str, str], token: str = LEASE) -> int:
    """创建运行并置为带租约的 running，返回作业主键。"""
    run_id = _create(test_client, headers)["run_id"]

    async def _prepare() -> int:
        async with async_db_session() as db:
            job = await db.scalar(select(VerifyJobModel).where(VerifyJobModel.uuid == run_id))
            job.status, job.lease_token = "running", token
            job.lease_expires_at = datetime.now(UTC) + timedelta(seconds=60)
            await db.commit()
            return job.id

    return test_client.portal.call(_prepare)


def _profile(input_price: str | None = "1", output_price: str | None = "2") -> ModelProfile:
    """微美元/token 的模型档位；价格缺失即未定价。"""
    return ModelProfile(
        model="stub-model",
        base_url="https://stub.invalid",
        api_key="stub-key",
        input_price=Decimal(input_price) if input_price is not None else None,
        output_price=Decimal(output_price) if output_price is not None else None,
    )


def _config(run_budget: str | None = "1", daily_budget: str | None = "1") -> VerifySettings:
    """按美元配置预算；None 表示未配置。"""
    return VerifySettings(
        _env_file=None,
        run_budget_usd=Decimal(run_budget) if run_budget is not None else None,
        daily_budget_usd=Decimal(daily_budget) if daily_budget is not None else None,
    )


# ── 提交限流 ─────────────────────────────────────────────────────────────────


def test_rate_limit_allows_quota_then_rejects(test_client) -> None:
    """配额内放行，超出配额抛 REQUEST_RATE_LIMIT。"""

    async def _consume(times: int) -> None:
        async with async_db_session() as db:
            for _ in range(times):
                await rate_limit(db, 101, 5)
            await db.commit()

    test_client.portal.call(_consume, 5)
    with pytest.raises(BudgetExhausted) as excinfo:
        test_client.portal.call(_consume, 1)
    assert str(excinfo.value) == "REQUEST_RATE_LIMIT"


def test_rate_limit_is_scoped_per_owner(test_client) -> None:
    """不同所有者的提交配额互不影响。"""

    async def _consume(owner: int, times: int) -> None:
        async with async_db_session() as db:
            for _ in range(times):
                await rate_limit(db, owner, 2)
            await db.commit()

    test_client.portal.call(_consume, 201, 2)
    test_client.portal.call(_consume, 202, 2)
    with pytest.raises(BudgetExhausted):
        test_client.portal.call(_consume, 201, 1)


def test_submit_quota_returns_429(test_client, admin, monkeypatch) -> None:
    """每分钟提交配额用尽后接口返回 429。

    固定分钟窗口并显式收窄配额，避免测试机慢请求跨窗口导致断言失真。
    """

    class _FrozenDatetime(datetime):
        @classmethod
        def now(cls, tz=None):
            return datetime(2026, 12, 5, 12, 0, tzinfo=UTC)

    monkeypatch.setattr(budget_module, "datetime", _FrozenDatetime)
    monkeypatch.setattr(service_module, "get_verify_settings", lambda: VerifySettings(_env_file=None, requests_per_minute=1))

    first = test_client.post("/verify/runs", json=SAMPLE_AUTO, headers=admin)
    assert first.status_code == 200, first.text
    second = test_client.post("/verify/runs", json=SAMPLE_AUTO, headers=admin)
    assert second.status_code == 429, second.text
    assert second.json()["success"] is False


# ── 预算账本 ─────────────────────────────────────────────────────────────────


def test_reserve_requires_configured_budget_and_price(test_client, admin) -> None:
    """预算或价格未配置时拒绝预留，不产生任何调用。"""
    job_id = _running_job(test_client, admin)

    async def _reserve(config, profile) -> str:
        return await CallLedger(job_id, LEASE, config).reserve(profile, 1000, 500)

    with pytest.raises(BudgetExhausted) as unconfigured:
        test_client.portal.call(_reserve, _config(run_budget=None), _profile())
    assert str(unconfigured.value) == "MODEL_NOT_CONFIGURED"

    with pytest.raises(BudgetExhausted) as unpriced:
        test_client.portal.call(_reserve, _config(), _profile(input_price=None))
    assert str(unpriced.value) == "MODEL_NOT_CONFIGURED"


def test_reserve_rejects_when_run_budget_exhausted(test_client, admin) -> None:
    """单次运行预算不足时拒绝预留。"""
    job_id = _running_job(test_client, admin)

    async def _reserve() -> str:
        return await CallLedger(job_id, LEASE, _config(run_budget="0.001")).reserve(_profile(), 1000, 500)

    with pytest.raises(BudgetExhausted) as excinfo:
        test_client.portal.call(_reserve)
    assert str(excinfo.value) == "AGENT_BUDGET_EXHAUSTED"


def test_reserve_rejects_when_daily_budget_exhausted(test_client, admin) -> None:
    """当日预算不足时拒绝预留，即使单次运行预算充足。"""
    job_id = _running_job(test_client, admin)

    async def _reserve() -> str:
        return await CallLedger(job_id, LEASE, _config(run_budget="1", daily_budget="0.001")).reserve(_profile(), 1000, 500)

    with pytest.raises(BudgetExhausted) as excinfo:
        test_client.portal.call(_reserve)
    assert str(excinfo.value) == "AGENT_BUDGET_EXHAUSTED"


def test_reserve_rejects_after_lease_lost(test_client, admin) -> None:
    """租约失效后不得继续预留预算。"""
    job_id = _running_job(test_client, admin)

    async def _reserve() -> str:
        return await CallLedger(job_id, "stale-token", _config()).reserve(_profile(), 1000, 500)

    with pytest.raises(BudgetExhausted) as excinfo:
        test_client.portal.call(_reserve)
    assert str(excinfo.value) == "EXECUTOR_CRASH"


def test_settle_records_cost_and_releases_reservation(test_client, admin) -> None:
    """结算后按实际用量计费并释放预留额。"""
    job_id = _running_job(test_client, admin)

    async def _flow() -> tuple:
        ledger = CallLedger(job_id, LEASE, _config())
        profile = _profile()
        call_id = await ledger.reserve(profile, 1000, 500)
        cost = await ledger.settle(call_id, profile, 100, 50)
        summary = await ledger.summary()
        async with async_db_session() as db:
            budget = await db.scalar(select(VerifyBudgetModel).where(VerifyBudgetModel.scope_key.like("model:%")))
            usage = await db.scalar(select(VerifyUsageModel).where(VerifyUsageModel.uuid == call_id))
            return cost, summary, budget.spent_micros, budget.reserved_micros, usage.status

    cost, summary, spent, reserved, status = test_client.portal.call(_flow)
    assert cost == 200
    assert summary == {
        "model_calls": 1,
        "input_tokens": 100,
        "output_tokens": 50,
        "total_tokens": 150,
        "unknown": False,
        "cost_usd": "0.0002",
    }
    assert spent == 200
    assert reserved == 0
    assert status == "completed"


def test_unknown_usage_keeps_reservation_and_marks_summary_unknown(test_client, admin) -> None:
    """用量未知时保留预留额并标记未知，不虚报零成本。"""
    job_id = _running_job(test_client, admin)

    async def _flow() -> tuple:
        ledger = CallLedger(job_id, LEASE, _config())
        profile = _profile()
        call_id = await ledger.reserve(profile, 1000, 500)
        await ledger.settle(call_id, profile, None, None, "MODEL_UNAVAILABLE")
        summary = await ledger.summary()
        async with async_db_session() as db:
            budget = await db.scalar(select(VerifyBudgetModel).where(VerifyBudgetModel.scope_key.like("model:%")))
            usage = await db.scalar(select(VerifyUsageModel).where(VerifyUsageModel.uuid == call_id))
            return summary, budget.spent_micros, budget.reserved_micros, usage.status, usage.error_code

    summary, spent, reserved, status, error_code = test_client.portal.call(_flow)
    assert summary == {
        "model_calls": 1,
        "input_tokens": None,
        "output_tokens": None,
        "total_tokens": None,
        "unknown": True,
        "cost_usd": None,
    }
    assert spent == 0
    assert reserved == 2000
    assert status == "unknown"
    assert error_code == "MODEL_UNAVAILABLE"


def test_failed_call_reservation_counts_against_run_budget(test_client, admin) -> None:
    """失败调用的预留额计入单次运行预算，重试不得绕过预算。"""
    job_id = _running_job(test_client, admin)

    async def _flow() -> None:
        ledger = CallLedger(job_id, LEASE, _config(run_budget="0.003"))
        profile = _profile()
        call_id = await ledger.reserve(profile, 1000, 500)
        await ledger.settle(call_id, profile, None, None, "MODEL_UNAVAILABLE")
        await ledger.reserve(profile, 1000, 500)

    with pytest.raises(BudgetExhausted) as excinfo:
        test_client.portal.call(_flow)
    assert str(excinfo.value) == "AGENT_BUDGET_EXHAUSTED"


def test_settle_twice_raises_state_conflict(test_client, admin) -> None:
    """同一调用不得重复结算。"""
    job_id = _running_job(test_client, admin)

    async def _flow() -> None:
        ledger = CallLedger(job_id, LEASE, _config())
        profile = _profile()
        call_id = await ledger.reserve(profile, 1000, 500)
        await ledger.settle(call_id, profile, 100, 50)
        await ledger.settle(call_id, profile, 100, 50)

    with pytest.raises(RuntimeError) as excinfo:
        test_client.portal.call(_flow)
    assert "账本状态冲突" in str(excinfo.value)
