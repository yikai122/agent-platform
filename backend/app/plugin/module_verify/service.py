"""单条运行服务：事务内入队，执行由插件生命周期管理。"""

import asyncio
from dataclasses import asdict

from sqlalchemy import func, or_, select, update
from sqlalchemy.exc import IntegrityError

from app.common.enums import RET
from app.core.base_schema import PageResultSchema
from app.core.exceptions import CustomException
from app.plugin.module_verify.adapters.reference_data import SnapshotQualityError, get_reference_adapter
from app.plugin.module_verify.budget import BudgetExhausted, rate_limit
from app.plugin.module_verify.config import get_verify_settings
from app.plugin.module_verify.crud import CONTRACT_VERSION, VerifyRunCRUD
from app.plugin.module_verify.kernel.normalize import normalize_name
from app.plugin.module_verify.model import VerifyDecisionModel, VerifyEvaluationModel, VerifyJobModel, VerifyRowModel, VerifyTraceModel
from app.plugin.module_verify.replay import replay
from app.plugin.module_verify.runtime.provider import model_profiles
from app.plugin.module_verify.runtime.runner import AGENT_VERSION, CONTEXT_VERSION, PROMPT_HASH, PROMPT_VERSION, TOOL_VERSION, stable_hash
from app.plugin.module_verify.samples import SAMPLES, SampleReferenceAdapter
from app.plugin.module_verify.schema import RunCreateSchema, RunOutSchema, VerificationInput
from app.utils.common_util import uuid4_str


