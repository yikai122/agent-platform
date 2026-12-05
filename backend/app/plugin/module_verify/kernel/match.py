"""词法匹配与打分（纯函数，标准库 difflib 实现）。"""

from __future__ import annotations

from dataclasses import dataclass
from difflib import SequenceMatcher

from .normalize import normalize_name


@dataclass(frozen=True, slots=True)
class Candidate:
    """进入打分阶段的候选，来源由适配器标注。"""

    lei: str
    name: str
    jurisdiction: str | None = None
    source: str = "lexical"
    status: str = "ACTIVE"
    verified: bool = True


@dataclass(frozen=True, slots=True)
class ScoredCandidate:
    """候选 + 相似度分数。"""

    candidate: Candidate
    score: float


_CONTAINMENT_SCORE = 0.95
_TOKEN_WEIGHT = 0.85


def score_names(left: str, right: str) -> float:
    """已归一化名称的相似度，范围 0~1。

    规则（可解释、确定性）：
    1. 完全相同 → 1.0；
    2. 一方完整包含另一方（且较短串 ≥4 字符）→ 0.95；
    3. 否则取字符序列比与词集合 Jaccard 加权后的较大值。
    """
    if not left or not right:
        return 0.0
    if left == right:
        return 1.0

    shorter, longer = (left, right) if len(left) <= len(right) else (right, left)
    if len(shorter) >= 4 and shorter in longer:
        return _CONTAINMENT_SCORE

    sequence_score = SequenceMatcher(None, left, right).ratio()
    left_tokens = set(left.split(" "))
    right_tokens = set(right.split(" "))
    if left_tokens and right_tokens:
        union = left_tokens | right_tokens
        jaccard = len(left_tokens & right_tokens) / len(union)
        sequence_score = max(sequence_score, _TOKEN_WEIGHT * jaccard)
    return round(sequence_score, 4)


def rank_candidates(raw_name: str, candidates: list[Candidate], limit: int | None = None) -> list[ScoredCandidate]:
    """按分数降序排序；同 LEI 只保留最高分，分数相同按 LEI 稳定排序。"""
    query = normalize_name(raw_name)
    if not query or not candidates:
        return []

    best_by_lei: dict[str, ScoredCandidate] = {}
    for candidate in candidates:
        score = score_names(query, normalize_name(candidate.name))
        current = best_by_lei.get(candidate.lei)
        if current is None or score > current.score:
            best_by_lei[candidate.lei] = ScoredCandidate(candidate=candidate, score=score)

    ranked = sorted(best_by_lei.values(), key=lambda item: (-item.score, item.candidate.lei))
    return ranked[:limit] if limit is not None else ranked
