"""规则内核契约：无 I/O、AUTO 门槛原因码边界、原因码分类完整性与完整结果契约。

纯函数用例，不依赖数据库、网络与环境变量。
"""

from __future__ import annotations

import ast
import asyncio
import inspect
from dataclasses import FrozenInstanceError, asdict, replace
from decimal import Decimal
from pathlib import Path

import pytest

from app.plugin.module_verify.config import VerifySettings
from app.plugin.module_verify.kernel import decide as decide_module
from app.plugin.module_verify.kernel import match as match_module
from app.plugin.module_verify.kernel import normalize as normalize_module
from app.plugin.module_verify.kernel import reasons
from app.plugin.module_verify.kernel.decide import Thresholds, decide
from app.plugin.module_verify.kernel.match import Candidate, ScoredCandidate, rank_candidates
from app.plugin.module_verify.replay import replay
from app.plugin.module_verify.runtime.runner import execute_verification
from app.plugin.module_verify.samples import SampleReferenceAdapter
from app.plugin.module_verify.schema import DecisionSchema, RunResultSchema, VerificationInput

IO_MODULES = {"sqlalchemy", "httpx", "openai", "requests", "aiohttp", "socket", "subprocess", "pathlib", "os", "sqlite3", "shutil"}


def _scored(lei: str = "L1", name: str = "Acme", score: float = 0.99, **fields) -> ScoredCandidate:
    actual_lei = {"L1": "529900T8BM49AURSDO55", "L2": "5493001KJTIIGC8Y1R12"}.get(lei, lei)
    return ScoredCandidate(candidate=Candidate(lei=actual_lei, name=name, **fields), score=score)


# ── 无 I/O 与纯函数性 ────────────────────────────────────────────────────────


@pytest.mark.parametrize("module", [normalize_module, match_module, decide_module, reasons])
def test_kernel_modules_import_no_io_dependencies(module) -> None:
    """内核模块不得导入数据库、网络、文件或进程相关依赖。"""
    source = Path(inspect.getsourcefile(module)).read_text(encoding="utf-8")
    imported: set[str] = set()
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Import):
            imported.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            imported.add(node.module)
    assert not {name.split(".")[0] for name in imported} & IO_MODULES, imported


def test_kernel_is_deterministic_and_does_not_mutate_input() -> None:
    """同输入重复判定结果一致，且不修改传入候选列表。"""
    candidates = [Candidate(lei="529900T8BM49AURSDO55", name="Acme", jurisdiction="US")]
    snapshot = list(candidates)
    first = decide("Acme", "US", rank_candidates("Acme", candidates))
    second = decide("Acme", "US", rank_candidates("Acme", candidates))
    assert asdict(first) == asdict(second)
    assert candidates == snapshot


def test_thresholds_are_immutable() -> None:
    """阈值快照在单作业内不可变。"""
    limits = Thresholds(auto=0.9)
    with pytest.raises(FrozenInstanceError):
        limits.auto = 0.5  # type: ignore[misc]


def test_decision_exposes_full_contract_fields() -> None:
    """判定结果字段集合与对外决策契约一致。"""
    decision = decide("Acme", "US", [_scored(jurisdiction="US")])
    assert set(asdict(decision)) == set(DecisionSchema.model_fields)
    assert DecisionSchema.model_validate(asdict(decision)).verdict == "AUTO"


# ── AUTO 门槛与原因码边界 ────────────────────────────────────────────────────


