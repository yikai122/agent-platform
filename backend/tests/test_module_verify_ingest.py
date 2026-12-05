"""M3 参考数据链单测：zip → SQLite 索引 → manifest → 适配器检索。

不触网：用临时 zip 模拟 GLEIF 黄金副本，验证裁剪、状态过滤、缺列失败与降级。
"""

from __future__ import annotations

import csv
import json
import zipfile
from pathlib import Path

import pytest

from app.plugin.module_verify.adapters.gleif_ingest import build_index, run
from app.plugin.module_verify.adapters.reference_data import (
    SnapshotMissingError,
    SnapshotQualityError,
    SqliteReferenceDataAdapter,
    get_reference_adapter,
    reset_reference_adapter,
)

HEADER = ["LEI", "Entity.LegalName", "Entity.LegalJurisdiction", "Entity.Status"]
ROWS = [
    ["529900T8BM49AURSDO55", "ACME CO., LTD.", "US-DE", "ACTIVE"],
    ["5493001KJTIIGC8Y1R12", "Acme Company Limited", "US", "ACTIVE"],
    ["815600F58F7382929F40", "腾讯科技（深圳）有限公司", "CN", "ACTIVE"],
    ["254900PMALKJRL1YGQ18", "LAPSED HOLDINGS", "CN", "INACTIVE"],
    ["213800QILIUD4ROSUO03", "BRITISH WIDGETS LTD", "GB", "ACTIVE"],
]


def _write_zip(tmp_path: Path, header: list[str] | None = None, rows: list[list[str]] | None = None) -> Path:
    csv_path = tmp_path / "lei2.csv"
    with csv_path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(header or HEADER)
        if header is None:
            writer.writerows(ROWS if rows is None else rows)
        else:
            writer.writerow(["529900T8BM49AURSDO55", "ACME CO., LTD.", "US"])
    zip_path = tmp_path / "lei2-42911.zip"
    with zipfile.ZipFile(zip_path, "w") as archive:
        archive.write(csv_path, "lei2-test.csv")
    return zip_path


def test_build_index_filters_jurisdiction_and_status(tmp_path: Path) -> None:
    zip_path = _write_zip(tmp_path)
    out_dir = tmp_path / "gleif"

    manifest = build_index(
        zip_path,
        out_dir,
        jurisdictions=frozenset({"CN", "US"}),
        content_date="2026-12-02 09:00:01",
        cdf_version="LEI_3.1",
        source_file_id=42911,
    )

    assert manifest["record_count"] == len(ROWS)
    assert manifest["indexed_count"] == 3
    assert manifest["license"] == "CC0-1.0"
    assert manifest["jurisdictions"] == ["CN", "US"]
    assert manifest["dataset_id"] == "gleif-lei2-20261202-0900"
    assert manifest["zip_checksum"].startswith("sha256:")
    assert (out_dir / "manifest.json").is_file()
    assert (out_dir / manifest["index_file"]).is_file()
    assert manifest["quality_status"] == "passed"
    assert manifest["truth_source"] == "not_labeled"


def test_build_index_limit(tmp_path: Path) -> None:
    zip_path = _write_zip(tmp_path)
    manifest = build_index(zip_path, tmp_path / "gleif", jurisdictions=frozenset(), limit=1)
    assert manifest["indexed_count"] == 1


def test_build_index_fails_on_missing_column(tmp_path: Path) -> None:
    zip_path = _write_zip(tmp_path, header=["LEI", "Entity.LegalName", "Entity.Status"])
    with pytest.raises(RuntimeError, match="缺少列"):
        build_index(zip_path, tmp_path / "gleif", jurisdictions=frozenset())


