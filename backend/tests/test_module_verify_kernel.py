"""名单核验规则内核单元测试。

覆盖 SKILL.md §11.1 要求的等价类、边界值与输入域：
- 名称归一化：空值、全角、标点、中英文后缀、多层后缀；
- 候选召回：空查询、跳过空名称、Top-K、同分排序、辖区降权；
- 三档判定：输入缺失、无候选、候选溢出、辖区不符、AUTO/MULTI/UNABLE 阈值与 margin。

内核是纯确定性代码，测试不依赖数据库、Redis 或模型。
"""

from __future__ import annotations

import pytest

from app.plugin.module_verify.kernel import (
    AUTO_THRESHOLD,
    MULTI_THRESHOLD,
    Candidate,
    Decision,
    MatchIndex,
    decide,
    normalize,
    similarity,
)
from app.plugin.module_verify.kernel.decide import AUTO_MARGIN, CANDIDATE_LIMIT
from app.plugin.module_verify.kernel.normalize import strip_punctuation, to_halfwidth


def _candidate(
    *,
    lei: str = "L1",
    score: float = 1.0,
    country: str = "CN",
    name: str = "Acme",
) -> Candidate:
    """构造候选，减少判定用例的样板代码。"""
    return Candidate(lei=lei, matched_name=name, country=country, score=score)


# ---------------------------------------------------------------------------
# normalize：空值、全角、标点、中英文后缀
# ---------------------------------------------------------------------------


def test_normalize_empty_inputs() -> None:
    """空串、空白、纯标点与 None 都归一化为空串。"""
    assert normalize("") == ""
    assert normalize("   ") == ""
    assert normalize("---***") == ""
    assert normalize(None) == ""  # type: ignore[arg-type]


def test_normalize_halfwidth_and_punctuation() -> None:
    """全角转半角、去标点后再做空格收敛。"""
    assert to_halfwidth("ＡＢＣ１２３") == "ABC123"
    assert to_halfwidth("ＡＢＣ１２３，中国") == "ABC123,中国"
    assert strip_punctuation("A-B_C, D.") == "ABCD"
    assert strip_punctuation("A-B_C, D.，中国") == "ABCD中国"


def test_normalize_chinese_suffixes() -> None:
    """中文通用后缀按长度从长到短剥离。"""
    assert normalize("上海XX有限公司") == "上海xx"
    assert normalize("上海XX股份有限公司") == "上海xx"
    assert normalize("上海XX有限责任公司") == "上海xx"
    assert normalize("某某集团有限公司") == "某某"
    # 整串就是后缀时不剥离，避免归一化为空串
    assert normalize("公司") == "公司"


def test_normalize_english_suffixes() -> None:
    """英文后缀大小写不敏感，且支持多层后缀循环剥离。"""
    assert normalize("ACME LIMITED") == "acme"
    assert normalize("Acme Holdings Group") == "acme"
    assert normalize("Acme Co., Ltd.") == "acmeco"
    assert normalize("ltd") == "ltd"


def test_normalize_multi_layer_english_suffixes() -> None:
    """英文多层后缀按循环逐层剥离，直到稳定。"""
    assert normalize("Acme Company Limited") == "acme"
    assert normalize("Acme Group Holdings Limited") == "acme"


def test_normalize_fullwidth_mixed_name() -> None:
    """全角空格 + 中文后缀 + 大小写混合。"""
    assert normalize("　ＡＣＭＥ　有限公司") == "acme"
    assert normalize("  ACME  ") == "acme"


# ---------------------------------------------------------------------------
# similarity / MatchIndex：召回与排序
# ---------------------------------------------------------------------------


def test_similarity() -> None:
    """相似度边界：空串、完全相同、部分相似。"""
    assert similarity("", "abc") == 0.0
    assert similarity("abc", "") == 0.0
    assert similarity("", "") == 0.0
    assert similarity("abc", "abc") == 1.0
    assert similarity("abc", "abd") == pytest.approx(2 / 3, abs=1e-9)


def test_match_index_skips_blank_names_and_counts() -> None:
    """空名称不进入索引，__len__ 返回有效条目数。"""
    index = MatchIndex(
        [
            {"lei": "L1", "legal_name": "Acme Limited", "country": "CN"},
            {"lei": "L2", "legal_name": "", "country": "CN"},
            {"lei": "L3", "legal_name": "   ", "country": "CN"},
            {"lei": "L4", "legal_name": "Beta Corp", "country": "CN"},
        ]
    )
    assert len(index) == 2


def test_match_index_all_blank_names() -> None:
    """全部名称为空时索引为空，查询不抛异常。"""
    index = MatchIndex(
        [
            {"lei": "L1", "legal_name": "", "country": "CN"},
            {"lei": "L2", "legal_name": "   ", "country": "CN"},
        ]
    )
    assert len(index) == 0
    assert index.search("Acme") == []


def test_match_index_search_empty_query() -> None:
    """空查询或纯标点查询直接返回空列表。"""
    index = MatchIndex([{"lei": "L1", "legal_name": "Acme", "country": "CN"}])
    assert index.search("") == []
    assert index.search("   ") == []
    assert index.search("---") == []