@pytest.mark.parametrize(
    ("candidate_fields", "reason"),
    [
        ({"status": "INACTIVE"}, reasons.DATA_QUALITY_CONFLICT),
        ({"verified": False}, reasons.DATA_QUALITY_CONFLICT),
        ({"lei": "BAD"}, reasons.EVIDENCE_INCOMPLETE),
        ({"name": ""}, reasons.EVIDENCE_INCOMPLETE),
        ({"jurisdiction": None}, reasons.EVIDENCE_INCOMPLETE),
        ({"source": "semantic"}, reasons.EVIDENCE_INCOMPLETE),
        ({"source": "memory"}, reasons.EVIDENCE_INCOMPLETE),
    ],
    ids=["inactive", "unverified", "bad-lei", "empty-name", "no-jurisdiction", "semantic-source", "memory-source"],
)
def test_auto_gates_report_exact_reason_codes(candidate_fields, reason) -> None:
    """任一 AUTO 门槛不满足时给出精确原因码，且不得判为 AUTO。"""
    top = _scored(jurisdiction="US")
    blocked = replace(top, candidate=replace(top.candidate, **candidate_fields))
    decision = decide("Acme", "US", [blocked])
    assert decision.verdict != "AUTO"
    assert decision.reason_code == reason


def test_auto_requires_score_gap_and_single_candidate() -> None:
    """多候选一律 MULTIPLE_CANDIDATES，分差再大也不例外。"""
    decision = decide("Acme", "US", [_scored(score=1.0, jurisdiction="US"), _scored("L2", "Other", 0.1, jurisdiction="US")])
    assert decision.verdict == "MULTI"
    assert decision.reason_code == reasons.MULTIPLE_CANDIDATES
    assert decision.score_gap == 0.9


@pytest.mark.parametrize(
    ("score", "verdict", "reason"),
    [
        (0.7499, "UNABLE", reasons.LOW_CONFIDENCE),
        (0.75, "MULTI", reasons.LOW_CONFIDENCE),
        (0.9199, "MULTI", reasons.LOW_CONFIDENCE),
        (0.92, "AUTO", reasons.AUTO_EVIDENCE_SATISFIED),
    ],
)
def test_threshold_boundaries_report_exact_reason_codes(score, verdict, reason) -> None:
    """阈值两侧的判定与原因码精确对应。"""
    decision = decide("Acme", "US", [_scored(score=score, jurisdiction="US")])
    assert decision.verdict == verdict
    assert decision.reason_code == reason


def test_gate_precedence_is_fixed() -> None:
    """判定顺序固定：输入 → 数据可用 → 数据质量 → 候选规模 → 召回 → 分数 → 辖区。"""
    overflow = [_scored(f"L{index}", "Acme", 0.99, jurisdiction="US") for index in range(51)]
    assert decide("", "US", [], data_available=False).reason_code == reasons.INPUT_NAME_MISSING
    assert decide("Acme", "US", [], data_available=False).reason_code == reasons.DATA_SOURCE_UNAVAILABLE
    assert decide("Acme", "US", overflow, data_quality_valid=False).reason_code == reasons.DATA_QUALITY_CONFLICT
    assert decide("Acme", "US", overflow).reason_code == reasons.CANDIDATE_OVERFLOW
    assert decide("Acme", "US", []).reason_code == reasons.NO_CANDIDATE
    assert decide("Acme", "中国", [_scored(score=0.5, jurisdiction="US")]).reason_code == reasons.LOW_CONFIDENCE
    assert decide("Acme", "中国", [_scored(jurisdiction="US")]).reason_code == reasons.COUNTRY_MISMATCH
    assert decide("Acme", "US", [_scored(jurisdiction="US")], raw_lei="5493001KJTIIGC8Y1R12").reason_code == reasons.DATA_QUALITY_CONFLICT


def test_every_decision_reason_code_is_in_closed_set() -> None:
    """任何判定分支产生的原因码都必须在闭集内。"""
    produced = {
        decide("", "US", []).reason_code,
        decide("Acme", "US", []).reason_code,
        decide("Acme", "US", [_scored(score=0.5)]).reason_code,
        decide("Acme", "US", [_scored(jurisdiction="US")]).reason_code,
        decide("Acme", "US", [_scored("L1", "Acme", 0.99, jurisdiction="US"), _scored("L2", "Other", 0.98, jurisdiction="US")]).reason_code,
        decide("Acme", "中国", [_scored(jurisdiction="US")]).reason_code,
        decide("Acme", "US", [_scored(jurisdiction="US")], data_available=False).reason_code,
        decide("Acme", "US", [_scored(jurisdiction="US")], data_quality_valid=False).reason_code,
    }
    assert produced <= reasons.ALL_REASON_CODES
    assert None not in produced


