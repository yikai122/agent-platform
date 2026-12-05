"""名单核验数据模型（M2 主链路）。

表结构与字段以 docs/design/01-domain-model.md §2 为准；公共字段（id/uuid/is_deleted/created_time 等）
由 ``ModelMixin`` 提供，这里只声明业务字段。
"""

from datetime import date, datetime
from typing import Any

from sqlalchemy import BigInteger, Boolean, Date, DateTime, Float, Index, Integer, String
from sqlalchemy.orm import Mapped, declared_attr, mapped_column

from app.core.base_model import JSONType, ModelMixin


class VerifyJobModel(ModelMixin):
    """核验作业。"""

    __tablename__ = "verify_job"

    name: Mapped[str] = mapped_column(String(255), nullable=False, comment="作业名称")
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="PENDING", comment="作业状态")
    total_rows: Mapped[int] = mapped_column(Integer, nullable=False, default=0, comment="导入总行数")
    data_source: Mapped[str | None] = mapped_column(String(32), nullable=True, comment="数据来源")
    data_date: Mapped[date | None] = mapped_column(Date, nullable=True, comment="数据日期")
    data_version: Mapped[str | None] = mapped_column(String(32), nullable=True, comment="数据版本")
    dataset_version: Mapped[str | None] = mapped_column(String(32), nullable=True, comment="数据集版本")
    rule_version: Mapped[str | None] = mapped_column(String(20), nullable=True, comment="规则版本")
    agent_version: Mapped[str | None] = mapped_column(String(20), nullable=True, comment="Agent 版本")
    prompt_version: Mapped[str | None] = mapped_column(String(20), nullable=True, comment="Prompt 版本")
    prompt_hash: Mapped[str | None] = mapped_column(String(64), nullable=True, comment="Prompt 哈希")
    model_version: Mapped[str | None] = mapped_column(String(64), nullable=True, comment="模型版本")
    tool_versions: Mapped[dict[str, Any] | None] = mapped_column(JSONType, nullable=True, comment="工具版本快照")
    index_version: Mapped[str | None] = mapped_column(String(32), nullable=True, comment="索引版本")
    embedding_version: Mapped[str | None] = mapped_column(String(32), nullable=True, comment="嵌入模型版本")
    trace_schema_version: Mapped[str | None] = mapped_column(String(20), nullable=True, comment="Trace schema 版本")
    config_snapshot: Mapped[dict[str, Any] | None] = mapped_column(JSONType, nullable=True, comment="配置快照")
    run_mode: Mapped[str] = mapped_column(String(10), nullable=False, default="fresh", comment="运行模式")
    replay_of: Mapped[int | None] = mapped_column(Integer, nullable=True, comment="重放来源作业ID")
    retry_of: Mapped[int | None] = mapped_column(Integer, nullable=True, comment="重试来源作业ID")
    cancel_requested: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, comment="是否已请求取消")
    model_calls: Mapped[int] = mapped_column(Integer, nullable=False, default=0, comment="模型调用次数")
    tool_calls: Mapped[int] = mapped_column(Integer, nullable=False, default=0, comment="工具调用次数")
    embedding_calls: Mapped[int] = mapped_column(Integer, nullable=False, default=0, comment="嵌入调用次数")
    prompt_tokens: Mapped[int] = mapped_column(Integer, nullable=False, default=0, comment="输入 token 数")
    completion_tokens: Mapped[int] = mapped_column(Integer, nullable=False, default=0, comment="输出 token 数")
    total_tokens: Mapped[int] = mapped_column(Integer, nullable=False, default=0, comment="token 总数")
    estimated_cost: Mapped[float] = mapped_column(Float, nullable=False, default=0.0, comment="预估成本")
    elapsed_ms: Mapped[int] = mapped_column(Integer, nullable=False, default=0, comment="作业耗时(毫秒)")
    created_id: Mapped[int | None] = mapped_column(Integer, nullable=True, comment="创建人ID")
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True, comment="完成时间")
    contract_version: Mapped[str | None] = mapped_column(String(16), nullable=True, comment="运行契约版本，旧记录为空")
    input_data: Mapped[dict[str, Any] | None] = mapped_column(JSONType, nullable=True, comment="单条规范输入")
    result_data: Mapped[dict[str, Any] | None] = mapped_column(JSONType, nullable=True, comment="运行结果与完整证据")
    usage_data: Mapped[dict[str, Any] | None] = mapped_column(JSONType, nullable=True, comment="用量与未知状态")
    trace_uuid: Mapped[str | None] = mapped_column(String(64), nullable=True, comment="运行Trace标识")
    fingerprint: Mapped[str | None] = mapped_column(String(64), nullable=True, comment="不可变请求指纹")
    dedupe_key: Mapped[str | None] = mapped_column(String(64), nullable=True, unique=True, comment="活动及成功作业幂等键")
    active_owner: Mapped[int | None] = mapped_column(Integer, nullable=True, unique=True, comment="用户活动作业互斥位")
    lease_token: Mapped[str | None] = mapped_column(String(64), nullable=True, comment="领取令牌")
    lease_expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True, comment="租约截止时间")
    error_code: Mapped[str | None] = mapped_column(String(32), nullable=True, comment="执行失败码")
    review_revision: Mapped[int | None] = mapped_column(Integer, nullable=True, default=0, comment="人工记录并发版本")


