"""M3 规则内核单测：归一化、打分、三档判定与原因码分类。

纯函数用例，不依赖数据库/网络/环境变量。
"""

from __future__ import annotations

from dataclasses import replace

import pytest

from app.plugin.module_verify.kernel import reasons
from app.plugin.module_verify.kernel.decide import (
    VERDICT_AUTO,
    VERDICT_MULTI,
    VERDICT_UNABLE,
    Thresholds,
    decide,
)
from app.plugin.module_verify.kernel.match import Candidate, ScoredCandidate, rank_candidates, score_names
from app.plugin.module_verify.kernel.normalize import blocking_keys, normalize_country, normalize_name


def _scored(lei: str, name: str, score: float, *, jurisdiction: str | None = None, source: str = "lexical") -> ScoredCandidate:
    actual_lei = {"L1": "529900T8BM49AURSDO55", "L2": "5493001KJTIIGC8Y1R12"}.get(lei, lei)
    return ScoredCandidate(candidate=Candidate(lei=actual_lei, name=name, jurisdiction=jurisdiction, source=source), score=score)


# ── 归一化 ──


def test_normalize_strips_legal_suffix_and_punctuation() -> None:
    assert normalize_name("ACME CO., LTD.") == "acme"
    assert normalize_name("Acme Company Limited") == "acme"
    assert normalize_name("ＡＣＭＥ　ＬＴＤ") == "acme"
    assert normalize_name("  ") == ""
    assert normalize_name(None) == ""


def test_normalize_keeps_business_words() -> None:
    # 只剥法律实体形式，不把 Group/Holdings 一起剥掉
    assert normalize_name("Acme Group Holdings Ltd") == "acme group holdings"


def test_normalize_cjk_removes_spaces_and_company_suffix() -> None:
    assert normalize_name("腾讯科技（深圳）有限公司") == "腾讯科技深圳"
    assert normalize_name(" 腾讯科技(深圳) 有限公司 ") == "腾讯科技深圳"


def test_normalize_country_aliases() -> None:
    assert normalize_country("中国") == "CN"
    assert normalize_country("香港") == "HK"
    assert normalize_country("United States") == "US"
    assert normalize_country("US-DE") == "US"
    assert normalize_country("Narnia") is None
    assert normalize_country(None) is None


def test_blocking_keys() -> None:
    assert blocking_keys("acme") == ["acme"]
    assert blocking_keys("acme group holdings") == ["acme", "grou", "hold"]
    assert blocking_keys("腾讯科技深圳")[0] == "腾讯科技"
    assert blocking_keys("") == []


# ── 打分与排序 ──


def test_score_names_exact_containment_and_partial() -> None:
    assert score_names("acme", "acme") == 1.0
    assert score_names("acme", "acme holdings") == 0.95
    assert 0.0 < score_names("acme", "acme international") < 1.0
    assert score_names("", "acme") == 0.0


def test_rank_candidates_dedupes_and_sorts() -> None:
    candidates = [
        Candidate(lei="L1", name="ACME LTD", jurisdiction="US"),
        Candidate(lei="L2", name="Acme Corporation", jurisdiction="US"),
        Candidate(lei="L1", name="ACME LTD", jurisdiction="US"),
    ]
    ranked = rank_candidates("Acme Ltd", candidates)
    assert len(ranked) == 2
    assert ranked[0].candidate.lei == "L1"
    assert ranked[0].score == 1.0
    assert rank_candidates("", candidates) == []


# ── 三档判定 ──


def test_decide_input_missing() -> None:
    assert decide("", "CN", []).verdict == VERDICT_UNABLE
    assert decide("   ", "CN", []).reason_code == reasons.INPUT_NAME_MISSING
    assert decide("###", "CN", []).reason_code == reasons.INPUT_NAME_MISSING


def test_decide_no_candidate_and_low_confidence() -> None:
    assert decide("Acme", "US", []).reason_code == reasons.NO_CANDIDATE
    low = [_scored("L1", "Acme", 0.5)]
    assert decide("Acme", "US", low).reason_code == reasons.LOW_CONFIDENCE


def test_decide_auto_requires_lexical_and_gap() -> None:
    single = [_scored("L1", "Acme", 0.99, jurisdiction="US")]
    decision = decide("Acme", "US", single)
    assert decision.verdict == VERDICT_AUTO
    assert decision.lei == "529900T8BM49AURSDO55"
    assert decision.matched_name == "Acme"
    assert decision.candidate_source == "lexical"
    assert decision.reason_code == reasons.AUTO_EVIDENCE_SATISFIED


def test_decide_gap_too_small_stays_multi() -> None:
    scored = [_scored("L1", "Acme", 0.98), _scored("L2", "Acme Holdings", 0.97)]
    decision = decide("Acme", None, scored)
    assert decision.verdict == VERDICT_MULTI


