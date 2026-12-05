"""插件内数据库队列执行器；不使用响应后台任务或脚手架调度器。"""

import asyncio
import contextlib
import time
from contextlib import asynccontextmanager
from datetime import UTC, datetime, timedelta

from sqlalchemy import select, update
from sqlalchemy.exc import SQLAlchemyError

from app.core.database import async_db_session
from app.core.logger import logger
from app.plugin.module_verify.adapters.reference_data import SnapshotQualityError, SqliteReferenceDataAdapter
from app.plugin.module_verify.budget import CallLedger
from app.plugin.module_verify.config import VerifySettings, get_verify_settings
from app.plugin.module_verify.crud import CONTRACT_VERSION
from app.plugin.module_verify.model import VerifyJobModel, VerifyRowModel, VerifyTraceModel, VerifyUsageModel
from app.plugin.module_verify.runtime.provider import model_profiles
from app.plugin.module_verify.runtime.runner import execute_verification
from app.plugin.module_verify.samples import SampleReferenceAdapter
from app.plugin.module_verify.schema import VerificationInput
from app.utils.common_util import uuid4_str


class ExecutionLost(RuntimeError):
    pass


class TraceWriteError(RuntimeError):
    pass


def safe_payload(value):
    if isinstance(value, dict):
        forbidden = {"api_key", "authorization", "password", "system_prompt", "reasoning_content", "chain_of_thought"}
        return {key: safe_payload(item) for key, item in value.items() if str(key).lower() not in forbidden}
    if isinstance(value, list):
        return [safe_payload(item) for item in value]
    return value


class TraceSink:
    def __init__(self, job, row_id, token, sessions):
        self.job, self.row_id, self.token, self.sessions = job, row_id, token, sessions
        self.step = 0
        self.last = time.monotonic()

    async def emit(self, phase, payload):
        self.step += 1
        now = time.monotonic()
        try:
            async with self.sessions() as db, db.begin():
                owned = await db.scalar(select(VerifyJobModel.id).where(
                    VerifyJobModel.id == self.job.id, VerifyJobModel.status == "running", VerifyJobModel.lease_token == self.token,
                ))
                if owned is None:
                    raise ExecutionLost("领取者已失效")
                data = safe_payload(payload)
                data.setdefault("status", "started" if phase == "model" else "completed")
                db.add(VerifyTraceModel(trace_id=self.job.trace_uuid, job_id=self.job.id, row_id=self.row_id,
                                       attempt_no=1, step_no=self.step, iteration=self.step, phase=phase,
                                       decided_by="model" if phase == "model" else "tool" if phase == "tool" else "rule",
                                       observation_digest=data, elapsed_ms=int((now - self.last) * 1000)))
        except SQLAlchemyError as exc:
            raise TraceWriteError("Trace写入失败") from exc
        self.last = now