class VerifyRowModel(ModelMixin):
    """作业行结果。"""

    __tablename__ = "verify_row"

    job_id: Mapped[int] = mapped_column(Integer, nullable=False, index=True, comment="所属作业ID")
    row_no: Mapped[int] = mapped_column(Integer, nullable=False, comment="源文件行号（表头为第1行）")
    raw_name: Mapped[str] = mapped_column(String(255), nullable=False, default="", comment="原始公司名")
    raw_country: Mapped[str | None] = mapped_column(String(10), nullable=True, comment="原始国家/辖区")
    verdict: Mapped[str | None] = mapped_column(String(10), nullable=True, comment="三档结论 AUTO/MULTI/UNABLE")
    reason_code: Mapped[str | None] = mapped_column(String(32), nullable=True, comment="降级/原因码")
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="PENDING", comment="行执行状态")
    lei: Mapped[str | None] = mapped_column(String(20), nullable=True, comment="匹配到的LEI")
    matched_name: Mapped[str | None] = mapped_column(String(255), nullable=True, comment="匹配到的名称")
    matched_jurisdiction: Mapped[str | None] = mapped_column(String(10), nullable=True, comment="匹配到的辖区")
    score: Mapped[float | None] = mapped_column(Float, nullable=True, comment="最高候选相似度")
    candidate_source: Mapped[str | None] = mapped_column(String(16), nullable=True, comment="候选来源")
    rule_version: Mapped[str | None] = mapped_column(String(20), nullable=True, comment="规则版本")
    data_source: Mapped[str | None] = mapped_column(String(32), nullable=True, comment="数据来源")
    data_version: Mapped[str | None] = mapped_column(String(32), nullable=True, comment="数据版本")
    index_version: Mapped[str | None] = mapped_column(String(32), nullable=True, comment="索引版本")
    dataset_version: Mapped[str | None] = mapped_column(String(32), nullable=True, comment="数据集版本")
    trace_id: Mapped[str | None] = mapped_column(String(64), nullable=True, comment="trace ID")
    attempt_no: Mapped[int] = mapped_column(Integer, nullable=False, default=1, comment="尝试次数")
    max_attempts: Mapped[int] = mapped_column(Integer, nullable=False, default=2, comment="最大尝试次数")
    retry_reason: Mapped[str | None] = mapped_column(String(32), nullable=True, comment="重试原因")
    evidence: Mapped[dict[str, Any] | None] = mapped_column(JSONType, nullable=True, comment="判定依据")
    review_status: Mapped[str | None] = mapped_column(String(16), nullable=True, comment="复核状态")
    decided_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True, comment="判定时间")


