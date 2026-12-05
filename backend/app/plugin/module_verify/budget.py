"""调用点记账与数据库原子预算；未知费用保留预留，不虚报零。"""

from datetime import UTC, datetime
from decimal import ROUND_CEILING, Decimal

from sqlalchemy import case, func, select, update
from sqlalchemy.exc import IntegrityError

from app.core.database import async_db_session
from app.plugin.module_verify.model import VerifyBudgetModel, VerifyJobModel, VerifyUsageModel


class BudgetExhausted(RuntimeError):
    pass


def usd_micros(value: Decimal) -> int:
    return int((value * 1_000_000).to_integral_value(rounding=ROUND_CEILING))


async def ensure_scope(db, key: str) -> None:
    if await db.scalar(select(VerifyBudgetModel.id).where(VerifyBudgetModel.scope_key == key)) is not None:
        return
    try:
        async with db.begin_nested():
            db.add(VerifyBudgetModel(scope_key=key, status="active", spent_micros=0, reserved_micros=0, request_count=0))
            await db.flush()
    except IntegrityError:
        # 并发初始化时唯一键获胜者创建了相同范围，后续原子UPDATE负责裁决。
        pass


async def rate_limit(db, owner: int, maximum: int) -> None:
    key = f"request:{owner}:{datetime.now(UTC):%Y%m%d%H%M}"
    await ensure_scope(db, key)
    changed = await db.execute(update(VerifyBudgetModel).where(
        VerifyBudgetModel.scope_key == key, VerifyBudgetModel.request_count < maximum,
    ).values(request_count=VerifyBudgetModel.request_count + 1))
    if changed.rowcount != 1:
        raise BudgetExhausted("REQUEST_RATE_LIMIT")


class CallLedger:
    def __init__(self, job_id: int, token: str, config, session_factory=async_db_session):
        self.job_id = job_id
        self.token = token
        self.config = config
        self.sessions = session_factory

    async def reserve(self, profile, input_bound: int, output_bound: int) -> str:
        if not profile.priced or self.config.run_budget_usd is None or self.config.daily_budget_usd is None:
            raise BudgetExhausted("MODEL_NOT_CONFIGURED")
        amount = int((profile.input_price * input_bound + profile.output_price * output_bound).to_integral_value(rounding=ROUND_CEILING))
        scope = f"model:{datetime.now(UTC):%Y%m%d}"
        async with self.sessions() as db, db.begin():
            owner = await db.scalar(select(VerifyJobModel.id).where(
                VerifyJobModel.id == self.job_id, VerifyJobModel.status == "running", VerifyJobModel.lease_token == self.token,
            ))
            if owner is None:
                raise BudgetExhausted("EXECUTOR_CRASH")
            run_spent = await db.scalar(select(func.coalesce(func.sum(case(
                (VerifyUsageModel.status == "completed", VerifyUsageModel.cost_micros),
                else_=VerifyUsageModel.reserved_micros,
            )), 0)).where(VerifyUsageModel.job_id == self.job_id))
            if run_spent + amount > usd_micros(self.config.run_budget_usd):
                raise BudgetExhausted("AGENT_BUDGET_EXHAUSTED")
            await ensure_scope(db, scope)
            changed = await db.execute(update(VerifyBudgetModel).where(
                VerifyBudgetModel.scope_key == scope,
                VerifyBudgetModel.spent_micros + VerifyBudgetModel.reserved_micros + amount <= usd_micros(self.config.daily_budget_usd),
            ).values(reserved_micros=VerifyBudgetModel.reserved_micros + amount))
            if changed.rowcount != 1:
                raise BudgetExhausted("AGENT_BUDGET_EXHAUSTED")
            entry = VerifyUsageModel(job_id=self.job_id, scope_key=scope, status="pending", model=profile.model, reserved_micros=amount)
            db.add(entry)
            await db.flush()
            return entry.uuid

    async def settle(self, call_id: str, profile, input_tokens: int | None, output_tokens: int | None, error: str | None = None) -> int | None:
        async with self.sessions() as db, db.begin():
            entry = await db.scalar(select(VerifyUsageModel).where(VerifyUsageModel.uuid == call_id).with_for_update())
            if entry is None or entry.status != "pending":
                raise RuntimeError("调用账本状态冲突")
            if input_tokens is None or output_tokens is None:
                entry.status = "unknown"
                entry.error_code = error or "USAGE_UNAVAILABLE"
                return None
            cost = int((profile.input_price * input_tokens + profile.output_price * output_tokens).to_integral_value(rounding=ROUND_CEILING))
            entry.status = "completed"
            entry.input_tokens = input_tokens
            entry.output_tokens = output_tokens
            entry.cost_micros = cost
            entry.error_code = error
            await db.execute(update(VerifyBudgetModel).where(VerifyBudgetModel.scope_key == entry.scope_key).values(
                reserved_micros=VerifyBudgetModel.reserved_micros - entry.reserved_micros,
                spent_micros=VerifyBudgetModel.spent_micros + cost,
            ))
            return cost

    async def summary(self) -> dict:
        async with self.sessions() as db:
            entries = list((await db.scalars(select(VerifyUsageModel).where(VerifyUsageModel.job_id == self.job_id))).all())
        unknown = any(entry.status != "completed" for entry in entries)
        inputs = None if unknown else sum(entry.input_tokens or 0 for entry in entries)
        outputs = None if unknown else sum(entry.output_tokens or 0 for entry in entries)
        return {"model_calls": len(entries), "input_tokens": inputs, "output_tokens": outputs,
                "total_tokens": None if unknown else inputs + outputs, "unknown": unknown,
                "cost_usd": None if unknown else str(Decimal(sum(entry.cost_micros or 0 for entry in entries)) / 1_000_000)}
