"""add verify job snapshot fields

Revision ID: f3a4b5c6d7e8
Revises: b7cdcf8a4447
Create Date: 2026-12-02 22:00:00

"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "f3a4b5c6d7e8"
down_revision: str | None = "b7cdcf8a4447"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    with op.batch_alter_table("verify_job", schema=None) as batch_op:
        batch_op.add_column(sa.Column("agent_version", sa.String(length=20), nullable=True, comment="Agent 版本"))
        batch_op.add_column(sa.Column("prompt_version", sa.String(length=20), nullable=True, comment="Prompt 版本"))
        batch_op.add_column(sa.Column("prompt_hash", sa.String(length=64), nullable=True, comment="Prompt 哈希"))
        batch_op.add_column(sa.Column("index_version", sa.String(length=32), nullable=True, comment="索引版本"))
        batch_op.add_column(sa.Column("embedding_version", sa.String(length=32), nullable=True, comment="嵌入模型版本"))
        batch_op.add_column(sa.Column("trace_schema_version", sa.String(length=20), nullable=True, comment="Trace schema 版本"))
        batch_op.add_column(sa.Column("tool_calls", sa.Integer(), nullable=False, server_default=sa.text("0"), comment="工具调用次数"))
        batch_op.add_column(sa.Column("embedding_calls", sa.Integer(), nullable=False, server_default=sa.text("0"), comment="嵌入调用次数"))
        batch_op.add_column(sa.Column("prompt_tokens", sa.Integer(), nullable=False, server_default=sa.text("0"), comment="输入 token 数"))
        batch_op.add_column(sa.Column("completion_tokens", sa.Integer(), nullable=False, server_default=sa.text("0"), comment="输出 token 数"))


def downgrade() -> None:
    with op.batch_alter_table("verify_job", schema=None) as batch_op:
        batch_op.drop_column("completion_tokens")
        batch_op.drop_column("prompt_tokens")
        batch_op.drop_column("embedding_calls")
        batch_op.drop_column("tool_calls")
        batch_op.drop_column("trace_schema_version")
        batch_op.drop_column("embedding_version")
        batch_op.drop_column("index_version")
        batch_op.drop_column("prompt_hash")
        batch_op.drop_column("prompt_version")
        batch_op.drop_column("agent_version")