class VerifyTraceModel(ModelMixin):
    """单行执行轨迹，replay 的唯一真源。"""

    __tablename__ = "verify_trace"

    trace_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True, comment="trace ID")
    job_id: Mapped[int] = mapped_column(Integer, nullable=False, index=True, comment="作业ID")
    row_id: Mapped[int] = mapped_column(Integer, nullable=False, index=True, comment="行ID")
    attempt_no: Mapped[int] = mapped_column(Integer, nullable=False, default=1, comment="尝试次数")
    step_no: Mapped[int] = mapped_column(Integer, nullable=False, default=0, comment="步序号")
    iteration: Mapped[int] = mapped_column(Integer, nullable=False, default=1, comment="轮次")
    phase: Mapped[str] = mapped_column(String(16), nullable=False, comment="阶段")
    decided_by: Mapped[str] = mapped_column(String(10), nullable=False, comment="决策来源 rule/model/tool")
    tool: Mapped[str | None] = mapped_column(String(50), nullable=True, comment="工具名")
    tool_version: Mapped[str | None] = mapped_column(String(20), nullable=True, comment="工具版本")
    input_payload: Mapped[dict[str, Any] | None] = mapped_column("input", JSONType, nullable=True, comment="步骤输入")
    output_payload: Mapped[dict[str, Any] | None] = mapped_column("output", JSONType, nullable=True, comment="步骤输出")
    observation_digest: Mapped[dict[str, Any] | None] = mapped_column(JSONType, nullable=True, comment="观察摘要")
    decision: Mapped[dict[str, Any] | None] = mapped_column(JSONType, nullable=True, comment="判定/模型返回")
    verdict_attempt: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, comment="模型是否尝试越权给出结论")
    prompt_tokens: Mapped[int] = mapped_column(Integer, nullable=False, default=0, comment="输入token")
    completion_tokens: Mapped[int] = mapped_column(Integer, nullable=False, default=0, comment="输出token")
    total_tokens: Mapped[int] = mapped_column(Integer, nullable=False, default=0, comment="总token")
    error_code: Mapped[str | None] = mapped_column(String(32), nullable=True, comment="错误码")
    termination_reason: Mapped[str | None] = mapped_column(String(32), nullable=True, comment="终止原因")
    elapsed_ms: Mapped[int] = mapped_column(Integer, nullable=False, default=0, comment="步骤耗时(毫秒)")

    @declared_attr.directive
    def __table_args__(cls) -> tuple:
        # 本表无 status 列，不能复用 ModelMixin 的默认索引
        return (
            Index("ix_verify_trace_created_deleted", "created_time", "is_deleted"),
            Index("uq_verify_trace_step", "row_id", "attempt_no", "step_no", unique=True),
        )


class VerifyDecisionModel(ModelMixin):
    """人工改判记录，只追加不物理删除。"""

    __tablename__ = "verify_decision"

    row_id: Mapped[int] = mapped_column(Integer, nullable=False, comment="行ID")
    from_verdict: Mapped[str] = mapped_column(String(10), nullable=False, comment="原结论")
    to_verdict: Mapped[str] = mapped_column(String(10), nullable=False, comment="新结论")
    operator_id: Mapped[int | None] = mapped_column(Integer, nullable=True, comment="操作人ID")
    reason: Mapped[str] = mapped_column(String(255), nullable=False, comment="改判原因")
    evidence_refs: Mapped[list[str] | None] = mapped_column(JSONType, nullable=True, comment="改判依据与Trace引用")
    matched_lei: Mapped[str | None] = mapped_column(String(20), nullable=True, comment="人工确认LEI")

    @declared_attr.directive
    def __table_args__(cls) -> tuple:
        # 本表无 status 列，不能复用 ModelMixin 的默认索引
        return (
            Index("ix_verify_decision_created_deleted", "created_time", "is_deleted"),
            Index("ix_verify_decision_row", "row_id"),
        )


