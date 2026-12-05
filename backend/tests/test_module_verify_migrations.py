"""核验迁移验收：隔离库升级、降级、旧数据保留与无模型漂移。

隔离库由已初始化的测试库克隆而来（脚手架历史迁移依赖初始化脚本创建的表，空库升级链不可行），
仅在该副本上执行升降级，不触碰开发/生产库、迁移历史与 alembic 配置。
"""

from __future__ import annotations

import sqlite3
from datetime import UTC, date, datetime
from pathlib import Path

import pytest
import sqlalchemy as sa
from alembic import command
from alembic.config import Config
from alembic.script import ScriptDirectory

from app.config.path_conf import ALEMBIC_VERSION_DIR
from app.config.setting import settings
from app.plugin.module_verify.model import VerifyDecisionModel, VerifyJobModel, VerifyRowModel

BACKEND_DIR = Path(__file__).resolve().parent.parent
PREVIOUS_REVISION = "a1c2e3f4b5d6"
HEAD_REVISION = "b2d3f4a5c6e7"
JOB_COLUMNS = {
    "contract_version", "input_data", "result_data", "usage_data", "trace_uuid", "fingerprint",
    "dedupe_key", "active_owner", "lease_token", "lease_expires_at", "error_code", "review_revision",
}
DECISION_COLUMNS = {"evidence_refs", "matched_lei"}
NEW_TABLES = {"verify_budget", "verify_usage", "verify_evaluation"}
PERMISSIONS = {
    "module_verify:job:create", "module_verify:trace:query", "module_verify:trace:replay",
    "module_verify:decision:create", "module_verify:decision:query", "module_verify:evaluation:query",
}


def _config() -> Config:
    """指向仓库内迁移目录的 Alembic 配置。"""
    config = Config(str(BACKEND_DIR / "alembic.ini"))
    config.set_main_option("script_location", str(BACKEND_DIR / "app" / "alembic"))
    return config


def _sample_value(column_type) -> object:
    """为无默认值的非空列生成占位值。"""
    if isinstance(column_type, sa.JSON):
        return "{}"
    if isinstance(column_type, sa.Boolean):
        return False
    if isinstance(column_type, (sa.Integer, sa.BigInteger)):
        return 0
    if isinstance(column_type, (sa.Float, sa.Numeric)):
        return 0.0
    if isinstance(column_type, sa.DateTime):
        return datetime.now(UTC).replace(tzinfo=None)
    if isinstance(column_type, sa.Date):
        return date.today()
    return "legacy"


def _insert_minimal(conn, table: str, overrides: dict) -> int:
    """按反射结果补齐非空列后插入一行，返回自增主键。"""
    values: dict[str, object] = {}
    for column in sa.inspect(conn).get_columns(table):
        name = column["name"]
        if name == "id" or name in overrides:
            continue
        if column["nullable"] or column.get("default") is not None or column.get("server_default") is not None:
            continue
        values[name] = _sample_value(column["type"])
    values.update(overrides)
    columns = ", ".join(f'"{key}"' for key in values)
    placeholders = ", ".join(f":{key}" for key in values)
    return conn.execute(sa.text(f'INSERT INTO "{table}" ({columns}) VALUES ({placeholders})'), values).lastrowid


def _columns(engine, table: str) -> set[str]:
    return {column["name"] for column in sa.inspect(engine).get_columns(table)}


def _unique_indexes(engine, table: str) -> set[tuple[str, ...]]:
    return {tuple(item["column_names"]) for item in sa.inspect(engine).get_indexes(table) if item.get("unique")}


@pytest.fixture(autouse=True)
def restore_database_settings():
    """用例结束后恢复全局数据库配置，避免影响同进程其他测试。"""
    original = (settings.DATABASE_TYPE, settings.DATABASE_NAME)
    yield
    settings.DATABASE_TYPE, settings.DATABASE_NAME = original


def _clone(tmp_path, name: str) -> str:
    """用 SQLite 在线备份克隆已初始化测试库，返回副本路径。"""
    db_path = tmp_path / name
    source = sqlite3.connect(f"file:{settings.DATABASE_NAME}?mode=ro", uri=True)
    target = sqlite3.connect(str(db_path))
    with target:
        source.backup(target)
    target.close()
    source.close()
    settings.DATABASE_TYPE = "sqlite"
    settings.DATABASE_NAME = str(db_path)
    return str(db_path)


@pytest.fixture
def head_db(test_client, tmp_path):
    """保持在 head 的隔离副本。"""
    return _config(), _clone(tmp_path, "verify-head.db")


def _create_legacy_tables(engine) -> None:
    """按当前模型减去本次迁移新增列，重建迁移前的核验表结构。"""
    metadata = sa.MetaData()
    for model, dropped in ((VerifyJobModel, JOB_COLUMNS), (VerifyRowModel, set()), (VerifyDecisionModel, DECISION_COLUMNS)):
        columns = [column.copy() for column in model.__table__.columns if column.name not in dropped]
        sa.Table(model.__tablename__, metadata, *columns)
    metadata.create_all(engine)


