"""Trace、静态回放与人工改判契约。

回放只消费已保存证据，断言零外部调用与零业务写入；人工改判只追加记录，
不得覆盖系统原判。
"""

from __future__ import annotations

import json
import uuid

import pytest
from sqlalchemy import delete, select, update

from app.common.enums import RET
from app.core.database import async_db_session
from app.plugin.module_verify.executor import TraceWriteError, VerifyExecutor, safe_payload
from app.plugin.module_verify.model import VerifyBudgetModel, VerifyJobModel, VerifyTraceModel
from app.plugin.module_verify.runtime.provider import ModelProvider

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


def _create(test_client, headers: dict[str, str], payload: dict = SAMPLE_AUTO) -> dict:
    """提交一次运行并返回 data 段。"""
    resp = test_client.post("/verify/runs", json=payload, headers=headers)
    assert resp.status_code == 200, resp.text
    assert resp.json()["code"] == RET.OK.code
    return resp.json()["data"]


def _execute_queued(test_client) -> None:
    """领取并执行当前排队运行。"""

    async def _work() -> None:
        executor = VerifyExecutor()
        claim = await executor.claim()
        assert claim is not None
        await executor.execute(*claim)

    test_client.portal.call(_work)


def _completed(test_client, headers: dict[str, str]) -> dict:
    """创建并执行完成一条运行。"""
    run = _create(test_client, headers)
    _execute_queued(test_client)
    return run


def _mutate_result(test_client, run_id: str, mutate) -> None:
    """按给定回调改写已保存的结果证据。"""

    async def _apply() -> None:
        async with async_db_session() as db:
            job = await db.scalar(select(VerifyJobModel).where(VerifyJobModel.uuid == run_id))
            job.result_data = mutate(job.result_data)
            await db.commit()

    test_client.portal.call(_apply)


# ── Trace ────────────────────────────────────────────────────────────────────


def test_trace_records_key_steps_usage_and_termination(test_client, admin) -> None:
    """关键步骤、用量与终止原因均进入 Trace，且步骤按序编号。"""
    run = _completed(test_client, admin)
    trace = test_client.get(f"/verify/runs/{run['run_id']}/trace", headers=admin).json()["data"]

    assert trace["trace_id"] == run["trace_id"]
    assert trace["complete"] is True
    assert [step["phase"] for step in trace["steps"]] == ["normalize", "block", "decide", "emit"]
    assert [step["step"] for step in trace["steps"]] == [1, 2, 3, 4]
    assert trace["steps"][0]["data"]["normalized_name"] == "example acme"
    assert trace["steps"][2]["data"]["baseline"]["verdict"] == "AUTO"
    assert trace["steps"][2]["data"]["limits"] == {"auto": 0.92, "multi": 0.75, "gap": 0.03, "max_candidates": 50}
    assert trace["steps"][3]["data"]["termination_reason"] == "baseline_auto"
    assert trace["steps"][3]["data"]["model_calls"] == 0
    assert trace["steps"][3]["data"]["tool_calls"] == 0
    assert trace["versions"]["contract"] == "runs-v2"
    assert trace["versions"]["trace"] == "trace-v2"


def test_trace_is_incomplete_before_execution(test_client, admin) -> None:
    """未完成运行不提供完整 Trace。"""
    run = _create(test_client, admin)
    trace = test_client.get(f"/verify/runs/{run['run_id']}/trace", headers=admin).json()["data"]
    assert trace["complete"] is False
    assert trace["steps"] == []
    assert trace["versions"]["rule"] == "r2"


def test_safe_payload_drops_sensitive_fields() -> None:
    """Trace 载荷剔除密钥、凭据与思维链字段，保留其余内容。"""
    payload = {
        "api_key": "secret",
        "API_KEY": "secret",
        "authorization": "bearer",
        "password": "pwd",
        "system_prompt": "prompt",
        "reasoning_content": "thinking",
        "chain_of_thought": "steps",
        "keep": 1,
        "nested": [{"api_key": "secret", "keep": 2}],
    }
    assert safe_payload(payload) == {"keep": 1, "nested": [{"keep": 2}]}


def test_trace_write_failure_marks_run_failed(test_client, admin, monkeypatch) -> None:
    """Trace 写入失败时运行以 TRACE_WRITE_FAILED 收尾，不留下半截结果。"""

    async def _boom(self, phase, payload):
        raise TraceWriteError("Trace写入失败")

    monkeypatch.setattr("app.plugin.module_verify.executor.TraceSink.emit", _boom)
    run = _create(test_client, admin)
    _execute_queued(test_client)

    detail = test_client.get(f"/verify/runs/{run['run_id']}", headers=admin).json()["data"]
    assert detail["status"] == "failed"
    assert detail["error"]["code"] == "TRACE_WRITE_FAILED"
    assert detail["result"] is None


