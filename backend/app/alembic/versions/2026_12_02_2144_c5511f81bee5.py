"""remove verify job counter server defaults

Revision ID: c5511f81bee5
Revises: f3a4b5c6d7e8
Create Date: 2026-12-02 21:44:52.536159

"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "c5511f81bee5"
down_revision: str | None = "f3a4b5c6d7e8"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    with op.batch_alter_table("verify_job", schema=None) as batch_op:
        batch_op.alter_column(
            "tool_calls",
            existing_type=sa.INTEGER(),
            server_default=None,
            existing_comment="工具调用次数",
            existing_nullable=False,
        )
        batch_op.alter_column(
            "embedding_calls",
            existing_type=sa.INTEGER(),
            server_default=None,
            existing_comment="嵌入调用次数",
            existing_nullable=False,
        )
        batch_op.alter_column(
            "prompt_tokens",
            existing_type=sa.INTEGER(),
            server_default=None,
            existing_comment="输入 token 数",
            existing_nullable=False,
        )
        batch_op.alter_column(
            "completion_tokens",
            existing_type=sa.INTEGER(),
            server_default=None,
            existing_comment="输出 token 数",
            existing_nullable=False,
        )


def downgrade() -> None:
    with op.batch_alter_table("verify_job", schema=None) as batch_op:
        batch_op.alter_column(
            "completion_tokens",
            existing_type=sa.INTEGER(),
            server_default=sa.text("0"),
            existing_comment="输出 token 数",
            existing_nullable=False,
        )
        batch_op.alter_column(
            "prompt_tokens",
            existing_type=sa.INTEGER(),
            server_default=sa.text("0"),
            existing_comment="输入 token 数",
            existing_nullable=False,
        )
        batch_op.alter_column(
            "embedding_calls",
            existing_type=sa.INTEGER(),
            server_default=sa.text("0"),
            existing_comment="嵌入调用次数",
            existing_nullable=False,
        )
        batch_op.alter_column(
            "tool_calls",
            existing_type=sa.INTEGER(),
            server_default=sa.text("0"),
            existing_comment="工具调用次数",
            existing_nullable=False,
        )
