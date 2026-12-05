"""add verify dataset table

Revision ID: a1c2e3f4b5d6
Revises: c5511f81bee5
Create Date: 2026-12-03 09:00:00

数据清单：GLEIF 快照来源/版本/校验和/行数与辖区裁剪范围，供作业与导出回指。
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = "a1c2e3f4b5d6"
down_revision: str | None = "c5511f81bee5"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

JSON_TYPE = (
    postgresql.JSONB(astext_type=sa.Text())
    .with_variant(sa.JSON(), "mysql")
    .with_variant(sa.JSON(), "sqlite")
)


def upgrade() -> None:
    op.create_table(
        "verify_dataset",
        sa.Column("dataset_id", sa.String(length=64), nullable=False, comment="数据集ID"),
        sa.Column("name", sa.String(length=255), nullable=False, comment="数据集名称"),
        sa.Column("source", sa.String(length=32), nullable=False, comment="数据来源"),
        sa.Column("version", sa.String(length=64), nullable=False, comment="数据版本"),
        sa.Column("snapshot_path", sa.String(length=512), nullable=True, comment="快照路径"),
        sa.Column("checksum", sa.String(length=80), nullable=True, comment="快照校验和"),
        sa.Column("record_count", sa.Integer(), nullable=False, comment="快照记录数"),
        sa.Column("indexed_count", sa.Integer(), nullable=False, comment="入索引记录数"),
        sa.Column("jurisdictions", JSON_TYPE, nullable=True, comment="辖区裁剪范围"),
        sa.Column("truth_source", sa.String(length=255), nullable=True, comment="真值来源"),
        sa.Column("labeler", sa.String(length=64), nullable=True, comment="标注人"),
        sa.Column("reviewer", sa.String(length=64), nullable=True, comment="复核人"),
        sa.Column("license", sa.String(length=32), nullable=True, comment="数据许可"),
        sa.Column("status", sa.String(length=16), nullable=False, comment="状态"),
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False, comment="主键ID"),
        sa.Column("uuid", sa.String(length=64), nullable=False, comment="UUID全局唯一标识"),
        sa.Column("is_deleted", sa.Boolean(), nullable=False, comment="是否已删除(0:未删除 1:已删除)"),
        sa.Column("created_time", sa.DateTime(timezone=True), nullable=False, comment="创建时间"),
        sa.Column("updated_time", sa.DateTime(timezone=True), nullable=False, comment="更新时间"),
        sa.Column("deleted_time", sa.DateTime(timezone=True), nullable=True, comment="删除时间"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_verify_dataset")),
    )
    with op.batch_alter_table("verify_dataset", schema=None) as batch_op:
        batch_op.create_index("ix_verify_dataset_created_deleted", ["created_time", "is_deleted"], unique=False)
        batch_op.create_index(batch_op.f("ix_verify_dataset_created_time"), ["created_time"], unique=False)
        batch_op.create_index(batch_op.f("ix_verify_dataset_id"), ["id"], unique=False)
        batch_op.create_index(batch_op.f("ix_verify_dataset_is_deleted"), ["is_deleted"], unique=False)
        batch_op.create_index("ix_verify_dataset_status_deleted", ["status", "is_deleted"], unique=False)
        batch_op.create_index("uq_verify_dataset_dataset_id", ["dataset_id"], unique=True)
        batch_op.create_index(batch_op.f("ix_verify_dataset_uuid"), ["uuid"], unique=True)


def downgrade() -> None:
    with op.batch_alter_table("verify_dataset", schema=None) as batch_op:
        batch_op.drop_index(batch_op.f("ix_verify_dataset_uuid"))
        batch_op.drop_index("uq_verify_dataset_dataset_id")
        batch_op.drop_index("ix_verify_dataset_status_deleted")
        batch_op.drop_index(batch_op.f("ix_verify_dataset_is_deleted"))
        batch_op.drop_index(batch_op.f("ix_verify_dataset_id"))
        batch_op.drop_index(batch_op.f("ix_verify_dataset_created_time"))
        batch_op.drop_index("ix_verify_dataset_created_deleted")

    op.drop_table("verify_dataset")