# ── 静态回放 ─────────────────────────────────────────────────────────────────


def test_replay_is_consistent_without_external_calls(test_client, admin, monkeypatch) -> None:
    """回放不访问模型，重算结果与已保存判定一致。"""
    run = _completed(test_client, admin)

    async def _forbidden(*args, **kwargs):
        raise AssertionError("回放不得访问外部模型")

    monkeypatch.setattr(ModelProvider, "request", _forbidden)
    report = test_client.post(f"/verify/runs/{run['run_id']}/replay", headers=admin).json()["data"]
    assert report["complete"] is True
    assert report["consistent"] is True
    assert report["reason"] == "matched"
    assert report["external_calls"] == 0
    assert report["business_writes"] == 0
    assert report["actual"]["verdict"] == "AUTO"


def test_replay_does_not_mutate_stored_evidence(test_client, admin) -> None:
    """回放前后结果证据、Trace 行数与改判版本均不变。"""
    run = _completed(test_client, admin)

    async def _snapshot() -> tuple:
        async with async_db_session() as db:
            job = await db.scalar(select(VerifyJobModel).where(VerifyJobModel.uuid == run["run_id"]))
            traces = list((await db.scalars(select(VerifyTraceModel).where(VerifyTraceModel.job_id == job.id))).all())
            return json.dumps(job.result_data, sort_keys=True, default=str), len(traces), job.review_revision

    before = test_client.portal.call(_snapshot)
    assert test_client.post(f"/verify/runs/{run['run_id']}/replay", headers=admin).status_code == 200
    assert test_client.portal.call(_snapshot) == before


def test_replay_reports_missing_evidence(test_client, admin) -> None:
    """证据缺失时明确报告缺失项，不猜测结论。"""
    run = _completed(test_client, admin)
    _mutate_result(test_client, run["run_id"], lambda data: {**data, "replay": None})

    report = test_client.post(f"/verify/runs/{run['run_id']}/replay", headers=admin).json()["data"]
    assert report["complete"] is False
    assert report["reason"] == "TRACE_MISSING"
    assert report["consistent"] is None
    assert "expected" in report["missing"]


def test_replay_rejects_mismatched_rule_version(test_client, admin) -> None:
    """规则版本不匹配时拒绝回放并说明原因。"""
    run = _completed(test_client, admin)
    _mutate_result(
        test_client,
        run["run_id"],
        lambda data: {**data, "replay": {**data["replay"], "rule_version": "r1"}},
    )

    report = test_client.post(f"/verify/runs/{run['run_id']}/replay", headers=admin).json()["data"]
    assert report["complete"] is False
    assert report["missing"] == ["matching_rule_version"]


def test_replay_rejects_incomplete_candidate_evidence(test_client, admin) -> None:
    """候选证据字段不完整时按证据无效处理。"""
    run = _completed(test_client, admin)

    def _drop_field(data):
        replay = data["replay"]
        candidate = {key: value for key, value in replay["candidates"][0].items() if key != "verified"}
        return {**data, "replay": {**replay, "candidates": [candidate, *replay["candidates"][1:]]}}

    _mutate_result(test_client, run["run_id"], _drop_field)

    report = test_client.post(f"/verify/runs/{run['run_id']}/replay", headers=admin).json()["data"]
    assert report["complete"] is False
    assert report["missing"] == ["valid_evidence"]


def test_replay_reports_mismatch_when_expected_verdict_changed(test_client, admin) -> None:
    """保存的判定被改动时回放给出差异明细。"""
    run = _completed(test_client, admin)
    _mutate_result(
        test_client,
        run["run_id"],
        lambda data: {**data, "replay": {**data["replay"], "expected": {**data["replay"]["expected"], "verdict": "MULTI"}}},
    )

    report = test_client.post(f"/verify/runs/{run['run_id']}/replay", headers=admin).json()["data"]
    assert report["complete"] is True
    assert report["consistent"] is False
    assert report["reason"] == "REPLAY_MISMATCH"
    assert report["differences"]["verdict"] == {"expected": "MULTI", "actual": "AUTO"}


def test_replay_reports_candidate_score_drift(test_client, admin) -> None:
    """保存的候选分数与重算不一致时同样报告差异。"""
    run = _completed(test_client, admin)

    def _drift(data):
        replay = data["replay"]
        candidate = {**replay["candidates"][0], "score": 0.5}
        return {**data, "replay": {**replay, "candidates": [candidate, *replay["candidates"][1:]]}}

    _mutate_result(test_client, run["run_id"], _drift)

    report = test_client.post(f"/verify/runs/{run['run_id']}/replay", headers=admin).json()["data"]
    assert report["complete"] is True
    assert report["consistent"] is False
    assert "candidate_scores" in report["differences"]