def test_exact_hit_skips_prefix_expansion(tmp_path: Path) -> None:
    """精确命中直接返回：不再合并前缀候选，避免真实快照下撞 CANDIDATE_OVERFLOW。"""
    csv_path = tmp_path / "lei2.csv"
    with csv_path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(HEADER)
        writer.writerows(
            [
                ["529900T8BM49AURSDO55", "ACME CO., LTD.", "US", "ACTIVE"],
                ["5493001KJTIIGC8Y1R12", "ACME CO., LTD. HOLDINGS", "US", "ACTIVE"],
                ["815600F58F7382929F40", "ACME CO., LTD. GROUP", "US", "ACTIVE"],
            ]
        )
    zip_path = tmp_path / "lei2-exact.zip"
    with zipfile.ZipFile(zip_path, "w") as archive:
        archive.write(csv_path, "lei2-test.csv")

    out_dir = tmp_path / "gleif"
    build_index(zip_path, out_dir, jurisdictions=frozenset({"US"}))

    adapter = SqliteReferenceDataAdapter(out_dir)
    try:
        matched = adapter.search("Acme Co Ltd", "US")
        assert [entity.lei for entity in matched] == ["529900T8BM49AURSDO55"]
    finally:
        adapter.close()


def test_adapter_search_variants_and_blocking(tmp_path: Path) -> None:
    zip_path = _write_zip(tmp_path)
    out_dir = tmp_path / "gleif"
    build_index(zip_path, out_dir, jurisdictions=frozenset({"CN", "US"}))

    adapter = SqliteReferenceDataAdapter(out_dir)
    try:
        expected_acme = {"529900T8BM49AURSDO55", "5493001KJTIIGC8Y1R12"}
        assert {entity.lei for entity in adapter.search("Acme Co Ltd", "US")} == expected_acme
        # 辖区不作硬过滤：跨辖区候选要能被 kernel.decide 看见才能给 COUNTRY_MISMATCH
        assert {entity.lei for entity in adapter.search("Acme Co Ltd", "CN")} == expected_acme

        by_cjk = adapter.search("腾讯科技(深圳)有限公司", "中国")
        assert [entity.lei for entity in by_cjk] == ["815600F58F7382929F40"]

        # GB 未入索引（辖区裁剪）
        assert adapter.search("British Widgets", "GB") == []
        # 空名称直接返回空，不查库
        assert adapter.search("   ", "US") == []
        assert adapter.meta().indexed_count == 3
        assert adapter.meta().license == "CC0-1.0"
    finally:
        adapter.close()


def test_missing_snapshot_degrades_without_error(tmp_path: Path) -> None:
    reset_reference_adapter()
    assert get_reference_adapter(tmp_path) is None
    with pytest.raises(SnapshotMissingError):
        SqliteReferenceDataAdapter(tmp_path)
    reset_reference_adapter()


def test_run_from_file(tmp_path: Path) -> None:
    zip_path = _write_zip(tmp_path)
    out_dir = tmp_path / "gleif"

    manifest = run(from_file=zip_path, data_dir=out_dir, jurisdictions=frozenset({"US"}), version="local-test")

    assert manifest is not None
    assert manifest["version"] == "local-test"
    assert manifest["record_count"] == len(ROWS)
    assert manifest["indexed_count"] == 2
    reset_reference_adapter()


@pytest.mark.parametrize("invalid", [
    ["529900T8BM49AURSDO55", "", "US", "ACTIVE"],
    ["529900T8BM49AURSDO56", "Bad checksum", "US", "ACTIVE"],
    ["529900T8BM49AURSDO55", "Acme", "XX", "ACTIVE"],
    ["529900T8BM49AURSDO55", "Acme", "US", "UNKNOWN"],
])
def test_quality_failure_preserves_previous_snapshot(tmp_path, invalid):
    """reference-data → 参考数据质量检查 → 必需字段或格式异常。"""
    out = tmp_path / "snapshot"
    source = _write_zip(tmp_path)
    good = build_index(source, out, jurisdictions=frozenset({"US", "CN"}))
    before = (out / "manifest.json").read_bytes()
    source = _write_zip(tmp_path, rows=[invalid])
    with pytest.raises(RuntimeError, match="质量失败"):
        build_index(source, out, jurisdictions=frozenset())
    assert (out / "manifest.json").read_bytes() == before
    assert (out / good["index_file"]).is_file()
    assert any(json.loads(path.read_text())["status"] == "failed" for path in out.glob("quality-*.json"))


@pytest.mark.parametrize("other_name", ["ACME CO., LTD.", "Conflicting Entity"])
def test_duplicate_lei_never_silently_replaced(tmp_path, other_name):
    rows = [ROWS[0], [ROWS[0][0], other_name, "US", "ACTIVE"]]
    with pytest.raises(RuntimeError, match="重复或冲突"):
        build_index(_write_zip(tmp_path, rows=rows), tmp_path / "snapshot", jurisdictions=frozenset())
    assert not (tmp_path / "snapshot" / "manifest.json").exists()