class VerifyRunService:
    def __init__(self, auth, db):
        self.auth, self.db = auth, db
        self.crud = VerifyRunCRUD(auth, db)

    async def out(self, job) -> RunOutSchema:
        reviews = await self.crud.reviews(job.id)
        return RunOutSchema(
            run_id=job.uuid, trace_id=job.trace_uuid, status=job.status, input=job.input_data["input"],
            result=(job.result_data or {}).get("public"), usage=job.usage_data or {},
            error={"code": job.error_code, "message": "运行未完成，请查看失败类别或显式重试"} if job.error_code else None,
            versions=(job.config_snapshot or {}).get("versions", {}), review_revision=job.review_revision or 0,
            current_review=self.review_out(reviews[0]) if reviews else None,
            created_time=job.created_time, finished_at=job.finished_at,
        )

    async def create(self, data: RunCreateSchema, *, retry_of=None, mode="agent", enforce_rate=True) -> RunOutSchema:
        config = get_verify_settings()
        if not self.auth.user.id:
            raise CustomException(msg="需要已认证用户", code=RET.UNAUTHORIZED.code)
        if config.rule_version != "r2":
            raise CustomException(msg="当前规则版本不可用", code=RET.CONFLICT.code)
        if enforce_rate:
            try:
                await rate_limit(self.db, self.auth.user.id, config.requests_per_minute)
            except BudgetExhausted as exc:
                raise CustomException(msg="提交过于频繁，请稍后重试", code=RET.TOO_MANY_REQUESTS.code) from exc
        if data.sample_id:
            sample = SAMPLES.get(data.sample_id)
            if sample is None:
                raise CustomException(msg="预置样例不存在", code=RET.NOT_FOUND.code)
            raw = VerificationInput(**sample["input"])
            adapter = SampleReferenceAdapter()
            source_error = None
        else:
            raw = VerificationInput(name=data.name, country=data.country, lei=data.lei)
            try:
                adapter = await asyncio.to_thread(get_reference_adapter, config.data_path)
                source_error = None if adapter else "DATA_SOURCE_UNAVAILABLE"
            except SnapshotQualityError:
                adapter, source_error = None, "DATA_QUALITY_CONFLICT"
        meta = asdict(adapter.meta()) if adapter else None
        profiles = model_profiles(config)
        settings_snapshot = config.snapshot()
        settings_snapshot["candidate_limit"] = config.candidate_limit
        if mode == "baseline":
            settings_snapshot["agent_enabled"] = False
        versions = {"contract": CONTRACT_VERSION, "rule": config.rule_version, "agent": AGENT_VERSION,
                    "prompt": PROMPT_VERSION, "prompt_hash": PROMPT_HASH, "tool": TOOL_VERSION, "context": CONTEXT_VERSION,
                    "trace": "trace-v2", "models": [profile.public() for profile in profiles],
                    "dataset": meta["dataset_id"] if meta else None, "data": meta["version"] if meta else None,
                    "index_checksum": meta["index_checksum"] if meta else None, "sample_set": "demo-v2" if data.sample_id else None}
        fingerprint = stable_hash({"owner": self.auth.user.id, "input": {**raw.model_dump(), "name": normalize_name(raw.name)},
                                   "sample": data.sample_id, "versions": versions, "config": settings_snapshot, "mode": mode})
        if retry_of is not None:
            existing_retry = await self.db.scalar(self.crud.owned().where(VerifyJobModel.retry_of == retry_of).order_by(VerifyJobModel.id.desc()))
            if existing_retry:
                return await self.out(existing_retry)
        existing = await self.db.scalar(self.crud.owned().where(VerifyJobModel.dedupe_key == fingerprint))
        if existing:
            return await self.out(existing)
        private_snapshot = {"versions": versions, "config": settings_snapshot, "meta": meta, "source_error": source_error,
                            "data_root": str(config.data_path), "reference_manifest": getattr(adapter, "manifest", None)}
        try:
            async with self.db.begin_nested():
                job = VerifyJobModel(
                    name=raw.name, status="queued", total_rows=1, created_id=self.auth.user.id,
                    contract_version=CONTRACT_VERSION, trace_uuid=uuid4_str(), input_data={"input": raw.model_dump(), "sample_id": data.sample_id},
                    config_snapshot=private_snapshot, fingerprint=fingerprint, dedupe_key=fingerprint,
                    active_owner=self.auth.user.id, rule_version=config.rule_version, retry_of=retry_of,
                    trace_schema_version="trace-v2", review_revision=0, run_mode=mode,
                    dataset_version=(meta or {}).get("dataset_id", "")[:32] or None, data_version=(meta or {}).get("version", "")[:32] or None,
                )
                self.db.add(job)
                await self.db.flush()
                self.db.add(VerifyRowModel(job_id=job.id, row_no=1, raw_name=raw.name, raw_country=raw.country,
                                          status="queued", trace_id=job.trace_uuid, rule_version=config.rule_version))
                await self.db.flush()
        except IntegrityError as exc:
            existing = await self.db.scalar(self.crud.owned().where(VerifyJobModel.dedupe_key == fingerprint))
            if existing:
                return await self.out(existing)
            raise CustomException(msg="已有运行中的核验，请等待其结束", code=RET.TOO_MANY_REQUESTS.code) from exc
        return await self.out(job)

    async def detail(self, run_id):
        return await self.out(await self.crud.owned_run(run_id))

    async def page(self, page_no, page_size, status=None):
        jobs, total = await self.crud.list_runs(page_no, page_size, status)
        return PageResultSchema[RunOutSchema](page_no=page_no, page_size=page_size, total=total,
                                             has_next=page_no * page_size < total, items=[await self.out(job) for job in jobs])

    async def retry(self, run_id):
        job = await self.crud.owned_run(run_id)
        if job.status != "failed":
            raise CustomException(msg="只有失败运行可以重试", code=RET.CONFLICT.code)
        data = RunCreateSchema(sample_id=job.input_data["sample_id"]) if job.input_data.get("sample_id") else RunCreateSchema(**job.input_data["input"])
        return await self.create(data, retry_of=job.id, mode=job.run_mode)

    async def trace(self, run_id):
        job = await self.crud.owned_run(run_id)
        steps = await self.crud.traces(job.id)
        return {"trace_id": job.trace_uuid, "versions": (job.config_snapshot or {}).get("versions", {}),
                "complete": job.status == "completed" and bool(job.result_data),
                "steps": [{"step": row.step_no, "phase": row.phase, "elapsed_ms": row.elapsed_ms,
                           "data": row.observation_digest or {}, "created_time": row.created_time} for row in steps]}

    async def replay(self, run_id):
        job = await self.crud.owned_run(run_id)
        report = replay((job.result_data or {}).get("replay"))
        return {"trace_id": job.trace_uuid, **report}

    @staticmethod
    def review_out(record):
        return {"id": record.id, "from_verdict": record.from_verdict, "verdict": record.to_verdict, "lei": record.matched_lei,
                "operator_id": record.operator_id, "reason": record.reason, "evidence_refs": record.evidence_refs,
                "created_time": record.created_time}

    async def reviews(self, run_id):
        job = await self.crud.owned_run(run_id)
        return [self.review_out(record) for record in await self.crud.reviews(job.id)]

    async def review(self, run_id, data):
        job = await self.crud.owned_run(run_id)
        if job.status != "completed" or not job.result_data:
            raise CustomException(msg="只能复核已完成且有证据的运行", code=RET.CONFLICT.code)
        changed = await self.db.execute(update(VerifyJobModel).where(
            VerifyJobModel.id == job.id, VerifyJobModel.review_revision == data.expected_revision,
        ).values(review_revision=data.expected_revision + 1))
        if changed.rowcount != 1:
            raise CustomException(msg="人工记录已更新，请刷新后重试", code=RET.CONFLICT.code)
        row = await self.crud.row(job.id)
        record = VerifyDecisionModel(row_id=row.id, from_verdict=job.result_data["public"]["final"]["verdict"],
                                     to_verdict=data.verdict, matched_lei=data.lei, operator_id=self.auth.user.id,
                                     reason=data.reason, evidence_refs=[job.trace_uuid, *data.evidence_refs])
        self.db.add(record)
        await self.db.flush()
        step = await self.db.scalar(select(func.coalesce(func.max(VerifyTraceModel.step_no), 0)).where(VerifyTraceModel.job_id == job.id))
        self.db.add(VerifyTraceModel(
            trace_id=job.trace_uuid, job_id=job.id, row_id=row.id, attempt_no=1, step_no=step + 1,
            iteration=step + 1, phase="review", decided_by="human", elapsed_ms=0,
            observation_digest={"status": "completed", "review_id": record.id, "operator_id": self.auth.user.id,
                                "from_verdict": record.from_verdict, "verdict": data.verdict,
                                "reason": data.reason, "evidence_refs": record.evidence_refs, "lei": data.lei},
        ))
        await self.db.flush()
        return self.review_out(record)

    async def evaluations(self, report_id=None):
        query = select(VerifyEvaluationModel).where(VerifyEvaluationModel.is_deleted.is_(False),
                                                   or_(VerifyEvaluationModel.created_id == self.auth.user.id, VerifyEvaluationModel.is_public.is_(True)))
        if report_id:
            item = await self.db.scalar(query.where(VerifyEvaluationModel.uuid == report_id))
            if item is None:
                raise CustomException(msg="评测报告不存在", code=RET.NOT_FOUND.code)
            return {"report_id": item.uuid, "version": item.version, "report": item.report}
        reports = (await self.db.scalars(query.order_by(VerifyEvaluationModel.id.desc()).limit(100))).all()
        return [{"report_id": item.uuid, "version": item.version, "created_time": item.created_time,
                 "summary": item.report.get("summary", {})} for item in reports]