# ── 人工改判 ─────────────────────────────────────────────────────────────────


def test_review_appends_record_and_keeps_system_verdict(test_client, admin) -> None:
    """人工改判只追加记录与 Trace，系统原判与改判版本分别可见。"""
    run = _completed(test_client, admin)
    resp = test_client.post(
        f"/verify/runs/{run['run_id']}/reviews",
        json={"verdict": "MULTI", "reason": "人工复核", "evidence_refs": ["manual-1"], "expected_revision": 0},
        headers=admin,
    )
    assert resp.status_code == 200, resp.text
    record = resp.json()["data"]
    assert record["from_verdict"] == "AUTO"
    assert record["verdict"] == "MULTI"
    assert record["evidence_refs"] == [run["trace_id"], "manual-1"]

    detail = test_client.get(f"/verify/runs/{run['run_id']}", headers=admin).json()["data"]
    assert detail["result"]["final"]["verdict"] == "AUTO"
    assert detail["review_revision"] == 1
    assert detail["current_review"]["verdict"] == "MULTI"

    reviews = test_client.get(f"/verify/runs/{run['run_id']}/reviews", headers=admin).json()["data"]
    assert len(reviews) == 1

    trace = test_client.get(f"/verify/runs/{run['run_id']}/trace", headers=admin).json()["data"]
    assert trace["steps"][-1]["phase"] == "review"
    assert trace["steps"][-1]["data"]["from_verdict"] == "AUTO"
    assert trace["steps"][-1]["data"]["verdict"] == "MULTI"


def test_review_rejects_stale_revision(test_client, admin) -> None:
    """并发改判按版本校验，过期版本返回 409。"""
    run = _completed(test_client, admin)
    payload = {"verdict": "MULTI", "reason": "人工复核", "evidence_refs": ["manual-1"], "expected_revision": 0}
    assert test_client.post(f"/verify/runs/{run['run_id']}/reviews", json=payload, headers=admin).status_code == 200
    assert test_client.post(f"/verify/runs/{run['run_id']}/reviews", json=payload, headers=admin).status_code == 409


def test_review_rejects_unfinished_run(test_client, admin) -> None:
    """未完成运行不可改判。"""
    run = _create(test_client, admin)
    resp = test_client.post(
        f"/verify/runs/{run['run_id']}/reviews",
        json={"verdict": "MULTI", "reason": "人工复核", "evidence_refs": ["manual-1"], "expected_revision": 0},
        headers=admin,
    )
    assert resp.status_code == 409, resp.text


def test_review_requires_lei_for_auto_verdict(test_client, admin) -> None:
    """人工确认 AUTO 必须提供有效 LEI。"""
    run = _completed(test_client, admin)
    resp = test_client.post(
        f"/verify/runs/{run['run_id']}/reviews",
        json={"verdict": "AUTO", "reason": "人工确认", "evidence_refs": ["manual-1"], "expected_revision": 0},
        headers=admin,
    )
    assert resp.status_code == 422, resp.text


def test_review_requires_permission(test_client, admin) -> None:
    """未认证返回 401，无改判权限返回 403。"""
    run = _completed(test_client, admin)
    payload = {"verdict": "MULTI", "reason": "人工复核", "evidence_refs": ["manual-1"], "expected_revision": 0}
    assert test_client.post(f"/verify/runs/{run['run_id']}/reviews", json=payload).status_code == 401
    assert test_client.post(f"/verify/runs/{run['run_id']}/reviews", json=payload, headers=_login(test_client, "user", "123456")).status_code == 403


def test_review_does_not_feed_evaluation_results(test_client, admin) -> None:
    """人工改判不改变系统原判，评测摘要也不读取人工覆盖结果。"""
    run = _completed(test_client, admin)
    assert test_client.post(
        f"/verify/runs/{run['run_id']}/reviews",
        json={"verdict": "UNABLE", "reason": "人工复核", "evidence_refs": ["manual-1"], "expected_revision": 0},
        headers=admin,
    ).status_code == 200

    detail = test_client.get(f"/verify/runs/{run['run_id']}", headers=admin).json()["data"]
    assert detail["result"]["final"]["verdict"] == "AUTO"
    assert detail["result"]["baseline"]["verdict"] == "AUTO"

    evaluations = test_client.get("/verify/evaluations", headers=admin)
    assert evaluations.status_code == 200
    assert evaluations.json()["data"] == []


def test_review_unknown_run_returns_404(test_client, admin) -> None:
    """改判不存在的运行返回 404。"""
    resp = test_client.post(
        f"/verify/runs/{uuid.uuid4()}/reviews",
        json={"verdict": "MULTI", "reason": "人工复核", "evidence_refs": ["manual-1"], "expected_revision": 0},
        headers=admin,
    )
    assert resp.status_code == 404, resp.text
