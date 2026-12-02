"""verify_trace：去掉非模型来源的列 server_default（M3）

Revision ID: f7d72b4a28c3
Revises: b2e4d6f8a1c3
Create Date: 2026-12-02 06:22:55.788874

建表脚本里的 iteration / verdict_attempt / elapsed_ms 带了 server_default，
而 ORM 模型只有 Python 侧 default；本迁移把库结构收敛到模型定义，避免 autogenerate 反复漂移。
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "f7d72b4a28c3"
down_revision: str | None = "b2e4d6f8a1c3"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    with op.batch_alter_table("verify_trace", schema=None) as batch_op:
        batch_op.alter_column(
            "iteration",
            existing_type=sa.INTEGER(),
            server_default=None,
            existing_comment="EXPAND 轮次",
            existing_nullable=False,
        )
        batch_op.alter_column(
            "verdict_attempt",
            existing_type=sa.BOOLEAN(),
            server_default=None,
            existing_comment="模型是否尝试越权给出结论",
            existing_nullable=False,
        )
        batch_op.alter_column(
            "elapsed_ms",
            existing_type=sa.INTEGER(),
            server_default=None,
            existing_comment="步骤耗时(毫秒)",
            existing_nullable=False,
        )


def downgrade() -> None:
    with op.batch_alter_table("verify_trace", schema=None) as batch_op:
        batch_op.alter_column(
            "elapsed_ms",
            existing_type=sa.INTEGER(),
            server_default=sa.text("0"),
            existing_comment="步骤耗时(毫秒)",
            existing_nullable=False,
        )
        batch_op.alter_column(
            "verdict_attempt",
            existing_type=sa.BOOLEAN(),
            server_default=sa.text("false"),
            existing_comment="模型是否尝试越权给出结论",
            existing_nullable=False,
        )
        batch_op.alter_column(
            "iteration",
            existing_type=sa.INTEGER(),
            server_default=sa.text("1"),
            existing_comment="EXPAND 轮次",
            existing_nullable=False,
        )