def test_reason_codes_are_fully_classified() -> None:
    """闭集内每个原因码都有失败分类，且只有 transient 分类可重试。"""
    assert {code: reasons.category_of(code) for code in reasons.ALL_REASON_CODES if reasons.category_of(code) is None} == {}
    for code in reasons.ALL_REASON_CODES:
        assert reasons.is_retryable(code) is (reasons.category_of(code) == "transient")


# ── 完整结果契约 ─────────────────────────────────────────────────────────────


class _Events:
    def __init__(self):
        self.items = []

    async def __call__(self, phase, payload):
        self.items.append((phase, payload))


class _Ledger:
    async def reserve(self, profile, input_bound, output_bound):  # pragma: no cover - 基线路径不触发
        raise AssertionError("基线路径不得预留预算")

    async def settle(self, *args, **kwargs):  # pragma: no cover - 基线路径不触发
        raise AssertionError("基线路径不得结算")


def _run_baseline():
    config = VerifySettings(_env_file=None, agent_enabled=False, run_budget_usd=None, daily_budget_usd=None)
    events = _Events()
    result = asyncio.run(
        execute_verification(
            VerificationInput(name="Example Acme Ltd", country="US"),
            SampleReferenceAdapter(),
            config,
            [],
            _Ledger(),
            events,
        )
    )
    return result, events


def test_public_result_matches_schema_contract() -> None:
    """对外结果字段集合与响应契约一致，且可直接校验通过。"""
    result, _events = _run_baseline()
    public = result["public"]
    assert set(public) == set(RunResultSchema.model_fields)
    validated = RunResultSchema.model_validate(public)
    assert validated.final.verdict == "AUTO"
    assert validated.baseline.verdict == "AUTO"
    assert validated.agent_used is False
    assert validated.termination_reason == "baseline_auto"
    assert validated.suggestion is None
    assert validated.synthetic is True
    assert set(public["candidates"][0]) == {"lei", "name", "jurisdiction", "source", "status", "verified", "score"}
    assert set(result) == {"public", "replay", "elapsed_ms", "tool_calls"}


def test_replay_evidence_satisfies_static_replay_contract() -> None:
    """运行产出的回放证据可被静态回放直接消费且结论一致。"""
    result, _events = _run_baseline()
    evidence = result["replay"]
    assert set(evidence) == {"schema_version", "rule_version", "input", "limits", "candidates", "data_available", "data_quality_valid", "expected"}
    report = replay(evidence)
    assert report["complete"] is True
    assert report["consistent"] is True
    assert report["external_calls"] == 0
    assert report["business_writes"] == 0


def test_baseline_run_emits_no_model_or_budget_activity() -> None:
    """基线已达 AUTO 时不产生模型、上下文或预算事件。"""
    _result, events = _run_baseline()
    assert [phase for phase, _payload in events.items] == ["normalize", "block", "decide", "emit"]


def test_budget_and_price_are_not_required_for_baseline() -> None:
    """基线判定不依赖模型预算与价格配置。"""
    config = VerifySettings(_env_file=None, run_budget_usd=None, daily_budget_usd=None, model_prices={})
    result = asyncio.run(
        execute_verification(
            VerificationInput(name="Example Acme Ltd", country="US"),
            SampleReferenceAdapter(),
            config,
            [],
            _Ledger(),
            _Events(),
        )
    )
    assert result["public"]["final"]["verdict"] == "AUTO"
    assert result["public"]["termination_reason"] == "baseline_auto"
    assert result["tool_calls"] == 0
    assert Decimal(result["public"]["candidates"][0]["score"]) >= config.auto_threshold
