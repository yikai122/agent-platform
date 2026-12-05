"""参考数据适配器（M3 词法基线）。

主链路只依赖 ``ReferenceDataAdapter``：读取本地快照索引返回候选，零网络调用。
快照由 ``gleif_ingest`` 按低频策略从 GLEIF 官方黄金副本生成；换源时替换适配器实现即可。
"""

from __future__ import annotations

import hashlib
import json
import sqlite3
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Protocol, runtime_checkable

from app.plugin.module_verify.config import get_verify_settings
from app.plugin.module_verify.kernel.normalize import blocking_keys, normalize_name

MANIFEST_FILE = "manifest.json"
INDEX_FILE = "index.sqlite"


class SnapshotMissingError(RuntimeError):
    """本地快照缺失：主链路应降级为 DATA_SOURCE_UNAVAILABLE。"""


class SnapshotQualityError(RuntimeError):
    """快照未通过质量验收或校验和发生变化，禁止参与判定。"""


@dataclass(frozen=True, slots=True)
class ReferenceEntity:
    """参考实体（判定候选）。"""

    lei: str
    name: str
    jurisdiction: str | None = None
    status: str = "ACTIVE"


@dataclass(frozen=True, slots=True)
class DatasetMeta:
    """数据清单快照，字段与 ``verify_dataset`` 对齐。"""

    dataset_id: str
    name: str
    source: str
    version: str
    checksum: str | None
    record_count: int
    indexed_count: int
    license: str
    jurisdictions: tuple[str, ...]
    truth_source: str
    cdf_version: str | None
    built_at: str
    source_url: str | None = None
    index_checksum: str | None = None
    quality_valid: bool = False


@runtime_checkable
class ReferenceDataAdapter(Protocol):
    """参考数据统一接口：换源只换实现。"""

    def meta(self) -> DatasetMeta: ...

    def search(self, name: str | None, country: str | None = None, limit: int = 200) -> list[ReferenceEntity]: ...

    def get_entity(self, lei: str) -> ReferenceEntity | None: ...


def load_manifest(data_dir: Path | str) -> dict[str, Any]:
    """读取 manifest；缺失时抛 ``SnapshotMissingError``（不静默返回空数据）。"""
    path = Path(data_dir) / MANIFEST_FILE
    if not path.is_file():
        raise SnapshotMissingError(f"参考数据快照缺失: {path}")
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise SnapshotMissingError(f"参考数据 manifest 解析失败: {path}") from exc


def _escape_like(value: str) -> str:
    return value.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


