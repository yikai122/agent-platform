"""规则内核：名称归一、候选召回与三档判定。

纯确定性代码，不调用模型；同一输入 + 同一规则版本必得同一结果（可复算）。
"""

from .decide import (
    AUTO_THRESHOLD,
    MULTI_THRESHOLD,
    Decision,
    decide,
)
from .match import Candidate, MatchIndex, similarity
from .normalize import normalize
from .reasons import ReasonCode

__all__ = [
    "AUTO_THRESHOLD",
    "MULTI_THRESHOLD",
    "Candidate",
    "Decision",
    "MatchIndex",
    "ReasonCode",
    "decide",
    "normalize",
    "similarity",
]
