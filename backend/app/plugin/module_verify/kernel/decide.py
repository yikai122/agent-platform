"""三档判定（requirements §4.0.1、§4.0.5）。

硬规则：最高候选来源不是 ``lexical`` 时，结论最高只能到 ``MULTI``；
判定只在这里产出，服务层与 Agent 层不得给出 verdict。
"""

from __future__ import annotations

from dataclasses import dataclass

from . import reasons
from .match import ScoredCandidate
from .normalize import normalize_country, normalize_name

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
) -> Decision:
    """按固定顺序判定：输入 → 候选规模 → 召回 → 分数 → 辖区 → 来源 → AUTO 资格。"""
    limits = thresholds or Thresholds()

    if not normalize_name(raw_name):
        return _unable(reasons.INPUT_NAME_MISSING)
    if len(scored) > limits.max_candidates:
        return _unable(reasons.CANDIDATE_OVERFLOW)
    if not scored:
        return _unable(reasons.NO_CANDIDATE)

    top = scored[0]
    if top.score < limits.multi:
        return _unable(reasons.LOW_CONFIDENCE)

    country = normalize_country(raw_country)
    top_country = top.candidate.jurisdiction
    country_mismatch = bool(country and top_country and country != top_country)
    if country_mismatch:
        return _describe(top, VERDICT_MULTI, reasons.COUNTRY_MISMATCH)

    # 非词法候选不得 AUTO
    if top.candidate.source != LEXICAL_SOURCE:
        return _describe(top, VERDICT_MULTI, None)

    if top.score < limits.auto:
        return _describe(top, VERDICT_MULTI, None)

    runner_up = scored[1].score if len(scored) > 1 else 0.0
    if len(scored) > 1 and top.score - runner_up < limits.gap:
        return _describe(top, VERDICT_MULTI, None)

    return _describe(top, VERDICT_AUTO, None)