class VerifyBudgetModel(ModelMixin):
    """预算和请求频率计数；金额采用百万分之一美元，原子预留。"""

    __tablename__ = "verify_budget"
    scope_key: Mapped[str] = mapped_column(String(128), nullable=False, unique=True)
    status: Mapped[str] = mapped_column(String(16), default="active", nullable=False)
    spent_micros: Mapped[int] = mapped_column(BigInteger, default=0, nullable=False)
    reserved_micros: Mapped[int] = mapped_column(BigInteger, default=0, nullable=False)
    request_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)


class VerifyUsageModel(ModelMixin):
    """外部调用账本；未知用量不释放已预留费用。"""

    __tablename__ = "verify_usage"
    job_id: Mapped[int] = mapped_column(Integer, nullable=False, index=True)
    scope_key: Mapped[str] = mapped_column(String(128), nullable=False)
    status: Mapped[str] = mapped_column(String(16), default="pending", nullable=False)
    model: Mapped[str] = mapped_column(String(128), nullable=False)
    reserved_micros: Mapped[int] = mapped_column(BigInteger, nullable=False)
    cost_micros: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    input_tokens: Mapped[int | None] = mapped_column(Integer, nullable=True)
    output_tokens: Mapped[int | None] = mapped_column(Integer, nullable=True)
    error_code: Mapped[str | None] = mapped_column(String(32), nullable=True)


class VerifyEvaluationModel(ModelMixin):
    """版本化评测，只发布显式脱敏摘要。"""

    __tablename__ = "verify_evaluation"
    status: Mapped[str] = mapped_column(String(16), default="completed", nullable=False)
    created_id: Mapped[int] = mapped_column(Integer, nullable=False)
    version: Mapped[str] = mapped_column(String(64), nullable=False)
    is_public: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    report: Mapped[dict[str, Any]] = mapped_column(JSONType, nullable=False)


class VerifyDatasetModel(ModelMixin):
    """数据清单：参考数据快照的来源、版本、校验和与真值证据。"""

    __tablename__ = "verify_dataset"

    dataset_id: Mapped[str] = mapped_column(String(64), nullable=False, comment="数据集ID")
    name: Mapped[str] = mapped_column(String(255), nullable=False, comment="数据集名称")
    source: Mapped[str] = mapped_column(String(32), nullable=False, comment="数据来源")
    version: Mapped[str] = mapped_column(String(64), nullable=False, comment="数据版本")
    snapshot_path: Mapped[str | None] = mapped_column(String(512), nullable=True, comment="快照路径")
    checksum: Mapped[str | None] = mapped_column(String(80), nullable=True, comment="快照校验和")
    record_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0, comment="快照记录数")
    indexed_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0, comment="入索引记录数")
    jurisdictions: Mapped[list[str] | None] = mapped_column(JSONType, nullable=True, comment="辖区裁剪范围")
    truth_source: Mapped[str | None] = mapped_column(String(255), nullable=True, comment="真值来源")
    labeler: Mapped[str | None] = mapped_column(String(64), nullable=True, comment="标注人")
    reviewer: Mapped[str | None] = mapped_column(String(64), nullable=True, comment="复核人")
    license: Mapped[str | None] = mapped_column(String(32), nullable=True, comment="数据许可")
    status: Mapped[str] = mapped_column(String(16), nullable=False, default="active", comment="状态")

    @declared_attr.directive
    def __table_args__(cls) -> tuple:
        # 含 status 列：保留 ModelMixin 的两条联合索引，并追加数据集唯一约束
        return (
            Index("ix_verify_dataset_status_deleted", "status", "is_deleted"),
            Index("ix_verify_dataset_created_deleted", "created_time", "is_deleted"),
            Index("uq_verify_dataset_dataset_id", "dataset_id", unique=True),
        )

