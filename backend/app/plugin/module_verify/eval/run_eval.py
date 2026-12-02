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

from app.plugin.module_verify.eval.report import build_report
from app.plugin.module_verify.kernel import MatchIndex, decide

DATA_DIR = Path(__file__).parent / "data"
SOURCE_FILE = DATA_DIR / "gleif_cn_1000.json"
EVAL_FILE = DATA_DIR / "eval_set.jsonl"
REPORT_FILE = DATA_DIR / "eval_report.json"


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

    report = build_report(rows, len(index))
    REPORT_FILE.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    return report


if __name__ == "__main__":
    result = run()
    print(json.dumps(result, ensure_ascii=False, indent=2))
