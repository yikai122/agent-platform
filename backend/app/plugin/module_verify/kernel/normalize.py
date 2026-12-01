"""公司名称归一化。

目标是把「上海XX有限公司」「SHANGHAI XX CO., LTD.」这类写法收敛到同一形态，
再做相似度比较。所有步骤都是确定性的，可复算。
"""

from __future__ import annotations

import re
import unicodedata

# 中文通用后缀：从长到短匹配，避免「有限公司」被「公司」先截断
_ZH_SUFFIXES = (
    "股份有限公司",
    "有限责任公司",
    "集团有限公司",
    "有限公司",
    "控股集团",
    "集团",
    "控股",
    "公司",
)

# 英文通用后缀（已按长度降序）
_EN_SUFFIXES = (
    "company limited",
    "co., ltd.",
    "co., ltd",
    "co.,ltd.",
    "co.,ltd",
    "co ltd",
    "limited",
    "corporation",
    "holdings",
    "company",
    "group",
    "gmbh",
    "corp.",
    "corp",
    "inc.",
    "inc",
    "llc",
    "ltd.",
    "ltd",
)

_PUNCT_RE = re.compile(r"[\s\-_.,，。、·．·()（）\[\]【】{}<>《》\"'“”‘’/\\|:：;；!！?？&＆@#%+*=]+")


def to_halfwidth(text: str) -> str:
    """全角字符转半角，保留中文。"""
    return unicodedata.normalize("NFKC", text)


def strip_punctuation(text: str) -> str:
    return _PUNCT_RE.sub("", text)


def _strip_suffix(text: str) -> str:
    current = text
    changed = True
    # 可能叠加多层（如「集团有限公司」），循环剥到稳定
    while changed and current:
        changed = False
        for suffix in _ZH_SUFFIXES + _EN_SUFFIXES:
            if current.endswith(suffix) and len(current) > len(suffix):
                current = current[: -len(suffix)]
                changed = True
                break
    return current


def normalize(name: str) -> str:
    """归一化公司名：半角 → 小写 → 去标点 → 去通用后缀。"""
    if not name:
        return ""
    text = to_halfwidth(str(name)).strip().lower()
    text = strip_punctuation(text)
    text = _strip_suffix(text)
    return text.strip()