class SqliteReferenceDataAdapter:
    """只读 SQLite 快照索引：归一化名称精确命中优先；精确无命中时按阻塞键前缀补齐。

    精确命中直接返回，不再合并前缀候选：同一个归一化名称的命中已经可判定，
    再叠加泛化前缀（如以数字/常见词开头）只会把候选撞到 CANDIDATE_OVERFLOW。
    """

    def __init__(self, data_dir: Path | str, manifest_snapshot: dict[str, Any] | None = None) -> None:
        self.data_dir = Path(data_dir)
        manifest = dict(manifest_snapshot) if manifest_snapshot is not None else load_manifest(self.data_dir)
        if not {"dataset_id", "version", "index_checksum"} <= manifest.keys():
            raise SnapshotQualityError("参考清单缺少版本或校验字段")
        self.manifest = dict(manifest)
        index_file = str(manifest.get("index_file", INDEX_FILE))
        self.index_path = (self.data_dir / index_file).resolve()
        if self.index_path.parent != self.data_dir.resolve():
            raise SnapshotQualityError("参考索引路径不属于快照目录")
        if not self.index_path.is_file():
            raise SnapshotMissingError("参考数据索引缺失")
        if manifest.get("quality_status") != "passed" or manifest.get("complete") is not True:
            raise SnapshotQualityError("参考快照缺少完整质量验收，请重新校验构建")
        with self.index_path.open("rb") as handle:
            digest = "sha256:" + hashlib.file_digest(handle, "sha256").hexdigest()
        if digest != manifest.get("index_checksum"):
            raise SnapshotQualityError("参考索引校验和不匹配")
        self._meta = DatasetMeta(
            dataset_id=str(manifest["dataset_id"]),
            name=str(manifest.get("name", "GLEIF LEI Level 1 Golden Copy")),
            source=str(manifest.get("source", "GLEIF")),
            version=str(manifest["version"]),
            checksum=manifest.get("zip_checksum"),
            record_count=int(manifest.get("record_count", 0)),
            indexed_count=int(manifest.get("indexed_count", 0)),
            license=str(manifest.get("license", "CC0-1.0")),
            jurisdictions=tuple(manifest.get("jurisdictions") or ()),
            truth_source=str(manifest.get("truth_source", "GLEIF published LEI records (CDF)")),
            cdf_version=manifest.get("cdf_version"),
            built_at=str(manifest.get("built_at", "")),
            source_url=manifest.get("source_url"),
            index_checksum=digest,
            quality_valid=True,
        )
        self._conn: sqlite3.Connection | None = None

    def meta(self) -> DatasetMeta:
        return self._meta

    def _connection(self) -> sqlite3.Connection:
        if self._conn is None:
            uri = f"file:{self.index_path.as_posix()}?mode=ro"
            self._conn = sqlite3.connect(uri, uri=True, check_same_thread=False)
            self._conn.row_factory = sqlite3.Row
        return self._conn

    def search(self, name: str | None, country: str | None = None, limit: int = 200) -> list[ReferenceEntity]:
        """按名称检索候选。

        ``country`` 不作为硬过滤：COUNTRY_MISMATCH 需要看到跨辖区同名候选，
        辖区比对统一交给 ``kernel.decide``；参数保留给可按辖区预过滤的适配器实现。
        """
        normalized = normalize_name(name)
        if not normalized:
            return []

        where = "status = 'ACTIVE'"
        rows: dict[str, sqlite3.Row] = {}
        exact_sql = f"SELECT lei, name, jurisdiction, status FROM entities WHERE {where} AND norm_name = ? ORDER BY lei LIMIT ?"
        for row in self._connection().execute(exact_sql, [normalized, limit]):
            rows[row["lei"]] = row
        if rows:
            return [
                ReferenceEntity(
                    lei=row["lei"],
                    name=row["name"],
                    jurisdiction=row["jurisdiction"],
                    status=row["status"],
                )
                for row in list(rows.values())[:limit]
            ]

        keys = blocking_keys(normalized)
        if keys:
            clauses = " OR ".join(["norm_name LIKE ? ESCAPE '\\'"] * len(keys))
            prefix_sql = f"SELECT lei, name, jurisdiction, status FROM entities WHERE {where} AND ({clauses}) ORDER BY lei LIMIT ?"
            prefix_params: list[Any] = [*(f"{_escape_like(key)}%" for key in keys), limit]
            for row in self._connection().execute(prefix_sql, prefix_params):
                rows.setdefault(row["lei"], row)

        return [
            ReferenceEntity(
                lei=row["lei"],
                name=row["name"],
                jurisdiction=row["jurisdiction"],
                status=row["status"],
            )
            for row in list(rows.values())[:limit]
        ]

    def get_entity(self, lei: str) -> ReferenceEntity | None:
        """参数绑定查证LEI，不接受模型提供SQL或文件路径。"""
        row = self._connection().execute("SELECT lei, name, jurisdiction, status FROM entities WHERE lei = ?", (lei,)).fetchone()
        return ReferenceEntity(**dict(row)) if row else None

    def close(self) -> None:
        if self._conn is not None:
            self._conn.close()
            self._conn = None


_adapter_cache: tuple[str, SqliteReferenceDataAdapter] | None = None


def get_reference_adapter(data_dir: Path | str | None = None) -> SqliteReferenceDataAdapter | None:
    """获取进程内快照适配器；快照缺失返回 None，由服务层降级为 DATA_SOURCE_UNAVAILABLE。"""
    global _adapter_cache
    target = Path(data_dir) if data_dir is not None else get_verify_settings().data_path
    manifest = target / MANIFEST_FILE
    stamp = manifest.stat().st_mtime_ns if manifest.is_file() else 0
    key = f"{target.resolve()}:{stamp}"
    if _adapter_cache is not None and _adapter_cache[0] == key:
        return _adapter_cache[1]
    if _adapter_cache is not None:
        _adapter_cache[1].close()
        _adapter_cache = None
    try:
        adapter = SqliteReferenceDataAdapter(target)
    except SnapshotMissingError:
        return None
    _adapter_cache = (key, adapter)
    return adapter


def reset_reference_adapter() -> None:
    """抓取/重建索引后刷新进程内适配器。"""
    global _adapter_cache
    if _adapter_cache is not None:
        _adapter_cache[1].close()
        _adapter_cache = None
