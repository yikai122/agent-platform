"""verify_job：名单核验作业表（M2 第一张表）

Revision ID: b8c9d0e1f2a3
Revises: e7f8a9b0c1d2
Create Date: 2026-12-01 17:00:00

先建一张表验证「模型 → 迁移 → 代码生成器读取」链路，其余三张表后续按需追加。
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "b8c9d0e1f2a3"
down_revision: str | None = "e7f8a9b0c1d2"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "verify_job",
        sa.Column("id", sa.Integer(), autoincrement=True, primary_key=True, comment="主键ID"),
        sa.Column("uuid", sa.String(64), nullable=False, comment="UUID全局唯一标识"),
        sa.Column("is_deleted", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("created_time", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_time", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("deleted_time", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_id", sa.Integer(), nullable=True, comment="创建人ID"),
        sa.Column("updated_id", sa.Integer(), nullable=True, comment="更新人ID"),
        sa.Column("deleted_id", sa.Integer(), nullable=True, comment="删除人ID"),
        sa.Column("name", sa.String(255), nullable=False, comment="作业名称"),
        sa.Column("status", sa.String(20), nullable=False, server_default="PENDING", comment="作业状态"),
        sa.Column("total_rows", sa.Integer(), nullable=False, server_default="0", comment="导入总行数"),
        sa.Column("data_date", sa.Date(), nullable=True, comment="数据日期"),
        sa.Column("rule_version", sa.String(20), nullable=False, server_default="r1", comment="规则版本"),
        sa.Column("run_mode", sa.String(10), nullable=False, server_default="fresh", comment="运行模式"),
        sa.Column("replay_of", sa.Integer(), nullable=True, comment="重跑来源作业ID"),
        sa.Column("cancel_requested", sa.Boolean(), nullable=False, server_default=sa.false(), comment="是否已请求取消"),
        sa.Column("model_calls", sa.Integer(), nullable=False, server_default="0", comment="模型调用次数"),
        sa.Column("elapsed_ms", sa.Integer(), nullable=False, server_default="0", comment="作业耗时(毫秒)"),
        sa.Column("finished_at", sa.DateTime(timezone=True), nullable=True, comment="完成时间"),
        comment="名单核验作业表",
    )
    op.create_index("ix_verify_job_uuid", "verify_job", ["uuid"], unique=True)
    op.create_index("ix_verify_job_is_deleted", "verify_job", ["is_deleted"])
    op.create_index("ix_verify_job_created_time", "verify_job", ["created_time"])
    op.create_index("ix_verify_job_created_id", "verify_job", ["created_id"])
    op.create_index("ix_verify_job_updated_id", "verify_job", ["updated_id"])
    op.create_index("ix_verify_job_deleted_id", "verify_job", ["deleted_id"])
    op.create_index("ix_verify_job_status_deleted", "verify_job", ["status", "is_deleted"])
    op.create_index("ix_verify_job_created_deleted", "verify_job", ["created_time", "is_deleted"])


def downgrade() -> None:
    op.drop_index("ix_verify_job_created_deleted", table_name="verify_job")
    op.drop_index("ix_verify_job_status_deleted", table_name="verify_job")
    op.drop_index("ix_verify_job_deleted_id", table_name="verify_job")
    op.drop_index("ix_verify_job_updated_id", table_name="verify_job")
    op.drop_index("ix_verify_job_created_id", table_name="verify_job")
    op.drop_index("ix_verify_job_created_time", table_name="verify_job")
    op.drop_index("ix_verify_job_is_deleted", table_name="verify_job")
    op.drop_index("ix_verify_job_uuid", table_name="verify_job")
    op.drop_table("verify_job")
