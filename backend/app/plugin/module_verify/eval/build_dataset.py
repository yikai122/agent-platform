"""构造 L1/L2/L3 三档劣化评测集。

L1：原名，验证基础召回与精确判定。
L2：去后缀 + 插空格 + 大小写扰动，模拟录入不规范。
L3：跨语言英文别名 + 词序扰动，模拟最难档（主指标只看 L3）。

真值来自 GLEIF 记录本身；评测集确定性生成，可复现。
用法：python -m app.plugin.module_verify.eval.build_dataset
"""

from __future__ import annotations

import json
import random
from pathlib import Path

DATA_DIR = Path(__file__).parent / "data"
SOURCE_FILE = DATA_DIR / "gleif_cn_1000.json"
OUT_FILE = DATA_DIR / "eval_set.jsonl"

SAMPLE_SIZE = 200
RANDOM_SEED = 20261201

_ZH_SUFFIXES = ("股份有限公司", "有限责任公司", "有限公司", "公司")


def _strip_zh_suffix(name: str) -> str:
    for suffix in _ZH_SUFFIXES:
        if name.endswith(suffix) and len(name) > len(suffix):
            return name[: -len(suffix)]
    return name


def degrade_l2(name: str) -> str:
    """L2：去后缀 + 中文字符间插空格 + 大小写扰动（对英文部分）。"""
    base = _strip_zh_suffix(name)
    spaced = " ".join(ch for ch in base if not ch.isspace())
    return spaced.upper() if any(c.isascii() and c.isalpha() for c in base) else spaced


def _english_alias(record: dict) -> str | None:
    for alias in record.get("other_names", []):
        if any(c.isascii() and c.isalpha() for c in alias):
            return alias
    return None


def degrade_l3(record: dict, rng: random.Random) -> str | None:
    """L3：英文别名去后缀 + 词序扰动；无英文别名则返回 None（不强行造样本）。"""
    alias = _english_alias(record)
    if not alias:
        return None
    words = [w for w in alias.replace(",", " ").replace(".", " ").split() if w]
    lowered = [w.lower() for w in words if w.lower() not in {"co", "ltd", "limited", "inc", "corp", "company", "group"}]
    if len(lowered) < 2:
        return None
    # 确定性扰动：固定种子下打乱词序
    rng.shuffle(lowered)
    return " ".join(lowered)


def build() -> list[dict]:
    records = json.loads(SOURCE_FILE.read_text(encoding="utf-8"))
    rng = random.Random(RANDOM_SEED)
    sample = records[:SAMPLE_SIZE]
    cases: list[dict] = []
    for idx, record in enumerate(sample):
        truth_lei = record["lei"]
        truth_name = record["legal_name"]
        country = record.get("country") or "CN"

        cases.append(
            {
                "case_id": f"{idx}-L1",
                "level": "L1",
                "raw_name": truth_name,
                "raw_country": country,
                "truth_lei": truth_lei,
                "truth_name": truth_name,
            }
        )
        cases.append(
            {
                "case_id": f"{idx}-L2",
                "level": "L2",
                "raw_name": degrade_l2(truth_name),
                "raw_country": country,
                "truth_lei": truth_lei,
                "truth_name": truth_name,
            }
        )
        l3_name = degrade_l3(record, rng)
        if l3_name:
            cases.append(
                {
                    "case_id": f"{idx}-L3",
                    "level": "L3",
                    "raw_name": l3_name,
                    "raw_country": country,
                    "truth_lei": truth_lei,
                    "truth_name": truth_name,
                }
            )
    return cases


if __name__ == "__main__":
    rows = build()
    OUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    with OUT_FILE.open("w", encoding="utf-8") as fh:
        for row in rows:
            fh.write(json.dumps(row, ensure_ascii=False) + "\n")
    counts: dict[str, int] = {}
    for row in rows:
        counts[row["level"]] = counts.get(row["level"], 0) + 1
    print(f"cases={len(rows)} levels={counts} -> {OUT_FILE}")
