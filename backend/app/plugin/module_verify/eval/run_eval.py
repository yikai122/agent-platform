"""规则基线评测：输出准确率 / 召回率 / 错配率 / 无法判断率 + 延迟。

口径（分母统一为评测集条数）：
- 准确率 = AUTO 且 LEI 正确 / AUTO 总数（AUTO 为 0 时记 N/A）
- 召回率 = (AUTO 正确 + MULTI 最高候选正确) / 总条数
- 错配率 = AUTO 但 LEI 错误 / 总条数（红线指标）
- 无法判断率 = UNABLE / 总条数
延迟为单条「召回 + 判定」耗时，报 P50/P95。

用法：python -m app.plugin.module_verify.eval.run_eval
"""

from __future__ import annotations

import json
import time
from pathlib import Path

from app.plugin.module_verify.kernel import MatchIndex, decide

DATA_DIR = Path(__file__).parent / "data"
SOURCE_FILE = DATA_DIR / "gleif_cn_1000.json"
EVAL_FILE = DATA_DIR / "eval_set.jsonl"
REPORT_FILE = DATA_DIR / "eval_report.json"


def _percentile(values: list[float], ratio: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    idx = min(len(ordered) - 1, max(0, int(round(ratio * (len(ordered) - 1)))))
    return round(ordered[idx], 3)


def _summarize(rows: list[dict]) -> dict:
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
        "latency_p50_ms": _percentile(latencies, 0.50),
        "latency_p95_ms": _percentile(latencies, 0.95),
    }


def run() -> dict:
    records = json.loads(SOURCE_FILE.read_text(encoding="utf-8"))
    index = MatchIndex(records)
    cases = [json.loads(line) for line in EVAL_FILE.read_text(encoding="utf-8").splitlines() if line.strip()]

    rows: list[dict] = []
    for case in cases:
        started = time.perf_counter()
        candidates = index.search(case["raw_name"], case.get("raw_country"), top_k=5)
        decision = decide(case["raw_name"], case.get("raw_country"), candidates)
        elapsed_ms = round((time.perf_counter() - started) * 1000, 3)
        rows.append(
            {
                "case_id": case["case_id"],
                "level": case["level"],
                "raw_name": case["raw_name"],
                "truth_lei": case["truth_lei"],
                "truth_name": case["truth_name"],
                **decision.to_dict(),
                "elapsed_ms": elapsed_ms,
            }
        )

    by_level: dict[str, dict] = {}
    for level in ("L1", "L2", "L3"):
        subset = [r for r in rows if r["level"] == level]
        if subset:
            by_level[level] = _summarize(subset)

    report = {
        "rule_version": "r1",
        "index_size": len(index),
        "thresholds": {"auto": 0.92, "multi": 0.75, "auto_margin": 0.03},
        "overall": _summarize(rows),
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
        ][:20],
    }
    REPORT_FILE.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    return report


if __name__ == "__main__":
    result = run()
    print(json.dumps(result, ensure_ascii=False, indent=2))