def test_reference_integrity_and_get_entity(tmp_path):
    out = tmp_path / "snapshot"
    meta = build_index(_write_zip(tmp_path), out, jurisdictions=frozenset({"US"}))
    adapter = SqliteReferenceDataAdapter(out)
    assert adapter.get_entity(ROWS[0][0]).lei == ROWS[0][0]
    assert adapter.get_entity("' OR 1=1 --") is None
    adapter.close()
    with (out / meta["index_file"]).open("ab") as handle:
        handle.write(b"tampered")
    with pytest.raises(SnapshotQualityError, match="校验和"):
        SqliteReferenceDataAdapter(out)


def test_checksum_and_partial_snapshot_are_rejected(tmp_path):
    source = _write_zip(tmp_path)
    out = tmp_path / "snapshot"
    with pytest.raises(RuntimeError, match="校验和"):
        build_index(source, out, jurisdictions=frozenset(), zip_checksum="sha256:wrong")
    build_index(source, out, jurisdictions=frozenset(), limit=1)
    with pytest.raises(SnapshotQualityError, match="完整质量"):
        SqliteReferenceDataAdapter(out)


LEI_XML = """<?xml version="1.0" encoding="UTF-8"?>
<lei:LEIData xmlns:lei="http://www.gleif.org/data/schema/leidata/2016">
<lei:LEIHeader><lei:ContentDate>2026-12-02T09:00:01Z</lei:ContentDate></lei:LEIHeader>
<lei:LEIRecords>
  <lei:LEIRecord>
    <lei:LEI>529900T8BM49AURSDO55</lei:LEI>
    <lei:Entity>
      <lei:LegalName xml:lang="de">ACME DE</lei:LegalName>
      <lei:LegalName xml:lang="en">ACME CO., LTD.</lei:LegalName>
      <lei:LegalJurisdiction>US-DE</lei:LegalJurisdiction>
      <lei:EntityStatus>ACTIVE</lei:EntityStatus>
    </lei:Entity>
  </lei:LEIRecord>
  <lei:LEIRecord>
    <lei:LEI>815600F58F7382929F40</lei:LEI>
    <lei:Entity>
      <lei:LegalName xml:lang="en">腾讯科技（深圳）有限公司</lei:LegalName>
      <lei:LegalJurisdiction>CN</lei:LegalJurisdiction>
      <lei:EntityStatus>ACTIVE</lei:EntityStatus>
    </lei:Entity>
  </lei:LEIRecord>
  <lei:LEIRecord>
    <lei:LEI>254900PMALKJRL1YGQ18</lei:LEI>
    <lei:Entity>
      <lei:LegalName xml:lang="en">LAPSED HOLDINGS</lei:LegalName>
      <lei:LegalJurisdiction>CN</lei:LegalJurisdiction>
      <lei:EntityStatus>INACTIVE</lei:EntityStatus>
    </lei:Entity>
  </lei:LEIRecord>
</lei:LEIRecords>
</lei:LEIData>
"""


def test_build_index_from_lei_cdf_xml(tmp_path: Path) -> None:
    """官方 lei2 包是 LEI-CDF XML：流式解析、取 en 名称、同样按状态与辖区裁剪。"""
    xml_path = tmp_path / "lei2.xml"
    xml_path.write_text(LEI_XML, encoding="utf-8")
    zip_path = tmp_path / "lei2-42911.zip"
    with zipfile.ZipFile(zip_path, "w") as archive:
        archive.write(xml_path, "20261202-gleif-concatenated-file-lei2.xml")

    out_dir = tmp_path / "gleif"
    manifest = build_index(zip_path, out_dir, jurisdictions=frozenset({"CN", "US"}))

    assert manifest["record_count"] == 3
    assert manifest["indexed_count"] == 2

    adapter = SqliteReferenceDataAdapter(out_dir)
    try:
        us = adapter.search("ACME Co Ltd", "US")
        assert [entity.name for entity in us] == ["ACME CO., LTD."]
        assert adapter.search("腾讯科技(深圳)有限公司", "CN")
        assert adapter.search("LAPSED", "CN") == []
    finally:
        adapter.close()
