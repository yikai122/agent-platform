"""GLEIF 黄金副本低频抓取与本地快照索引构建。

设计约束（与 requirements §4.8 / design/00 §1.4 对齐）：
- 官方来源：``leidata.gleif.org`` 的黄金副本元数据与 zip 直链；许可 CC0-1.0；
  包内为 LEI-CDF XML（lei2）或 CSV，两种格式都能流式解析；
- 低频：元数据 1 次请求 + zip 分段 Range（段间 sleep(interval)），单连接、串行、指数退避，
  段内 30 秒无新字节即断线并回滚半段后续传；
- 可复现：落 manifest（content_date / cdf_version / zip 校验和 / 行数 / 辖区范围）；
- 不静默失败：缺列、缺表头、下载失败都抛错并留日志。

用法::

    uv run -m app.plugin.module_verify.adapters.gleif_ingest --metadata-only
    uv run -m app.plugin.module_verify.adapters.gleif_ingest
    uv run -m app.plugin.module_verify.adapters.gleif_ingest --from-file data/gleif/lei2-42911.zip
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import os
import sqlite3
import threading
import time
import xml.etree.ElementTree as ET
import zipfile
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from uuid import uuid4

import httpx

from app.core.logger import logger
from app.plugin.module_verify.adapters.reference_data import INDEX_FILE, MANIFEST_FILE
from app.plugin.module_verify.config import VerifySettings, get_verify_settings
from app.plugin.module_verify.kernel.normalize import normalize_country, normalize_name, valid_lei

LICENSE = "CC0-1.0"
BATCH_SIZE = 5000
PROGRESS_EVERY = 100_000
CHUNK_SIZE = 256 * 1024
# 官方 zip 单文件约 500MB，长时间单连接容易被对端或网络设备掐断（对端半开时
# read timeout 不一定触发）；按 16MB 分段 Range 下载，段内加无进展看门狗。
RANGE_CHUNK_BYTES = 16 * 1024 * 1024


class _StallGuard:
    """无进展看门狗：连续 ``stall_seconds`` 没收到新字节就关闭响应，迫使主线程抛错重试。"""

    def __init__(self, response: httpx.Response, stall_seconds: float) -> None:
        self._response = response
        self._stall_seconds = stall_seconds
        self._last = time.monotonic()
        self._stop = threading.Event()
        self._thread = threading.Thread(target=self._watch, name="gleif-stall-guard", daemon=True)

    def __enter__(self) -> _StallGuard:
        self._thread.start()
        return self

    def __exit__(self, *exc_info: object) -> None:
        self._stop.set()

    def touch(self) -> None:
        self._last = time.monotonic()

    def _watch(self) -> None:
        while not self._stop.wait(1.0):
            if time.monotonic() - self._last > self._stall_seconds:
                logger.warning("GLEIF 下载 {} 秒无进展，断开并从断点重试", int(self._stall_seconds))
                self._response.close()
                return


def _now_iso() -> str:
    return datetime.now(UTC).isoformat(timespec="seconds")


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return f"sha256:{digest.hexdigest()}"


def _dataset_id(content_date: str | None, fallback: str) -> str:
    if content_date:
        for pattern in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M", "%Y-%m-%d"):
            try:
                parsed = datetime.strptime(content_date, pattern)
            except ValueError:
                continue
            return f"gleif-lei2-{parsed:%Y%m%d-%H%M}"
    return f"gleif-lei2-{fallback}"


def _client(settings: VerifySettings) -> httpx.Client:
    """单连接客户端：并发抓取是封禁风险，这里显式限制为 1。"""
    return httpx.Client(
        timeout=httpx.Timeout(settings.request_timeout_seconds),
        follow_redirects=True,
        headers={"User-Agent": settings.user_agent, "Accept": "*/*"},
        limits=httpx.Limits(max_connections=1, max_keepalive_connections=1),
    )


def fetch_metadata(client: httpx.Client, url: str) -> dict[str, Any]:
    """拉取黄金副本元数据（小 JSON，一次请求）。"""
    response = client.get(url)
    response.raise_for_status()
    payload = response.json()
    if not isinstance(payload, dict) or not isinstance(payload.get("data"), list) or not payload["data"]:
        raise RuntimeError("GLEIF 元数据为空或格式不符")
    return payload


def pick_latest(metadata: dict[str, Any]) -> dict[str, Any]:
    """按 content_date + id 取最新版本。"""
    items = metadata.get("data") or []
    if not items:
        raise RuntimeError("GLEIF 元数据没有可用版本")
    return max(items, key=lambda item: (str(item.get("content_date") or ""), int(item.get("id") or 0)))


def _fetch_range(
    client: httpx.Client,
    url: str,
    part: Path,
    start: int,
    end: int | None,
    *,
    retries: int,
    interval: float,
    stall_seconds: float,
) -> None:
    headers = {"Range": f"bytes={start}-{end}"} if end is not None else {"Range": f"bytes={start}-"}
    last_error: Exception | None = None
    for attempt in range(retries + 1):
        try:
            # 上次尝试中途失败会留下半段数据；先回滚到 start，否则重试会重复追加造成损坏
            if part.exists() and part.stat().st_size > start:
                with part.open("r+b") as rollback:
                    rollback.truncate(start)
            with client.stream("GET", url, headers=headers) as response:
                response.raise_for_status()
                # 206 = 按段续传；200 = 对端忽略 Range，从头写，后续进度判断会自然收敛
                mode = "ab" if response.status_code == 206 else "wb"
                with part.open(mode) as handle, _StallGuard(response, stall_seconds) as guard:
                    for chunk in response.iter_bytes(CHUNK_SIZE):
                        handle.write(chunk)
                        guard.touch()
            return
        except (httpx.HTTPError, OSError, RuntimeError) as exc:
            last_error = exc
            sleep_seconds = min(60.0, max(interval, 1.0) * (2**attempt))
            logger.warning("GLEIF 分段下载失败（{}-{}，第 {} 次）：{}；{} 秒后重试", start, end, attempt + 1, exc, sleep_seconds)
            time.sleep(sleep_seconds)
    raise RuntimeError(f"GLEIF 分段下载失败（{start}-{end}）：{last_error}")


def _verify_zip(path: Path) -> None:
    """整包 CRC 校验：续传拼接错位、半段残留都会在这里暴露。"""
    try:
        with zipfile.ZipFile(path) as archive:
            bad_member = archive.testzip()
    except (zipfile.BadZipFile, OSError) as exc:
        raise RuntimeError(f"GLEIF zip 无法打开：{path.name}（{exc}）") from exc
    if bad_member is not None:
        raise RuntimeError(f"GLEIF zip 成员 CRC 校验失败：{path.name} -> {bad_member}")


def download(
    client: httpx.Client,
    url: str,
    dest: Path,
    *,
    retries: int,
    interval: float,
    stall_seconds: float = 30.0,
    expected_size: int | None = None,
    chunk_bytes: int = RANGE_CHUNK_BYTES,
) -> tuple[str, int]:
    """分段下载 zip：每段独立重试、无进展看门狗与进度日志；校验失败自动整包重下一次。"""
    part = dest.with_name(dest.name + ".part")

    for integrity_attempt in range(2):
        if expected_size:
            while True:
                current = part.stat().st_size if part.exists() else 0
                if current >= expected_size:
                    break
                end = min(current + chunk_bytes, expected_size) - 1
                _fetch_range(
                    client,
                    url,
                    part,
                    current,
                    end,
                    retries=retries,
                    interval=interval,
                    stall_seconds=stall_seconds,
                )
                new_size = part.stat().st_size
                if new_size <= current:
                    raise RuntimeError(f"GLEIF 下载无进展：{current} -> {new_size}")
                logger.info("GLEIF 下载进度：{} / {} 字节", new_size, expected_size)
                time.sleep(interval)
        else:
            _fetch_range(
                client,
                url,
                part,
                0,
                None,
                retries=retries,
                interval=interval,
                stall_seconds=stall_seconds,
            )

        os.replace(part, dest)
        try:
            _verify_zip(dest)
            break
        except RuntimeError:
            dest.unlink(missing_ok=True)
            part.unlink(missing_ok=True)
            if integrity_attempt == 1:
                raise
            logger.warning("GLEIF zip 校验失败（疑似续传拼接损坏），删除后整包重下")

    size = dest.stat().st_size
    logger.info("GLEIF 下载完成：{}（{} 字节）", dest.name, size)
    return _sha256_file(dest), size


def _detect_columns(fieldnames: list[str] | None) -> dict[str, str]:
    """按列名定位 LEI/名称/辖区/状态；缺列直接失败，不猜列序。"""
    if not fieldnames:
        raise RuntimeError("GLEIF 参考数据缺少表头")

    lowered = {name: name.strip().lower() for name in fieldnames if name}

    def find(predicate) -> str | None:
        return next((name for name, low in lowered.items() if predicate(low)), None)

    columns = {
        "lei": find(lambda low: low == "lei"),
        "name": find(lambda low: "legalname" in low and "xmllang" not in low),
        "jurisdiction": find(lambda low: "legaljurisdiction" in low),
        "status": find(lambda low: low == "entity.status") or find(lambda low: "entity.status" in low),
    }
    missing = [key for key, value in columns.items() if not value]
    if missing:
        raise RuntimeError(f"GLEIF 参考数据缺少列：{missing}；列名样例：{list(fieldnames)[:20]}")
    return {key: str(value) for key, value in columns.items()}


def _local(tag: str) -> str:
    """去命名空间后的标签名（LEI-CDF 带 ``lei:`` 前缀）。"""
    return tag.rsplit("}", 1)[-1]


_XML_LANG = "{http://www.w3.org/XML/1998/namespace}lang"


def _iter_csv_rows(stream: io.BufferedIOBase):
    """CSV 路径：按表头产出字典，列表名与 XML 路径保持一致。"""
    text = io.TextIOWrapper(stream, encoding="utf-8-sig", errors="replace", newline="")
    yield from csv.DictReader(text)


def _iter_xml_rows(stream: io.BufferedIOBase):
    """LEI-CDF XML 路径：逐条产出与 CSV 列名对齐的字典。

    8.7GB 解压后体积，必须 iterparse + 逐条 clear，保持常量内存。
    """
    context = ET.iterparse(stream, events=("start", "end"))
    _, root = next(context)
    for event, elem in context:
        if event != "end" or _local(elem.tag) != "LEIRecord":
            continue
        lei = name = jurisdiction = status = None
        for child in elem:
            tag = _local(child.tag)
            if tag == "LEI":
                lei = (child.text or "").strip()
                continue
            if tag != "Entity":
                continue
            for field in child:
                tag = _local(field.tag)
                if tag == "LegalName":
                    value = (field.text or "").strip()
                    if name is None or field.get(_XML_LANG) == "en":
                        name = value
                elif tag == "LegalJurisdiction":
                    jurisdiction = (field.text or "").strip()
                elif tag == "EntityStatus":
                    status = (field.text or "").strip()
        yield {
            "LEI": lei,
            "Entity.LegalName": name,
            "Entity.LegalJurisdiction": jurisdiction,
            "Entity.Status": status,
        }
        elem.clear()
        root.clear()


def _iter_zip_records(zip_path: Path):
    """流式读取 zip 内最大的数据文件（XML 或 CSV），避免整文件进内存。"""
    with zipfile.ZipFile(zip_path) as archive:
        candidates = [name for name in archive.namelist() if name.lower().endswith((".xml", ".csv"))]
        if not candidates:
            raise RuntimeError(f"zip 内没有 XML/CSV：{zip_path}")
        target = max(candidates, key=lambda name: archive.getinfo(name).file_size)
        logger.info("解析数据文件：{}（解压后 {} 字节）", target, archive.getinfo(target).file_size)
        with archive.open(target) as stream:
            if target.lower().endswith(".xml"):
                yield from _iter_xml_rows(stream)
            else:
                yield from _iter_csv_rows(stream)


def build_index(
    zip_path: Path,
    out_dir: Path,
    *,
    jurisdictions: frozenset[str],
    limit: int | None = None,
    version: str | None = None,
    content_date: str | None = None,
    cdf_version: str | None = None,
    source_url: str | None = None,
    source_file_id: int | None = None,
    zip_checksum: str | None = None,
) -> dict[str, Any]:
    """构建不可变索引；质量通过后原子发布清单，失败不覆盖旧快照。"""
    if limit is not None and limit < 1:
        raise ValueError("limit必须大于零")
    out_dir.mkdir(parents=True, exist_ok=True)
    build_id = uuid4().hex
    tmp_index = out_dir / f"index-{build_id}.tmp"
    index_path = out_dir / f"index-{build_id}.sqlite"
    quality_path = out_dir / f"quality-{build_id}.json"
    actual_zip_checksum = _sha256_file(zip_path)
    if zip_checksum and zip_checksum != actual_zip_checksum:
        quality_path.write_text(json.dumps({"status": "failed", "error": "checksum_mismatch"}), encoding="utf-8")
        raise RuntimeError("参考数据校验和不匹配")

    connection = sqlite3.connect(tmp_index)
    connection.execute("PRAGMA journal_mode=OFF")
    connection.execute("PRAGMA synchronous=OFF")
    connection.execute("PRAGMA temp_store=MEMORY")
    connection.execute(
        "CREATE TABLE entities ("
        "lei TEXT PRIMARY KEY, "
        "name TEXT NOT NULL, "
        "norm_name TEXT NOT NULL, "
        "jurisdiction TEXT, "
        "status TEXT NOT NULL)"
    )

    record_count = 0
    indexed_count = 0
    batch: list[tuple[str, str, str, str | None, str]] = []
    columns: dict[str, str] | None = None

    connection.execute("CREATE TABLE seen (lei TEXT PRIMARY KEY)")
    error = ""
    try:
        for row in _iter_zip_records(zip_path):
            if columns is None:
                columns = _detect_columns(list(row.keys()))
            record_count += 1
            lei = (row.get(columns["lei"]) or "").strip()
            name = (row.get(columns["name"]) or "").strip()
            status = (row.get(columns["status"]) or "").strip().upper()
            jurisdiction = normalize_country(row.get(columns["jurisdiction"]))
            if not valid_lei(lei) or not normalize_name(name) or not jurisdiction or status not in {"ACTIVE", "INACTIVE"}:
                error = "invalid_required_fields"
                raise RuntimeError(f"参考数据质量失败：第{record_count}条记录的必需字段无效")
            try:
                connection.execute("INSERT INTO seen VALUES (?)", (lei,))
            except sqlite3.IntegrityError as exc:
                error = "duplicate_or_conflicting_lei"
                raise RuntimeError(f"参考数据质量失败：第{record_count}条记录LEI重复或冲突") from exc
            if status != "ACTIVE" or (jurisdictions and jurisdiction not in jurisdictions):
                continue
            batch.append((lei, name, normalize_name(name), jurisdiction, status))
            indexed_count += 1
            if len(batch) >= BATCH_SIZE:
                connection.executemany("INSERT INTO entities VALUES (?, ?, ?, ?, ?)", batch)
                batch.clear()
            if limit is not None and indexed_count >= limit:
                break
        if not indexed_count:
            error = "empty_dataset"
            raise RuntimeError("参考数据质量失败：无有效记录")
        if batch:
            connection.executemany("INSERT INTO entities VALUES (?, ?, ?, ?, ?)", batch)
        connection.execute("DROP TABLE seen")
        connection.execute("CREATE INDEX idx_entities_norm ON entities(norm_name)")
        connection.execute("CREATE INDEX idx_entities_jur_norm ON entities(jurisdiction, norm_name)")
        connection.commit()
    except (RuntimeError, ValueError, sqlite3.Error, OSError, ET.ParseError, zipfile.BadZipFile) as exc:
        quality_path.write_text(json.dumps({"status": "failed", "row": record_count, "error": error or type(exc).__name__}), encoding="utf-8")
        raise
    finally:
        connection.close()
    os.replace(tmp_index, index_path)
    quality_path.write_text(json.dumps({"status": "passed", "checked_records": record_count, "complete": limit is None}), encoding="utf-8")

    resolved_version = version or content_date or zip_path.stem
    manifest = {
        "dataset_id": _dataset_id(content_date, resolved_version.replace(" ", "-").replace(":", "")),
        "name": "GLEIF LEI Level 1 Golden Copy",
        "source": "GLEIF",
        "source_url": source_url,
        "source_file_id": source_file_id,
        "version": resolved_version,
        "content_date": content_date,
        "cdf_version": cdf_version,
        "zip_file": zip_path.name,
        "zip_checksum": actual_zip_checksum,
        "index_checksum": _sha256_file(index_path),
        "quality_status": "passed",
        "quality_report": quality_path.name,
        "complete": limit is None,
        "record_count": record_count,
        "indexed_count": indexed_count,
        "jurisdictions": sorted(jurisdictions),
        "license": LICENSE,
        "reference_source": "GLEIF published LEI records (CDF)",
        "truth_source": "not_labeled",
        "labeler": None,
        "reviewer": None,
        "status": "active",
        "built_at": _now_iso(),
        "index_file": index_path.name,
    }
    manifest_path = out_dir / f"manifest-{build_id}.tmp"
    (out_dir / f"manifest-{build_id}.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    os.replace(manifest_path, out_dir / MANIFEST_FILE)

    logger.info(
        "快照索引完成：扫描 {} 行，入索引 {} 行，辖区 {}，dataset_id={}",
        record_count,
        indexed_count,
        sorted(jurisdictions) or "ALL",
        manifest["dataset_id"],
    )
    return manifest


def _read_manifest(data_dir: Path) -> dict[str, Any] | None:
    path = data_dir / MANIFEST_FILE
    if not path.is_file():
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return None


def run(
    *,
    data_dir: Path | None = None,
    from_file: Path | None = None,
    jurisdictions: frozenset[str] | None = None,
    limit: int | None = None,
    force: bool = False,
    metadata_only: bool = False,
    version: str | None = None,
) -> dict[str, Any] | None:
    """执行一次抓取/构建；返回 manifest（metadata_only 返回最新元数据）。"""
    settings = get_verify_settings()
    base = (data_dir or settings.data_path).expanduser()
    base.mkdir(parents=True, exist_ok=True)
    allowed = settings.jurisdiction_set if jurisdictions is None else jurisdictions

    if from_file is not None:
        zip_path = from_file.expanduser()
        if not zip_path.is_file():
            raise FileNotFoundError(f"本地 zip 不存在：{zip_path}")
        return build_index(zip_path, base, jurisdictions=allowed, limit=limit, version=version)

    with _client(settings) as client:
        latest = pick_latest(fetch_metadata(client, settings.metadata_url))
        if metadata_only:
            logger.info(
                "GLEIF 最新版本：id={} content_date={} cdf_version={} records={} size={}",
                latest.get("id"),
                latest.get("content_date"),
                latest.get("cdf_version"),
                latest.get("record_count"),
                latest.get("filesize"),
            )
            return latest

        file_id = int(latest.get("id") or 0)
        content_date = str(latest.get("content_date") or "")
        zip_path = base / f"lei2-{file_id}.zip"
        existing = _read_manifest(base)
        if (
            not force
            and existing is not None
            and int(existing.get("source_file_id") or 0) == file_id
            and (base / str(existing.get("index_file", INDEX_FILE))).is_file()
            and existing.get("quality_status") == "passed"
            and existing.get("complete") is True
            and existing.get("jurisdictions") == sorted(allowed)
        ):
            logger.info("快照已是最新（id={}），本次不下载", file_id)
            return existing

        if force or not zip_path.is_file():
            time.sleep(settings.request_interval_seconds)
            checksum, _ = download(
                client,
                str(latest.get("file")),
                zip_path,
                retries=settings.download_retries,
                interval=settings.request_interval_seconds,
                stall_seconds=settings.download_stall_seconds,
                expected_size=int(latest.get("filesize") or 0) or None,
            )
        else:
            logger.info("复用已下载 zip：{}", zip_path.name)
            checksum = _sha256_file(zip_path)

    return build_index(
        zip_path,
        base,
        jurisdictions=allowed,
        limit=limit,
        version=version or content_date or None,
        content_date=content_date or None,
        cdf_version=latest.get("cdf_version"),
        source_url=latest.get("file"),
        source_file_id=file_id,
        zip_checksum=checksum,
    )


def _parse_jurisdictions(raw: str | None, settings: VerifySettings) -> frozenset[str]:
    if raw is None:
        return settings.jurisdiction_set
    return frozenset(item.strip().upper() for item in raw.split(",") if item.strip())


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="GLEIF 黄金副本低频抓取与本地索引构建")
    parser.add_argument("--data-dir", type=Path, default=None, help="数据目录，默认 VERIFY_DATA_DIR")
    parser.add_argument("--from-file", type=Path, default=None, help="离线 zip 路径，跳过下载")
    parser.add_argument("--jurisdictions", default=None, help="逗号分隔辖区；传空串表示全量")
    parser.add_argument("--limit", type=int, default=None, help="最多入索引行数（联调用）")
    parser.add_argument("--force", action="store_true", help="忽略已有快照强制重下/重建")
    parser.add_argument("--metadata-only", action="store_true", help="只查看官方最新版本")
    parser.add_argument("--version", default=None, help="自定义 dataset 版本（默认取 content_date）")
    args = parser.parse_args(argv)

    settings = get_verify_settings()
    manifest = run(
        data_dir=args.data_dir,
        from_file=args.from_file,
        jurisdictions=_parse_jurisdictions(args.jurisdictions, settings),
        limit=args.limit,
        force=args.force,
        metadata_only=args.metadata_only,
        version=args.version,
    )
    if manifest is not None:
        keys = ("dataset_id", "version", "indexed_count", "jurisdictions", "zip_checksum")
        if "content_date" in manifest and "dataset_id" not in manifest:
            keys = ("id", "content_date", "record_count", "cdf_version", "filesize")
        logger.info("结果：{}", json.dumps({key: manifest.get(key) for key in keys}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