class VerifyExecutor:
    def __init__(self, session_factory=async_db_session):
        self.sessions = session_factory
        self.active = set()

    async def claim(self):
        now, token = datetime.now(UTC), uuid4_str()
        async with self.sessions() as db, db.begin():
            job_id = await db.scalar(select(VerifyJobModel.id).where(
                VerifyJobModel.contract_version == CONTRACT_VERSION, VerifyJobModel.status == "queued",
            ).order_by(VerifyJobModel.id).limit(1))
            if job_id is None:
                return None
            changed = await db.execute(update(VerifyJobModel).where(VerifyJobModel.id == job_id, VerifyJobModel.status == "queued").values(
                status="running", lease_token=token, lease_expires_at=now + timedelta(seconds=60),
            ))
            if changed.rowcount != 1:
                return None
            await db.execute(update(VerifyRowModel).where(VerifyRowModel.job_id == job_id).values(status="running"))
        return job_id, token

    async def reap(self):
        async with self.sessions() as db, db.begin():
            ids = list((await db.scalars(select(VerifyJobModel.id).where(
                VerifyJobModel.contract_version == CONTRACT_VERSION, VerifyJobModel.status == "running",
                VerifyJobModel.lease_expires_at < datetime.now(UTC),
            ))).all())
            for job_id in ids:
                changed = await db.execute(update(VerifyJobModel).where(
                    VerifyJobModel.id == job_id, VerifyJobModel.status == "running", VerifyJobModel.lease_expires_at < datetime.now(UTC),
                ).values(status="failed", error_code="EXECUTOR_CRASH", active_owner=None, dedupe_key=None,
                         lease_token=None, lease_expires_at=None, finished_at=datetime.now(UTC),
                         usage_data={"unknown": True, "input_tokens": None, "output_tokens": None, "total_tokens": None, "cost_usd": None}))
                if changed.rowcount:
                    await db.execute(update(VerifyRowModel).where(VerifyRowModel.job_id == job_id).values(status="failed", reason_code="EXECUTOR_CRASH"))
                    await db.execute(update(VerifyUsageModel).where(VerifyUsageModel.job_id == job_id, VerifyUsageModel.status == "pending").values(status="unknown", error_code="EXECUTOR_CRASH"))

    async def heartbeat(self, job_id, token):
        while True:
            await asyncio.sleep(20)
            async with self.sessions() as db, db.begin():
                result = await db.execute(update(VerifyJobModel).where(
                    VerifyJobModel.id == job_id, VerifyJobModel.status == "running", VerifyJobModel.lease_token == token,
                ).values(lease_expires_at=datetime.now(UTC) + timedelta(seconds=60)))
                if result.rowcount != 1:
                    return

    async def fail(self, job_id, token, code):
        async with self.sessions() as db, db.begin():
            changed = await db.execute(update(VerifyJobModel).where(
                VerifyJobModel.id == job_id, VerifyJobModel.status == "running", VerifyJobModel.lease_token == token,
            ).values(status="failed", error_code=code, active_owner=None, dedupe_key=None, lease_token=None,
                     lease_expires_at=None, finished_at=datetime.now(UTC)))
            if changed.rowcount:
                await db.execute(update(VerifyRowModel).where(VerifyRowModel.job_id == job_id).values(status="failed", reason_code=code))

    async def execute(self, job_id, token, *, provider=None):
        heart = asyncio.create_task(self.heartbeat(job_id, token))
        try:
            async with self.sessions() as db:
                job = await db.get(VerifyJobModel, job_id)
                row_id = await db.scalar(select(VerifyRowModel.id).where(VerifyRowModel.job_id == job_id))
            if job is None or job.status != "running" or job.lease_token != token:
                return
            current = get_verify_settings()
            snapshot = job.config_snapshot
            config = VerifySettings(_env_file=None, **snapshot["config"], backup_model=current.backup_model,
                                    backup_base_url=current.backup_base_url, backup_api_key=current.backup_api_key)
            profiles = model_profiles(config)
            if [profile.public() for profile in profiles] != snapshot["versions"]["models"]:
                await self.fail(job_id, token, "DATA_VERSION_MISSING")
                return
            source_error = snapshot.get("source_error")
            adapter = None
            if job.input_data.get("sample_id"):
                adapter = SampleReferenceAdapter()
            elif not source_error:
                try:
                    adapter = await asyncio.to_thread(SqliteReferenceDataAdapter, snapshot["data_root"], snapshot["reference_manifest"])
                except (SnapshotQualityError, OSError, RuntimeError):
                    source_error = "DATA_QUALITY_CONFLICT"
            ledger = CallLedger(job_id, token, config, self.sessions)
            sink = TraceSink(job, row_id, token, self.sessions)
            result = await execute_verification(VerificationInput(**job.input_data["input"]), adapter, config, profiles,
                                                ledger, sink.emit, provider=provider, source_error=source_error,
                                                inject_tool_failure=job.input_data.get("sample_id") == "agent-failure")
            usage = {**await ledger.summary(), "tool_calls": result["tool_calls"], "elapsed_ms": result["elapsed_ms"]}
            final = result["public"]["final"]
            async with self.sessions() as db, db.begin():
                changed = await db.execute(update(VerifyJobModel).where(
                    VerifyJobModel.id == job_id, VerifyJobModel.status == "running", VerifyJobModel.lease_token == token,
                ).values(status="completed", result_data=result, usage_data=usage, active_owner=None,
                         lease_token=None, lease_expires_at=None, finished_at=datetime.now(UTC), elapsed_ms=result["elapsed_ms"],
                         model_calls=usage["model_calls"], tool_calls=result["tool_calls"]))
                if changed.rowcount:
                    await db.execute(update(VerifyRowModel).where(VerifyRowModel.id == row_id).values(
                        status="completed", verdict=final["verdict"], reason_code=final["reason_code"],
                        lei=final["lei"], matched_name=final["matched_name"], matched_jurisdiction=final["matched_jurisdiction"],
                        score=final["score"], evidence=result["replay"], decided_at=datetime.now(UTC),
                    ))
        except asyncio.CancelledError:
            await self.fail(job_id, token, "EXECUTOR_CRASH")
            raise
        except TraceWriteError:
            await self.fail(job_id, token, "TRACE_WRITE_FAILED")
        except ExecutionLost:
            return
        except Exception as exc:
            # 最外层执行边界必须终结作业；不记录异常响应体、凭据或用户输入。
            logger.error("核验执行失败 job_id={} error_type={}", job_id, type(exc).__name__)
            await self.fail(job_id, token, "EXECUTOR_CRASH")
        finally:
            heart.cancel()
            with contextlib.suppress(asyncio.CancelledError):
                await heart

    async def loop(self):
        try:
            while True:
                try:
                    await self.reap()
                    self.active = {task for task in self.active if not task.done()}
                    if len(self.active) < 2:
                        claim = await self.claim()
                        if claim:
                            self.active.add(asyncio.create_task(self.execute(*claim)))
                except SQLAlchemyError as exc:
                    logger.error("核验队列暂不可用 error_type={}", type(exc).__name__)
                await asyncio.sleep(get_verify_settings().executor_poll_seconds)
        finally:
            for task in self.active:
                task.cancel()
            if self.active:
                await asyncio.gather(*self.active, return_exceptions=True)


@asynccontextmanager
async def verify_lifespan(app):
    if not get_verify_settings().executor_enabled:
        yield
        return
    executor = VerifyExecutor()
    task = asyncio.create_task(executor.loop())
    try:
        yield
    finally:
        task.cancel()
        with contextlib.suppress(asyncio.CancelledError):
            await task