def test_match_index_exact_match_and_top_k() -> None:
    """精确匹配返回满分，Top-K 截断生效。"""
    index = MatchIndex(
        [
            {"lei": "L2", "legal_name": "Acme Limited", "country": "US"},
            {"lei": "L1", "legal_name": "Acme Limited", "country": "CN"},
            {"lei": "L3", "legal_name": "Beta Corp", "country": "CN"},
        ]
    )

    results = index.search("Acme Limited")
    assert len(results) == 3
    assert results[0].lei == "L1"
    assert results[1].lei == "L2"
    assert results[0].score == 1.0
    assert len(index.search("Acme Limited", top_k=1)) == 1
    assert index.search("Acme Limited", top_k=0) == []
    assert len(index.search("Acme Limited", top_k=100)) == 3


def test_match_index_normalizes_query_and_candidates() -> None:
    """查询和索引名称走同一套归一化，后缀/全角差异不影响匹配。"""
    index = MatchIndex([{"lei": "L1", "legal_name": "Acme Limited", "country": "CN"}])
    results = index.search("ＡＣＭＥ　有限公司")
    assert len(results) == 1
    assert results[0].lei == "L1"
    assert results[0].score == 1.0


def test_match_index_country_penalty() -> None:
    """辖区不符的候选分数减半，但不直接丢弃。"""
    index = MatchIndex(
        [
            {"lei": "L1", "legal_name": "Acme Limited", "country": "CN"},
            {"lei": "L2", "legal_name": "Acme Limited", "country": "US"},
            {"lei": "L3", "legal_name": "Beta Corp", "country": "CN"},
        ]
    )

    results = index.search("Acme Limited", raw_country="US")
    assert [item.lei for item in results[:2]] == ["L2", "L1"]
    assert results[0].score == 1.0
    assert results[1].score == 0.5


def test_match_index_missing_country_not_penalized() -> None:
    """候选辖区为空时不做降权，避免把未知辖区误判成不符。"""
    index = MatchIndex([{"lei": "L1", "legal_name": "Gamma"}])
    results = index.search("Gamma", raw_country="US")
    assert len(results) == 1
    assert results[0].country == ""
    assert results[0].score == 1.0


def test_match_index_tie_break_by_lei_and_rounding() -> None:
    """同分按 LEI 升序，分数保留 4 位小数。"""
    index = MatchIndex(
        [
            {"lei": "B", "legal_name": "Same Name", "country": "CN"},
            {"lei": "A", "legal_name": "Same Name", "country": "CN"},
            {"lei": "C", "legal_name": "abc", "country": "CN"},
        ]
    )

    assert [item.lei for item in index.search("Same Name")][:2] == ["A", "B"]
    partial = index.search("abd")
    assert partial[0].lei == "C"
    assert partial[0].score == 0.6667


# ---------------------------------------------------------------------------
# decide：三档判定与边界
# ---------------------------------------------------------------------------


def test_decide_missing_name() -> None:
    """缺失/空白名称直接 UNABLE，且不保留候选。"""
    candidate = _candidate()
    for raw_name in ("", "   ", None):
        decision = decide(raw_name, None, [candidate])  # type: ignore[arg-type]
        assert decision.verdict == "UNABLE"
        assert decision.reason_code == "INPUT_NAME_MISSING"
        assert decision.top is None
        assert decision.candidates == []


def test_decide_no_candidates() -> None:
    """无候选返回 UNABLE / NO_CANDIDATE。"""
    decision = decide("Acme", None, [])
    assert decision.verdict == "UNABLE"
    assert decision.reason_code == "NO_CANDIDATE"
    assert decision.top is None
    assert decision.candidates == []


def test_decide_candidate_overflow_boundary() -> None:
    """候选数 > 上限时降级；恰好等于上限时仍参与判定。"""
    over = [_candidate(lei=f"L{i}", score=1.0 if i == 0 else 0.1) for i in range(CANDIDATE_LIMIT + 1)]
    overflow = decide("Acme", None, over)
    assert overflow.verdict == "UNABLE"
    assert overflow.reason_code == "CANDIDATE_OVERFLOW"
    assert overflow.top is None
    assert len(overflow.candidates) == CANDIDATE_LIMIT

    at_limit = [_candidate(lei=f"L{i}", score=1.0 if i == 0 else 0.1) for i in range(CANDIDATE_LIMIT)]
    decision = decide("Acme", None, at_limit)
    assert decision.verdict == "AUTO"


def test_decide_precedence_missing_name_before_overflow() -> None:
    """输入缺失优先于候选溢出，避免把脏输入误报为候选问题。"""
    candidates = [_candidate(lei=f"L{i}", score=0.1) for i in range(CANDIDATE_LIMIT + 1)]
    decision = decide("   ", None, candidates)
    assert decision.verdict == "UNABLE"
    assert decision.reason_code == "INPUT_NAME_MISSING"
    assert decision.top is None
    assert decision.candidates == []


