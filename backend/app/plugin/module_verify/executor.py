"""作业后台执行器（M3 规则版，M4 接入 LangGraph）。

当前实现确定性规则链路：BLOCK → DECIDE → EMIT，不调用模型（``model_calls`` 恒为 0）。
每行写 1 条 ``verify_trace``（``decided_by='rule'``），作为 replay 的决策序列；
M4 接入 EXPAND 环后，模型步以 ``decided_by='model'`` 追加。

参考索引由 ``adapters/reference_data`` 提供，执行器不关心数据来源；
换源只替换适配器实现，内核接口不变。

取消协议（协作式）：每处理 ``CANCEL_CHECK_INTERVAL`` 行读取一次 ``cancel_requested``，
命中即停止取行，已判定结果保留，作业落 ``CANCELLED``。

时间线事件经 ``stream.publish`` 广播：job.started / stage.entered / row.decided /
stage.left / job.finished；终态事件在事务提交后发送，避免客户端读到旧状态。
"""

from __future__ import annotations

import time
from dataclasses import asdict
from datetime import UTC, datetime

from sqlalchemy import false, select, update

from app.core.database import async_db_session
from app.core.logger import logger
from app.plugin.module_verify.adapters.reference_data import get_reference_index
from app.plugin.module_verify.kernel import decide
from app.plugin.module_verify.model import VerifyJobModel, VerifyRowModel, VerifyTraceModel
from app.plugin.module_verify.stream import publish

CANCEL_CHECK_INTERVAL = 20


async def execute_job(job_id: int) -> None:
    """执行单个作业：逐行规则判定、写行结果与 trace，最后落作业终态。"""
    started = time.perf_counter()
    final_status: str | None = None
    elapsed_ms = 0
    try:
        async with async_db_session() as db, db.begin():
            job = await db.scalar(
                select(VerifyJobModel).where(VerifyJobModel.id == job_id, VerifyJobModel.is_deleted == false())
            )
            if job is None or job.status != "RUNNING":
                logger.warning("核验作业跳过执行（状态不符）: job_id={}", job_id)
                return

            await publish("job.started", job_id, status="RUNNING")
            await publish("stage.entered", job_id, stage="DECIDE")

            index = await get_reference_index()
            rows = (
                await db.scalars(
                    select(VerifyRowModel)
                    .where(VerifyRowModel.job_id == job_id, VerifyRowModel.is_deleted == false())
                    .order_by(VerifyRowModel.row_no.asc())
                )
            ).all()

            cancelled = False
            decided_at = datetime.now(UTC)
            traces: list[VerifyTraceModel] = []
            for position, row in enumerate(rows):
                if position % CANCEL_CHECK_INTERVAL == 0:
                    flag = await db.scalar(
                        select(VerifyJobModel.cancel_requested).where(VerifyJobModel.id == job_id)
                    )
                    if flag:
                        cancelled = True
                        await publish("job.cancel_requested", job_id)
                        break

                row_started = time.perf_counter()
                candidates = index.search(row.raw_name, row.raw_country, top_k=5)
                decision = decide(row.raw_name, row.raw_country, candidates)
                row_elapsed_ms = int((time.perf_counter() - row_started) * 1000)
                decision_dict = decision.to_dict()

                row.verdict = decision_dict["verdict"]
                row.reason_code = decision_dict["reason_code"]
                row.lei = decision_dict["lei"]
                row.matched_name = decision_dict["matched_name"]
                row.matched_jurisdiction = decision_dict["matched_jurisdiction"]
                row.score = decision_dict["score"]
                row.decided_at = decided_at

                traces.append(
                    VerifyTraceModel(
                        row_id=row.id,
                        step_no=1,
                        iteration=1,
                        decided_by="rule",
                        tool=None,
                        input={
                            "raw_name": row.raw_name,
                            "raw_country": row.raw_country,
                            "top_k": 5,
                            "candidates": [asdict(candidate) for candidate in candidates],
                        },
                        output=decision_dict,
                        decision={"source": "rule", "rule_version": job.rule_version, **decision_dict},
                        verdict_attempt=False,
                        elapsed_ms=row_elapsed_ms,
                    )
                )
                await publish(
                    "row.decided",
                    job_id,
                    row_id=row.id,
                    row_no=row.row_no,
                    verdict=decision_dict["verdict"],
                    reason_code=decision_dict["reason_code"],
                )

            if traces:
                db.add_all(traces)

            await publish("stage.left", job_id, stage="DECIDE")
            await publish("stage.entered", job_id, stage="EMIT")

            final_status = "CANCELLED" if cancelled else "DONE"
            elapsed_ms = int((time.perf_counter() - started) * 1000)
            job.status = final_status
            job.elapsed_ms = elapsed_ms
            job.model_calls = 0
            job.finished_at = datetime.now(UTC)

        await publish("job.finished", job_id, status=final_status, elapsed_ms=elapsed_ms)
    except Exception:
        logger.exception("核验作业执行失败: job_id={}", job_id)
        try:
            async with async_db_session() as db, db.begin():
                await db.execute(
                    update(VerifyJobModel)
                    .where(VerifyJobModel.id == job_id)
                    .values(
                        status="FAILED",
                        elapsed_ms=int((time.perf_counter() - started) * 1000),
                        finished_at=datetime.now(UTC),
                    )
                )
        except Exception:
            logger.exception("核验作业失败状态回写失败: job_id={}", job_id)
