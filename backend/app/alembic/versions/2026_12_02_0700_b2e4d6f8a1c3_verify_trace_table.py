"""verify_trace：单行判定 trace 表（M3/M4）

Revision ID: b2e4d6f8a1c3
Revises: a7f3c2d1e9b4
Create Date: 2026-12-02 07:00:00
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

from app.core.base_model import JSONType

# revision identifiers, used by Alembic.
revision: str = "b2e4d6f8a1c3"
down_revision: str | None = "a7f3c2d1e9b4"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "verify_trace",
        sa.Column("id", sa.Integer(), autoincrement=True, primary_key=True, comment="主键ID"),
        sa.Column("uuid", sa.String(64), nullable=False, comment="UUID全局唯一标识"),
        sa.Column("is_deleted", sa.Boolean(), nullable=False, comment="是否已删除(0:未删除 1:已删除)"),
        sa.Column("created_time", sa.DateTime(timezone=True), nullable=False, comment="创建时间"),
        sa.Column("updated_time", sa.DateTime(timezone=True), nullable=False, comment="更新时间"),
        sa.Column("deleted_time", sa.DateTime(timezone=True), nullable=True, comment="删除时间"),
        sa.Column("row_id", sa.Integer(), nullable=False, comment="行结果ID"),
        sa.Column("step_no", sa.Integer(), nullable=False, comment="步序号（行内单调递增）"),
        sa.Column("iteration", sa.Integer(), nullable=False, server_default="1", comment="EXPAND 轮次"),
        sa.Column("decided_by", sa.String(10), nullable=False, comment="决策来源 rule/model"),
        sa.Column("tool", sa.String(50), nullable=True, comment="工具名（模型步）"),
        sa.Column("input", JSONType, nullable=True, comment="步骤输入"),
        sa.Column("output", JSONType, nullable=True, comment="步骤输出"),
        sa.Column("decision", JSONType, nullable=True, comment="判定/模型原始返回"),
        sa.Column("verdict_attempt", sa.Boolean(), nullable=False, server_default=sa.false(), comment="模型是否尝试越权给出结论"),
        sa.Column("elapsed_ms", sa.Integer(), nullable=False, server_default="0", comment="步骤耗时(毫秒)"),
        comment="名单核验单行判定trace表",
    )
    op.create_index("ix_verify_trace_id", "verify_trace", ["id"], unique=False)
    op.create_index("ix_verify_trace_uuid", "verify_trace", ["uuid"], unique=True)
    op.create_index("ix_verify_trace_is_deleted", "verify_trace", ["is_deleted"], unique=False)
    op.create_index("ix_verify_trace_created_time", "verify_trace", ["created_time"], unique=False)
    op.create_index("ix_verify_trace_row_id", "verify_trace", ["row_id"], unique=False)
    op.create_index("ix_verify_trace_row_step", "verify_trace", ["row_id", "step_no"], unique=False)
    op.create_index("ix_verify_trace_created_deleted", "verify_trace", ["created_time", "is_deleted"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_verify_trace_created_deleted", table_name="verify_trace")
    op.drop_index("ix_verify_trace_row_step", table_name="verify_trace")
    op.drop_index("ix_verify_trace_row_id", table_name="verify_trace")
    op.drop_index("ix_verify_trace_created_time", table_name="verify_trace")
    op.drop_index("ix_verify_trace_is_deleted", table_name="verify_trace")
    op.drop_index("ix_verify_trace_uuid", table_name="verify_trace")
    op.drop_index("ix_verify_trace_id", table_name="verify_trace")
    op.drop_table("verify_trace")