def test_decide_precedence_overflow_before_country_mismatch() -> None:
    """候选溢出优先于辖区不符，保证降级原因稳定。"""
    candidates = [_candidate(lei=f"L{i}", score=0.1, country="US") for i in range(CANDIDATE_LIMIT + 1)]
    decision = decide("Acme", "CN", candidates)
    assert decision.verdict == "UNABLE"
    assert decision.reason_code == "CANDIDATE_OVERFLOW"
    assert decision.top is None


def test_decide_country_mismatch() -> None:
    """最高分候选辖区不符且分数未达 AUTO 阈值时，降级为 UNABLE。"""
    top = _candidate(score=0.90, country="US")
    second = _candidate(lei="L2", score=0.80, country="CN")
    decision = decide("Acme", "CN", [top, second])
    assert decision.verdict == "UNABLE"
    assert decision.reason_code == "COUNTRY_MISMATCH"
    assert decision.top is top
    assert decision.candidates == [top, second]


def test_decide_country_mismatch_skipped_for_high_score_or_unknown_country() -> None:
    """高分候选或候选辖区未知时不做辖区降级。"""
    high_score = _candidate(score=AUTO_THRESHOLD, country="US")
    assert decide("Acme", "CN", [high_score]).verdict == "AUTO"

    unknown_country = _candidate(score=0.80, country="")
    assert decide("Acme", "CN", [unknown_country]).verdict == "MULTI"

    no_raw_country = _candidate(score=0.80, country="US")
    assert decide("Acme", None, [no_raw_country]).verdict == "MULTI"


def test_decide_auto_threshold_and_margin() -> None:
    """AUTO 需同时满足分数阈值和与次高分的 margin。"""
    assert decide("Acme", None, [_candidate(score=1.0, lei="L1"), _candidate(score=0.96, lei="L2")]).verdict == "AUTO"
    assert decide("Acme", None, [_candidate(score=0.92, lei="L1"), _candidate(score=0.889, lei="L2")]).verdict == "AUTO"
    # 分数达标但差距不足 → MULTI
    assert decide("Acme", None, [_candidate(score=0.92, lei="L1"), _candidate(score=0.90, lei="L2")]).verdict == "MULTI"
    # 无次高分时按 0 计算
    assert decide("Acme", None, [_candidate(score=0.92)]).verdict == "AUTO"


def test_decide_multi_threshold() -> None:
    """达到 MULTI 阈值但不够 AUTO 时返回 MULTI。"""
    assert decide("Acme", None, [_candidate(score=MULTI_THRESHOLD)]).verdict == "MULTI"
    assert decide("Acme", None, [_candidate(score=0.90, lei="L1"), _candidate(score=0.89, lei="L2")]).verdict == "MULTI"


def test_decide_unable_low_confidence() -> None:
    """低于 MULTI 阈值返回 UNABLE / LOW_CONFIDENCE，并保留最高候选。"""
    top = _candidate(score=MULTI_THRESHOLD - 0.0001)
    decision = decide("Acme", None, [top])
    assert decision.verdict == "UNABLE"
    assert decision.reason_code == "LOW_CONFIDENCE"
    assert decision.top is top
    assert decision.candidates == [top]


def test_decide_uses_first_candidate_as_top() -> None:
    """判定层信任调用方按分数排好序，第一条即最高候选。"""
    first = _candidate(lei="L1", score=0.50)
    second = _candidate(lei="L2", score=0.99)
    decision = decide("Acme", None, [first, second])
    assert decision.top is first
    assert decision.verdict == "UNABLE"
    assert decision.reason_code == "LOW_CONFIDENCE"


def test_decision_to_dict() -> None:
    """Decision.to_dict 输出契约字段；无最高候选时全部为 None。"""
    top = _candidate(lei="L1", score=1.0, country="CN", name="Acme Limited")
    assert Decision("AUTO", None, top).to_dict() == {
        "verdict": "AUTO",
        "reason_code": None,
        "lei": "L1",
        "matched_name": "Acme Limited",
        "matched_jurisdiction": "CN",
        "score": 1.0,
    }

    assert Decision("UNABLE", "NO_CANDIDATE", None).to_dict() == {
        "verdict": "UNABLE",
        "reason_code": "NO_CANDIDATE",
        "lei": None,
        "matched_name": None,
        "matched_jurisdiction": None,
        "score": None,
    }


def test_decision_default_candidates_not_shared() -> None:
    """candidates 使用 default_factory，不同 Decision 实例之间不共享列表。"""
    first = Decision("UNABLE", "NO_CANDIDATE", None)
    second = Decision("UNABLE", "NO_CANDIDATE", None)
    assert first.candidates is not second.candidates

    first.candidates.append(_candidate())
    assert second.candidates == []


def test_threshold_constants() -> None:
    """阈值是规则基线的一部分，变更需同步评测与文档。"""
    assert AUTO_THRESHOLD == 0.92
    assert MULTI_THRESHOLD == 0.75
    assert AUTO_MARGIN == 0.03
    assert CANDIDATE_LIMIT == 50