def test_decide_non_lexical_never_auto() -> None:
    scored = [_scored("L1", "Acme", 0.99, source="semantic")]
    decision = decide("Acme", None, scored)
    assert decision.verdict == VERDICT_MULTI
    assert decision.candidate_source == "semantic"


def test_decide_country_mismatch_blocks_auto() -> None:
    scored = [_scored("L1", "Acme", 0.99, jurisdiction="US")]
    decision = decide("Acme", "中国", scored)
    assert decision.verdict == VERDICT_MULTI
    assert decision.reason_code == reasons.COUNTRY_MISMATCH


def test_decide_unknown_country_blocks_auto() -> None:
    """entity-verification → AUTO证据门槛 → 辖区证据缺失。"""
    scored = [_scored("L1", "Acme", 0.99, jurisdiction="US")]
    decision = decide("Acme", "Narnia", scored)
    assert decision.verdict == VERDICT_MULTI
    assert decision.reason_code == reasons.EVIDENCE_INCOMPLETE


def test_decide_candidate_overflow() -> None:
    scored = [_scored(f"L{index}", "Acme", 0.99) for index in range(51)]
    assert decide("Acme", None, scored).reason_code == reasons.CANDIDATE_OVERFLOW
    # 放宽上限后同分候选触发 gap 规则，仍不能 AUTO
    assert decide("Acme", None, scored, Thresholds(max_candidates=100)).verdict == VERDICT_MULTI


def test_decide_custom_thresholds() -> None:
    scored = [_scored("L1", "Acme", 0.80)]
    assert decide("Acme", None, scored, Thresholds(auto=0.9, multi=0.6)).verdict == VERDICT_MULTI


# ── 原因码分类 ──


def test_reason_codes_are_closed_set() -> None:
    assert reasons.INPUT_NAME_MISSING in reasons.ALL_REASON_CODES
    assert reasons.EXECUTOR_CRASH in reasons.ALL_REASON_CODES
    assert len(reasons.ALL_REASON_CODES) == 28


def test_reason_categories_and_retryability() -> None:
    assert reasons.is_retryable(reasons.MODEL_UNAVAILABLE) is True
    assert reasons.is_retryable(reasons.NO_CANDIDATE) is False
    assert reasons.is_retryable(reasons.DATA_VERSION_MISSING) is False
    assert reasons.is_retryable(reasons.AGENT_TIMEOUT) is False
    assert reasons.category_of(reasons.TOOL_ERROR) == "transient"
    assert reasons.category_of(reasons.EXECUTOR_CRASH) == "agent-terminal"
    assert reasons.category_of("NOT_A_CODE") is None


@pytest.mark.parametrize("country", [None, "", "XX", "Narnia"])
def test_auto_never_assumes_country(country) -> None:
    result = decide("Acme", country, [_scored("L1", "Acme", 1.0, jurisdiction="US")])
    assert result.verdict == VERDICT_MULTI
    assert result.reason_code == reasons.EVIDENCE_INCOMPLETE


@pytest.mark.parametrize("field,value", [("lei", "BAD"), ("jurisdiction", None), ("status", "INACTIVE"), ("verified", False), ("name", "")])
def test_auto_requires_complete_verified_candidate(field, value) -> None:
    top = _scored("L1", "Acme", 1.0, jurisdiction="US")
    top = replace(top, candidate=replace(top.candidate, **{field: value}))
    assert decide("Acme", "US", [top]).verdict != VERDICT_AUTO


def test_unique_candidate_is_required_even_with_large_gap() -> None:
    candidates = [_scored("L1", "Acme", 1.0, jurisdiction="US"), _scored("L2", "Other", 0.5, jurisdiction="US")]
    result = decide("Acme", "US", candidates)
    assert result.reason_code == reasons.MULTIPLE_CANDIDATES
    assert result.score_gap == 0.5


def test_source_quality_and_identification_gate() -> None:
    candidates = [_scored("L1", "Acme", 1.0, jurisdiction="US")]
    assert decide("Acme", "US", candidates, data_available=False).reason_code == reasons.DATA_SOURCE_UNAVAILABLE
    assert decide("Acme", "US", candidates, data_quality_valid=False).reason_code == reasons.DATA_QUALITY_CONFLICT
    assert decide("Acme", "US", candidates, raw_lei="5493001KJTIIGC8Y1R12").reason_code == reasons.DATA_QUALITY_CONFLICT


@pytest.mark.parametrize("score,expected", [(0.7499, "UNABLE"), (0.75, "MULTI"), (0.9199, "MULTI"), (0.92, "AUTO")])
def test_threshold_boundaries(score, expected) -> None:
    result = decide("Acme", "US", [_scored("L1", "Acme", score, jurisdiction="US")])
    assert result.verdict == expected
    assert result.reason_code in reasons.ALL_REASON_CODES