@pytest.fixture
def previous_revision_db(test_client, tmp_path):
    """克隆已初始化库，回退到本次迁移之前的结构与版本标记，再写入旧版数据。

    测试库结构来自模型 create_all 且版本已被 stamp 到 head，因此需先回退本次增量，
    才能让迁移的 upgrade/downgrade 真实执行。
    """
    db_path = _clone(tmp_path, "verify-migration.db")
    config = _config()
    engine = sa.create_engine(f"sqlite:///{db_path}")
    with engine.begin() as conn:
        for table in ("verify_evaluation", "verify_usage", "verify_budget", "verify_decision", "verify_row", "verify_job"):
            conn.execute(sa.text(f'DROP TABLE IF EXISTS "{table}"'))
        conn.execute(sa.text("DELETE FROM sys_menu WHERE uuid LIKE 'verify-runs-%'"))
        conn.execute(sa.text("UPDATE alembic_version SET version_num = :revision"), {"revision": PREVIOUS_REVISION})
    _create_legacy_tables(engine)
    with engine.begin() as conn:
        job_id = _insert_minimal(conn, "verify_job", {"name": "legacy-job", "status": "DONE", "total_rows": 3, "created_id": 1})
        row_id = _insert_minimal(conn, "verify_row", {"job_id": job_id, "row_no": 1, "raw_name": "Legacy Co", "status": "DONE"})
        _insert_minimal(conn, "verify_decision", {"row_id": row_id, "from_verdict": "AUTO", "to_verdict": "MULTI", "operator_id": 1, "reason": "legacy"})
        _insert_minimal(conn, "sys_menu", {"uuid": "verify-menu-list", "name": "名单核验", "title": "名单核验", "type": 2})
    engine.dispose()
    return config, db_path


def test_migration_chain_has_single_head() -> None:
    """迁移链保持单一 head。"""
    heads = ScriptDirectory.from_config(_config()).get_heads()
    assert list(heads) == [HEAD_REVISION]


def test_upgrade_adds_columns_constraints_tables_and_permissions(previous_revision_db) -> None:
    """升级后新增列、唯一约束、三张新表与六个按钮权限。"""
    config, db_path = previous_revision_db
    command.upgrade(config, HEAD_REVISION)

    engine = sa.create_engine(f"sqlite:///{db_path}")
    try:
        tables = set(sa.inspect(engine).get_table_names())
        assert NEW_TABLES <= tables
        assert JOB_COLUMNS <= _columns(engine, "verify_job")
        assert DECISION_COLUMNS <= _columns(engine, "verify_decision")
        assert {("dedupe_key",), ("active_owner",)} <= _unique_indexes(engine, "verify_job")
        with engine.connect() as conn:
            rows = conn.execute(sa.text("SELECT uuid, permission, type FROM sys_menu WHERE uuid LIKE 'verify-runs-%'")).mappings().all()
        assert {row["permission"] for row in rows} == PERMISSIONS
        assert all(row["type"] == 3 for row in rows)
    finally:
        engine.dispose()


def test_upgrade_preserves_legacy_rows(previous_revision_db) -> None:
    """升级不删除或改写既有作业、行与改判记录。"""
    config, db_path = previous_revision_db
    command.upgrade(config, HEAD_REVISION)

    engine = sa.create_engine(f"sqlite:///{db_path}")
    try:
        with engine.connect() as conn:
            job = conn.execute(sa.text("SELECT name, status, total_rows FROM verify_job WHERE name = 'legacy-job'")).mappings().one()
            row = conn.execute(sa.text("SELECT raw_name, status FROM verify_row WHERE raw_name = 'Legacy Co'")).mappings().one()
            decision = conn.execute(sa.text("SELECT from_verdict, to_verdict, reason FROM verify_decision WHERE reason = 'legacy'")).mappings().one()
            assert conn.execute(sa.text("SELECT COUNT(*) FROM sys_menu WHERE uuid = 'verify-menu-list'")).scalar_one() == 1
        assert (job["name"], job["status"], job["total_rows"]) == ("legacy-job", "DONE", 3)
        assert (row["raw_name"], row["status"]) == ("Legacy Co", "DONE")
        assert (decision["from_verdict"], decision["to_verdict"], decision["reason"]) == ("AUTO", "MULTI", "legacy")
    finally:
        engine.dispose()


def test_downgrade_removes_increments_and_keeps_legacy_rows(previous_revision_db) -> None:
    """降级移除本次增量与按钮权限，旧数据仍然保留。"""
    config, db_path = previous_revision_db
    command.upgrade(config, HEAD_REVISION)
    command.downgrade(config, PREVIOUS_REVISION)

    engine = sa.create_engine(f"sqlite:///{db_path}")
    try:
        tables = set(sa.inspect(engine).get_table_names())
        assert not NEW_TABLES & tables
        assert not JOB_COLUMNS & _columns(engine, "verify_job")
        assert not DECISION_COLUMNS & _columns(engine, "verify_decision")
        assert not {("dedupe_key",), ("active_owner",)} & _unique_indexes(engine, "verify_job")
        with engine.connect() as conn:
            assert conn.execute(sa.text("SELECT COUNT(*) FROM verify_job WHERE name = 'legacy-job'")).scalar_one() == 1
            assert conn.execute(sa.text("SELECT COUNT(*) FROM verify_decision WHERE reason = 'legacy'")).scalar_one() == 1
            assert conn.execute(sa.text("SELECT COUNT(*) FROM sys_menu WHERE uuid LIKE 'verify-runs-%'")).scalar_one() == 0
            assert conn.execute(sa.text("SELECT COUNT(*) FROM sys_menu WHERE uuid = 'verify-menu-list'")).scalar_one() == 1
    finally:
        engine.dispose()


def test_autogenerate_reports_no_model_drift(head_db) -> None:
    """升级到 head 后模型与库结构一致，不应再生成迁移文件。"""
    config, _db_path = head_db
    before = {path.name for path in ALEMBIC_VERSION_DIR.glob("*.py")}
    command.revision(config, autogenerate=True, message="drift-check")
    after = {path.name for path in ALEMBIC_VERSION_DIR.glob("*.py")}
    assert after == before
