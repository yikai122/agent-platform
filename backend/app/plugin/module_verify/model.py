"""名单核验 ORM 模型（M2）。

首期：``verify_job``（作业）；后续补 ``verify_row`` / ``verify_trace`` / ``verify_decision``。
字段定义见 docs/design/LLD.md §10.3.2。

主键沿用底座 ``ModelMixin`` 的自增 ``id``，对外标识用 ``uuid`` 列；
模型无需手动注册，``app/utils/import_util.py`` 会自动收集本文件。
"""

from datetime import date, datetime

from sqlalchemy import Boolean, Date, DateTime, Index, Integer, String, false
from sqlalchemy.orm import Mapped, mapped_column

from app.core.base_model import ModelMixin, UserMixin


class VerifyJobModel(ModelMixin, UserMixin):
    """名单核验作业。"""

    __tablename__ = "verify_job"
    # 与 ModelMixin 默认索引保持一致，额外补表注释
    __table_args__ = (
        Index("ix_verify_job_status_deleted", "status", "is_deleted"),
        Index("ix_verify_job_created_deleted", "created_time", "is_deleted"),
        {"comment": "名单核验作业表"},
    )

    name: Mapped[str] = mapped_column(String(255), nullable=False, comment="作业名称")
    status: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default="PENDING",
        server_default="PENDING",
        comment="作业状态 PENDING/RUNNING/DONE/FAILED/CANCELLED",
    )
    total_rows: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
        server_default="0",
        comment="导入总行数",
    )
    data_date: Mapped[date | None] = mapped_column(Date, nullable=True, comment="数据日期")
    rule_version: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default="r1",
        server_default="r1",
        comment="规则版本",
    )
    run_mode: Mapped[str] = mapped_column(
        String(10),
        nullable=False,
        default="fresh",
        server_default="fresh",
        comment="运行模式 fresh/replay",
    )
    replay_of: Mapped[int | None] = mapped_column(Integer, nullable=True, comment="重跑来源作业ID")
    cancel_requested: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
        server_default=false(),
        comment="是否已请求取消",
    )
    model_calls: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
        server_default="0",
        comment="模型调用次数",
    )
    elapsed_ms: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
        server_default="0",
        comment="作业耗时(毫秒)",
    )
    finished_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        comment="完成时间",
    )
