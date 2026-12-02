"""三档判定：只由规则产出结论，模型不参与（见 HLD §5.7 分层不变式）。"""

from __future__ import annotations

from dataclasses import dataclass, field

from .match import Candidate
from .reasons import ReasonCode

AUTO_THRESHOLD = 0.92
MULTI_THRESHOLD = 0.75
# 最高分与次高分的最小差距；差距过小视为多候选
AUTO_MARGIN = 0.03
CANDIDATE_LIMIT = 50


@dataclass(frozen=True)
class Decision:
    verdict: str
    reason_code: str | None
    top: Candidate | None
    candidates: list[Candidate] = field(default_factory=list)

    def to_dict(self) -> dict:
        top = self.top
        return {
            "verdict": self.verdict,
            "reason_code": self.reason_code,
            "lei": top.lei if top else None,
            "matched_name": top.matched_name if top else None,
            "matched_jurisdiction": top.country if top else None,
            "score": top.score if top else None,
        }


def decide(raw_name: str, raw_country: str | None, candidates: list[Candidate]) -> Decision:
    """按固定规则给三档结论。

    - 缺名字 → UNABLE / INPUT_NAME_MISSING
    - 无候选 → UNABLE / NO_CANDIDATE
    - 候选超上限 → UNABLE / CANDIDATE_OVERFLOW
    - 最高候选辖区不符 → UNABLE / COUNTRY_MISMATCH
    - 最高分 ≥ AUTO 且与次高差距足够 → AUTO
    - 最高分 ≥ MULTI → MULTI
    - 其余 → UNABLE / LOW_CONFIDENCE
    """
    name = (raw_name or "").strip()
    if not name:
        return Decision("UNABLE", ReasonCode.INPUT_NAME_MISSING, None, [])
    if not candidates:
        return Decision("UNABLE", ReasonCode.NO_CANDIDATE, None, [])
    if len(candidates) > CANDIDATE_LIMIT:
        return Decision("UNABLE", ReasonCode.CANDIDATE_OVERFLOW, None, candidates[:CANDIDATE_LIMIT])

    top = candidates[0]
    if raw_country and top.country and top.country != raw_country and top.score < AUTO_THRESHOLD:
        return Decision("UNABLE", ReasonCode.COUNTRY_MISMATCH, top, candidates)

    second_score = candidates[1].score if len(candidates) > 1 else 0.0
    if top.score >= AUTO_THRESHOLD and (top.score - second_score) >= AUTO_MARGIN:
        return Decision("AUTO", None, top, candidates)
    if top.score >= MULTI_THRESHOLD:
        return Decision("MULTI", None, top, candidates)
    return Decision("UNABLE", ReasonCode.LOW_CONFIDENCE, top, candidates)
