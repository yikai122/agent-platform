"""单条核验运行、调用账本与评测（仅增量，保留历史记录）。

Revision ID: b2d3f4a5c6e7
Revises: a1c2e3f4b5d6
"""

from datetime import UTC, datetime

import sqlalchemy as sa
from alembic import context, op
from sqlalchemy.dialects.postgresql import JSONB

revision = "b2d3f4a5c6e7"
down_revision = "a1c2e3f4b5d6"
branch_labels = None
depends_on = None
JSON_TYPE = JSONB().with_variant(sa.JSON(), "sqlite", "mysql")
JOB_COLUMNS = (
    ("contract_version", sa.String(16)), ("input_data", JSON_TYPE),
    ("result_data", JSON_TYPE), ("usage_data", JSON_TYPE),
    ("trace_uuid", sa.String(64)), ("fingerprint", sa.String(64)),
    ("dedupe_key", sa.String(64)), ("active_owner", sa.Integer()),
    ("lease_token", sa.String(64)), ("lease_expires_at", sa.DateTime(timezone=True)),
    ("error_code", sa.String(32)), ("review_revision", sa.Integer()),
)
PERMISSIONS = {
    "job:create": "创建核验", "trace:query": "查看核验轨迹", "trace:replay": "静态回放",
    "decision:create": "人工改判", "decision:query": "查看改判", "evaluation:query": "查看评测",
}


def _create_table(name, *columns, constraints=()):
    op.create_table(
        name,
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("uuid", sa.String(64), nullable=False),
        sa.Column("is_deleted", sa.Boolean(), nullable=False),
        sa.Column("created_time", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_time", sa.DateTime(timezone=True), nullable=False),
        sa.Column("deleted_time", sa.DateTime(timezone=True), nullable=True),
        sa.Column("status", sa.String(16), nullable=False),
        *columns, *constraints,
    )
    for field in ("id", "uuid", "is_deleted", "created_time"):
        op.create_index(f"ix_{name}_{field}", name, [field], unique=field == "uuid")
    op.create_index(f"ix_{name}_status_deleted", name, ["status", "is_deleted"])
    op.create_index(f"ix_{name}_created_deleted", name, ["created_time", "is_deleted"])


def upgrade():
    for name, kind in JOB_COLUMNS:
        op.add_column("verify_job", sa.Column(name, kind, nullable=True))
    # 并发唯一性用唯一索引实现：SQLite 下 Alembic batch 无法按名移除命名唯一约束，会使降级失败。
    op.create_index("uq_verify_job_dedupe_key", "verify_job", ["dedupe_key"], unique=True)
    op.create_index("uq_verify_job_active_owner", "verify_job", ["active_owner"], unique=True)
    op.add_column("verify_decision", sa.Column("evidence_refs", JSON_TYPE, nullable=True))
    op.add_column("verify_decision", sa.Column("matched_lei", sa.String(20), nullable=True))
    _create_table(
        "verify_budget",
        sa.Column("scope_key", sa.String(128), nullable=False),
        sa.Column("spent_micros", sa.BigInteger(), nullable=False),
        sa.Column("reserved_micros", sa.BigInteger(), nullable=False),
        sa.Column("request_count", sa.Integer(), nullable=False),
        constraints=(sa.UniqueConstraint("scope_key"),),
    )
    _create_table(
        "verify_usage",
        sa.Column("job_id", sa.Integer(), nullable=False),
        sa.Column("scope_key", sa.String(128), nullable=False),
        sa.Column("model", sa.String(128), nullable=False),
        sa.Column("reserved_micros", sa.BigInteger(), nullable=False),
        sa.Column("cost_micros", sa.BigInteger(), nullable=True),
        sa.Column("input_tokens", sa.Integer(), nullable=True),
        sa.Column("output_tokens", sa.Integer(), nullable=True),
        sa.Column("error_code", sa.String(32), nullable=True),
    )
    op.create_index("ix_verify_usage_job_id", "verify_usage", ["job_id"])
    _create_table(
        "verify_evaluation",
        sa.Column("created_id", sa.Integer(), nullable=False),
        sa.Column("version", sa.String(64), nullable=False),
        sa.Column("is_public", sa.Boolean(), nullable=False),
        sa.Column("report", JSON_TYPE, nullable=False),
    )
    if context.is_offline_mode():
        return
    bind = op.get_bind()
    menu = sa.Table("sys_menu", sa.MetaData(), autoload_with=bind)
    parent = bind.execute(sa.select(menu).where(menu.c.uuid == "verify-menu-list")).mappings().first()
    if parent is None:
        return
    now = datetime.now(UTC)
    for index, (permission, title) in enumerate(PERMISSIONS.items()):
        key = "verify-runs-" + permission.replace(":", "-")
        if bind.execute(sa.select(menu.c.id).where(menu.c.uuid == key)).first():
            continue
        values = dict(parent)
        values.pop("id")
        values.update(
            uuid=key, name=title, title=title, description=title, type=3, parent_id=parent["id"],
            permission=f"module_verify:{permission}", route_name=None, route_path=None,
            component_path=None, redirect=None, order=index, hidden=True,
            keep_alive=False, always_show=False, created_time=now, updated_time=now,
        )
        bind.execute(menu.insert().values(**values))


def downgrade():
    # 有真实运行数据时需先备份；本方法只在隔离迁移验收中自动执行。
    if not context.is_offline_mode():
        bind = op.get_bind()
        menu = sa.Table("sys_menu", sa.MetaData(), autoload_with=bind)
        roles = sa.Table("sys_role_menus", sa.MetaData(), autoload_with=bind)
        keys = ["verify-runs-" + permission.replace(":", "-") for permission in PERMISSIONS]
        ids = [row[0] for row in bind.execute(sa.select(menu.c.id).where(menu.c.uuid.in_(keys)))]
        if ids:
            bind.execute(roles.delete().where(roles.c.menu_id.in_(ids)))
            bind.execute(menu.delete().where(menu.c.id.in_(ids)))
    for name in ("verify_evaluation", "verify_usage", "verify_budget"):
        op.drop_table(name)
    with op.batch_alter_table("verify_decision") as batch:
        batch.drop_column("matched_lei")
        batch.drop_column("evidence_refs")
    op.drop_index("uq_verify_job_dedupe_key", table_name="verify_job")
    op.drop_index("uq_verify_job_active_owner", table_name="verify_job")
    with op.batch_alter_table("verify_job") as batch:
        for name, _ in reversed(JOB_COLUMNS):
            batch.drop_column(name)
