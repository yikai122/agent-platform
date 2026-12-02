"""评测报告汇总：指标口径与报告结构（口径见 LLD §14）。

纯函数，不读文件、不写文件；数据加载与落盘由 ``run_eval`` 负责。
"""

from __future__ import annotations

from app.plugin.module_verify.config import RULE_VERSION
from app.plugin.module_verify.kernel.decide import AUTO_MARGIN, AUTO_THRESHOLD, MULTI_THRESHOLD

BAD_CASE_LIMIT = 20


def percentile(values: list[float], ratio: float) -> float:
    """线性取分位值，保留 3 位小数。"""
    if not values:
        return 0.0
    ordered = sorted(values)
    idx = min(len(ordered) - 1, max(0, int(round(ratio * (len(ordered) - 1)))))
    return round(ordered[idx], 3)


def summarize(rows: list[dict]) -> dict:
    """按评测口径汇总一组行结果。"""
    total = len(rows)
    auto = [r for r in rows if r["verdict"] == "AUTO"]
    multi = [r for r in rows if r["verdict"] == "MULTI"]
    unable = [r for r in rows if r["verdict"] == "UNABLE"]
    auto_correct = [r for r in auto if r["lei"] == r["truth_lei"]]
    auto_wrong = [r for r in auto if r["lei"] != r["truth_lei"]]
    multi_correct = [r for r in multi if r["lei"] == r["truth_lei"]]
    latencies = [r["elapsed_ms"] for r in rows]
    scores = [r["score"] for r in rows if r.get("score") is not None]
    return {
        "total": total,
        "auto": len(auto),
        "multi": len(multi),
        "unable": len(unable),
        "auto_correct": len(auto_correct),
        "auto_wrong": len(auto_wrong),
        "accuracy": round(len(auto_correct) / len(auto), 4) if auto else None,
        "recall": round((len(auto_correct) + len(multi_correct)) / total, 4) if total else 0.0,
        "mismatch_rate": round(len(auto_wrong) / total, 4) if total else 0.0,
        "unable_rate": round(len(unable) / total, 4) if total else 0.0,
        "avg_top_score": round(sum(scores) / len(scores), 4) if scores else 0.0,
        "latency_p50_ms": percentile(latencies, 0.50),
        "latency_p95_ms": percentile(latencies, 0.95),
    }


def build_report(rows: list[dict], index_size: int) -> dict:
    """构造可落盘的评测报告；阈值直接取规则内核常量，避免与实现漂移。"""
    by_level: dict[str, dict] = {}
    for level in ("L1", "L2", "L3"):
        subset = [r for r in rows if r["level"] == level]
        if subset:
            by_level[level] = summarize(subset)

    return {
        "rule_version": RULE_VERSION,
        "index_size": index_size,
        "thresholds": {"auto": AUTO_THRESHOLD, "multi": MULTI_THRESHOLD, "auto_margin": AUTO_MARGIN},
        "overall": summarize(rows),
        "by_level": by_level,
        "badcases": [
            {
                "case_id": r["case_id"],
                "level": r["level"],
                "raw_name": r["raw_name"],
                "truth_name": r["truth_name"],
                "verdict": r["verdict"],
                "reason_code": r["reason_code"],
                "top_lei": r["lei"],
                "top_score": r["score"],
            }
            for r in rows
            if r["lei"] != r["truth_lei"]
        ][:BAD_CASE_LIMIT],
    }
