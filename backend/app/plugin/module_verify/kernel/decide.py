"""三档判定（requirements §4.0.1、§4.0.5）。

硬规则：最高候选来源不是 ``lexical`` 时，结论最高只能到 ``MULTI``；
判定只在这里产出，服务层与 Agent 层不得给出 verdict。
"""

from __future__ import annotations

from dataclasses import dataclass

from . import reasons
from .match import ScoredCandidate
from .normalize import normalize_country, normalize_name, valid_lei

VERDICT_AUTO = "AUTO"
VERDICT_MULTI = "MULTI"
VERDICT_UNABLE = "UNABLE"

LEXICAL_SOURCE = "lexical"


@dataclass(frozen=True, slots=True)
class Thresholds:
    """判定阈值；作业启动时快照，单作业内不变。"""

    auto: float = 0.92
    multi: float = 0.75
    gap: float = 0.03
    max_candidates: int = 50


@dataclass(frozen=True, slots=True)
class Decision:
    """判定结果，字段与 ``verify_row`` 依据字段一一对应。"""

    verdict: str
    reason_code: str | None = None
    matched_name: str | None = None
    lei: str | None = None
    matched_jurisdiction: str | None = None
    score: float | None = None
    candidate_source: str | None = None
    score_gap: float | None = None


def _unable(code: str) -> Decision:
    return Decision(verdict=VERDICT_UNABLE, reason_code=code)


def _describe(top: ScoredCandidate, verdict: str, reason_code: str | None) -> Decision:
    return Decision(
        verdict=verdict,
        reason_code=reason_code,
        matched_name=top.candidate.name,
        lei=top.candidate.lei,
        matched_jurisdiction=top.candidate.jurisdiction,
        score=top.score,
        candidate_source=top.candidate.source,
    )


def decide(
    raw_name: str | None,
    raw_country: str | None,
    scored: list[ScoredCandidate],
    thresholds: Thresholds | None = None,
    *,
    data_available: bool = True,
    data_quality_valid: bool = True,
    raw_lei: str | None = None,
) -> Decision:
    """按固定顺序判定：输入 → 候选规模 → 召回 → 分数 → 辖区 → 来源 → AUTO 资格。"""
    limits = thresholds or Thresholds()

    if not normalize_name(raw_name):
        return _unable(reasons.INPUT_NAME_MISSING)
    if not data_available:
        return _unable(reasons.DATA_SOURCE_UNAVAILABLE)
    if not data_quality_valid:
        return _unable(reasons.DATA_QUALITY_CONFLICT)
    if len(scored) > limits.max_candidates:
        return _unable(reasons.CANDIDATE_OVERFLOW)
    if not scored:
        return _unable(reasons.NO_CANDIDATE)

    top = scored[0]
    if top.score < limits.multi:
        return _unable(reasons.LOW_CONFIDENCE)

    country = normalize_country(raw_country)
    top_country = normalize_country(top.candidate.jurisdiction)
    runner_up = scored[1].score if len(scored) > 1 else 0.0
    gap = round(top.score - runner_up, 4)
    if country and top_country and country != top_country:
        result = _describe(top, VERDICT_MULTI, reasons.COUNTRY_MISMATCH)
    elif not country or not top_country or not valid_lei(top.candidate.lei) or not top.candidate.name:
        result = _describe(top, VERDICT_MULTI, reasons.EVIDENCE_INCOMPLETE)
    elif raw_lei and raw_lei != top.candidate.lei:
        result = _describe(top, VERDICT_MULTI, reasons.DATA_QUALITY_CONFLICT)
    elif not top.candidate.verified or top.candidate.status != "ACTIVE":
        result = _describe(top, VERDICT_MULTI, reasons.DATA_QUALITY_CONFLICT)
    elif len(scored) != 1:
        result = _describe(top, VERDICT_MULTI, reasons.MULTIPLE_CANDIDATES)
    elif top.candidate.source != LEXICAL_SOURCE:
        result = _describe(top, VERDICT_MULTI, reasons.EVIDENCE_INCOMPLETE)
    elif top.score < limits.auto or gap < limits.gap:
        result = _describe(top, VERDICT_MULTI, reasons.LOW_CONFIDENCE)
    else:
        result = _describe(top, VERDICT_AUTO, reasons.AUTO_EVIDENCE_SATISFIED)
    return Decision(
        verdict=result.verdict, reason_code=result.reason_code, matched_name=result.matched_name,
        lei=result.lei, matched_jurisdiction=result.matched_jurisdiction, score=result.score,
        candidate_source=result.candidate_source, score_gap=gap,
    )
