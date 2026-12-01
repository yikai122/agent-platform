"""候选召回与相似度打分。

首期用确定性字符相似度（difflib）对全量索引打分，按分数取 Top-K。
1000 条索引规模下足够快；上量后可换 trigram / 倒排索引，接口不变。
"""

from __future__ import annotations

from dataclasses import dataclass
from difflib import SequenceMatcher

from .normalize import normalize


@dataclass(frozen=True)
class Candidate:
    lei: str
    matched_name: str
    country: str
    score: float


class MatchIndex:
    """名称索引：构建一次，重复查询。"""

    def __init__(self, records: list[dict]) -> None:
        self._items: list[tuple[str, str, str, str]] = []
        for item in records:
            norm = normalize(item["legal_name"])
            if not norm:
                continue
            self._items.append((item["lei"], item["legal_name"], item.get("country", ""), norm))

    def __len__(self) -> int:
        return len(self._items)

    def search(self, raw_name: str, raw_country: str | None = None, top_k: int = 5) -> list[Candidate]:
        norm = normalize(raw_name)
        if not norm:
            return []
        scored: list[Candidate] = []
        for lei, legal_name, country, candidate_norm in self._items:
            score = similarity(norm, candidate_norm)
            if raw_country and country and country != raw_country:
                # 辖区不符的候选降权，但不直接丢弃（留给判定层出 COUNTRY_MISMATCH）
                score *= 0.5
            scored.append(Candidate(lei=lei, matched_name=legal_name, country=country, score=round(score, 4)))
        scored.sort(key=lambda c: (-c.score, c.lei))
        return scored[:top_k]


def similarity(left: str, right: str) -> float:
    """归一化后的字符相似度，0–1。空串返回 0。"""
    if not left or not right:
        return 0.0
    if left == right:
        return 1.0
    return SequenceMatcher(None, left, right).ratio()
