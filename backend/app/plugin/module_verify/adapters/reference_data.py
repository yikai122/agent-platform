"""参考数据适配器：主链路不依赖具体数据来源（HLD §1.4 / ADR-11）。

``ReferenceDataAdapter`` 是换源契约；当前只有 GLEIF 公开快照一个实现。
新增 CSV / 别名来源时实现同一协议并替换模块级 ``_adapter``，判定逻辑不变。
"""

from __future__ import annotations

import asyncio
import json
from pathlib import Path
from typing import Protocol

from app.core.logger import logger
from app.plugin.module_verify.kernel import MatchIndex

DEFAULT_INDEX_FILE = Path(__file__).resolve().parents[1] / "eval" / "data" / "gleif_cn_1000.json"


class ReferenceDataAdapter(Protocol):
    """参考数据来源契约：只需提供可查询的名称索引。"""

    async def get_index(self) -> MatchIndex:
        """返回名称索引；实现负责缓存与加载策略。"""
        ...


class GleifSnapshotAdapter:
    """默认实现：GLEIF 公开快照，进程内只加载一次。"""

    def __init__(self, index_file: Path = DEFAULT_INDEX_FILE) -> None:
        self._index_file = index_file
        self._index: MatchIndex | None = None
        self._lock = asyncio.Lock()

    async def get_index(self) -> MatchIndex:
        if self._index is None:
            async with self._lock:
                if self._index is None:
                    records = json.loads(self._index_file.read_text(encoding="utf-8"))
                    self._index = MatchIndex(records)
                    logger.info("✅ 名单核验参考索引加载完成: {} 条", len(self._index))
        return self._index


_adapter: ReferenceDataAdapter = GleifSnapshotAdapter()


async def get_reference_index() -> MatchIndex:
    """主链路唯一入口：当前默认适配器的索引。"""
    return await _adapter.get_index()
