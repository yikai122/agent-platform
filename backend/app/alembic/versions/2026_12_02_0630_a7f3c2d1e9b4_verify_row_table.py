"""verify_row：名单核验行结果表（M3 导入落库）

Revision ID: a7f3c2d1e9b4
Revises: 9a2660903878
Create Date: 2026-12-02 06:30:00
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

from app.core.base_model import JSONType

# revision identifiers, used by Alembic.
revision: str = "a7f3c2d1e9b4"
down_revision: str | None = "9a2660903878"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "verify_row",
        sa.Column("id", sa.Integer(), autoincrement=True, primary_key=True, comment="主键ID"),
        sa.Column("uuid", sa.String(64), nullable=False, comment="UUID全局唯一标识"),
        sa.Column("is_deleted", sa.Boolean(), nullable=False, comment="是否已删除(0:未删除 1:已删除)"),
        sa.Column("created_time", sa.DateTime(timezone=True), nullable=False, comment="创建时间"),
        sa.Column("updated_time", sa.DateTime(timezone=True), nullable=False, comment="更新时间"),
        sa.Column("deleted_time", sa.DateTime(timezone=True), nullable=True, comment="删除时间"),
        sa.Column("job_id", sa.Integer(), nullable=False, comment="所属作业ID"),
        sa.Column("row_no", sa.Integer(), nullable=False, comment="源文件行号（表头为第1行）"),
        sa.Column("raw_name", sa.String(255), nullable=False, comment="原始公司名（脏行为空串）"),
        sa.Column("raw_country", sa.String(10), nullable=True, comment="原始国家/辖区"),
        sa.Column("verdict", sa.String(10), nullable=True, comment="三档结论 AUTO/MULTI/UNABLE"),
        sa.Column("reason_code", sa.String(32), nullable=True, comment="降级/原因码"),
        sa.Column("lei", sa.String(20), nullable=True, comment="匹配到的LEI"),
        sa.Column("matched_name", sa.String(255), nullable=True, comment="匹配到的名称"),
        sa.Column("matched_jurisdiction", sa.String(10), nullable=True, comment="匹配到的辖区"),
        sa.Column("score", sa.Float(), nullable=True, comment="最高候选相似度"),
        sa.Column("evidence", JSONType, nullable=True, comment="判定依据"),
        sa.Column("decided_at", sa.DateTime(timezone=True), nullable=True, comment="判定时间"),
        comment="名单核验行结果表",
    )
    op.create_index("ix_verify_row_id", "verify_row", ["id"], unique=False)
    op.create_index("ix_verify_row_uuid", "verify_row", ["uuid"], unique=True)
    op.create_index("ix_verify_row_is_deleted", "verify_row", ["is_deleted"], unique=False)
    op.create_index("ix_verify_row_created_time", "verify_row", ["created_time"], unique=False)
    op.create_index("ix_verify_row_job_id", "verify_row", ["job_id"], unique=False)
    op.create_index("ix_verify_row_job_row_no", "verify_row", ["job_id", "row_no"], unique=False)
    op.create_index("ix_verify_row_job_verdict", "verify_row", ["job_id", "verdict"], unique=False)
    op.create_index("ix_verify_row_created_deleted", "verify_row", ["created_time", "is_deleted"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_verify_row_created_deleted", table_name="verify_row")
    op.drop_index("ix_verify_row_job_verdict", table_name="verify_row")
    op.drop_index("ix_verify_row_job_row_no", table_name="verify_row")
    op.drop_index("ix_verify_row_job_id", table_name="verify_row")
    op.drop_index("ix_verify_row_created_time", table_name="verify_row")
    op.drop_index("ix_verify_row_is_deleted", table_name="verify_row")
    op.drop_index("ix_verify_row_uuid", table_name="verify_row")
    op.drop_index("ix_verify_row_id", table_name="verify_row")
    op.drop_table("verify_row")
