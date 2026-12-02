"""名单核验 ORM 模型（M2/M3）。

已建：``verify_job``（作业）、``verify_row``（行结果，导入阶段落库）、
``verify_trace``（单行判定 trace）。``verify_decision`` 等其余表在契约对齐阶段补。
字段定义见 docs/design/LLD.md §4。

主键沿用底座 ``ModelMixin`` 的自增 ``id``，对外标识用 ``uuid`` 列；
模型无需手动注册，``app/utils/import_util.py`` 会自动收集本文件。
"""

from datetime import date, datetime

from sqlalchemy import Boolean, Date, DateTime, Float, Index, Integer, String, false
from sqlalchemy.orm import Mapped, mapped_column

from app.core.base_model import JSONType, ModelMixin, UserMixin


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


class VerifyRowModel(ModelMixin):
    """名单核验行结果。

    导入阶段即落库，保证作业的 total_rows 与行数据来源一致；
    判定字段（verdict/reason_code/lei/...）由 M4 的 DECIDE 节点回填，
    导入期发现的脏行（缺公司名）直接标记为 UNABLE + INPUT_NAME_MISSING。
    """

    __tablename__ = "verify_row"
    __table_args__ = (
        Index("ix_verify_row_job_row_no", "job_id", "row_no"),
        Index("ix_verify_row_job_verdict", "job_id", "verdict"),
        Index("ix_verify_row_created_deleted", "created_time", "is_deleted"),
        {"comment": "名单核验行结果表"},
    )

    job_id: Mapped[int] = mapped_column(Integer, nullable=False, index=True, comment="所属作业ID")
    row_no: Mapped[int] = mapped_column(Integer, nullable=False, comment="源文件行号（表头为第1行）")
    raw_name: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        default="",
        comment="原始公司名（脏行为空串）",
    )
    raw_country: Mapped[str | None] = mapped_column(String(10), nullable=True, comment="原始国家/辖区")
    verdict: Mapped[str | None] = mapped_column(String(10), nullable=True, comment="三档结论 AUTO/MULTI/UNABLE")
    reason_code: Mapped[str | None] = mapped_column(String(32), nullable=True, comment="降级/原因码")
    lei: Mapped[str | None] = mapped_column(String(20), nullable=True, comment="匹配到的LEI")
    matched_name: Mapped[str | None] = mapped_column(String(255), nullable=True, comment="匹配到的名称")
    matched_jurisdiction: Mapped[str | None] = mapped_column(String(10), nullable=True, comment="匹配到的辖区")
    score: Mapped[float | None] = mapped_column(Float, nullable=True, comment="最高候选相似度")
    evidence: Mapped[dict | None] = mapped_column(JSONType, nullable=True, comment="判定依据")
    decided_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True, comment="判定时间")


class VerifyTraceModel(ModelMixin):
    """单行判定 trace（replay 的唯一真源）。

    规则版执行器每行写 1 步（``decided_by='rule'``）；
    M4 接入 EXPAND 环后，模型步会以 ``decided_by='model'`` 追加，
    ``decision`` 保存模型原始返回（含被拦截的越权尝试）。
    """

    __tablename__ = "verify_trace"
    __table_args__ = (
        Index("ix_verify_trace_row_step", "row_id", "step_no"),
        Index("ix_verify_trace_created_deleted", "created_time", "is_deleted"),
        {"comment": "名单核验单行判定trace表"},
    )

    row_id: Mapped[int] = mapped_column(Integer, nullable=False, index=True, comment="行结果ID")
    step_no: Mapped[int] = mapped_column(Integer, nullable=False, comment="步序号（行内单调递增）")
    iteration: Mapped[int] = mapped_column(Integer, nullable=False, default=1, comment="EXPAND 轮次")
    decided_by: Mapped[str] = mapped_column(String(10), nullable=False, comment="决策来源 rule/model")
    tool: Mapped[str | None] = mapped_column(String(50), nullable=True, comment="工具名（模型步）")
    input: Mapped[dict | None] = mapped_column(JSONType, nullable=True, comment="步骤输入")
    output: Mapped[dict | None] = mapped_column(JSONType, nullable=True, comment="步骤输出")
    decision: Mapped[dict | None] = mapped_column(JSONType, nullable=True, comment="判定/模型原始返回")
    verdict_attempt: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
        comment="模型是否尝试越权给出结论",
    )
    elapsed_ms: Mapped[int] = mapped_column(Integer, nullable=False, default=0, comment="步骤耗时(毫秒)")
