"""名单核验请求/响应模型（M3）。"""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

from app.core.base_schema import BaseQueryParam, BaseSchema
from app.core.validator import DateTimeStr

VerdictLiteral = Literal["AUTO", "MULTI", "UNABLE"]


class VerifyJobCreateSchema(BaseModel):
    """作业创建（内部数据层用；对外为 multipart 上传）。"""

    name: str = Field(..., min_length=1, max_length=255, description="作业名称")


class VerifyRowCreateSchema(BaseModel):
    """行结果写入（内部数据层用）。"""

    job_id: int = Field(..., gt=0, description="所属作业ID")
    row_no: int = Field(..., ge=1, description="源文件行号")
    raw_name: str = Field(default="", max_length=255, description="原始公司名")
    raw_country: str | None = Field(default=None, max_length=10, description="原始国家/辖区")


class VerifyDatasetCreateSchema(BaseModel):
    """数据清单写入（内部数据层用）。"""

    dataset_id: str = Field(..., min_length=1, max_length=64, description="数据集ID")
    name: str = Field(..., min_length=1, max_length=255, description="数据集名称")
    source: str = Field(..., min_length=1, max_length=32, description="数据来源")
    version: str = Field(..., min_length=1, max_length=64, description="数据版本")


class VerifyJobOutSchema(BaseSchema):
    """作业列表项。"""

    model_config = ConfigDict(from_attributes=True)

    name: str = Field(description="作业名称")
    status: str = Field(description="作业状态")
    total_rows: int = Field(default=0, description="导入总行数")
    data_source: str | None = Field(default=None, description="数据来源")
    data_version: str | None = Field(default=None, description="数据版本")
    dataset_version: str | None = Field(default=None, description="数据集版本")
    index_version: str | None = Field(default=None, description="索引版本")
    rule_version: str | None = Field(default=None, description="规则版本")
    run_mode: str | None = Field(default=None, description="运行模式")
    total_tokens: int = Field(default=0, description="token 总数")
    estimated_cost: float = Field(default=0.0, description="预估成本")
    elapsed_ms: int = Field(default=0, description="作业耗时(毫秒)")
    created_id: int | None = Field(default=None, description="创建人ID")
    finished_at: DateTimeStr | None = Field(default=None, description="完成时间")


class VerifyJobDetailOutSchema(VerifyJobOutSchema):
    """作业详情：附带三档计数与配置快照。"""

    counts: dict[str, int] = Field(default_factory=dict, description="AUTO/MULTI/UNABLE 计数")
    decided_rows: int = Field(default=0, description="已判定行数")
    config_snapshot: dict[str, Any] | None = Field(default=None, description="阈值与开关快照")


class VerifyRowOutSchema(BaseSchema):
    """行结果与依据字段。"""

    model_config = ConfigDict(from_attributes=True)

    job_id: int = Field(description="所属作业ID")
    row_no: int = Field(description="源文件行号")
    raw_name: str = Field(description="原始公司名")
    raw_country: str | None = Field(default=None, description="原始国家/辖区")
    verdict: VerdictLiteral | None = Field(default=None, description="三档结论")
    reason_code: str | None = Field(default=None, description="原因码")
    status: str = Field(description="行执行状态")
    lei: str | None = Field(default=None, description="匹配到的 LEI")
    matched_name: str | None = Field(default=None, description="匹配到的名称")
    matched_jurisdiction: str | None = Field(default=None, description="匹配到的辖区")
    score: float | None = Field(default=None, description="最高候选相似度")
    candidate_source: str | None = Field(default=None, description="候选来源")
    rule_version: str | None = Field(default=None, description="规则版本")
    data_source: str | None = Field(default=None, description="数据来源")
    data_version: str | None = Field(default=None, description="数据版本")
    index_version: str | None = Field(default=None, description="索引版本")
    dataset_version: str | None = Field(default=None, description="数据集版本")
    trace_id: str | None = Field(default=None, description="trace ID")
    attempt_no: int = Field(default=1, description="尝试次数")
    max_attempts: int = Field(default=2, description="最大尝试次数")
    retry_reason: str | None = Field(default=None, description="重试原因")
    evidence: dict[str, Any] | None = Field(default=None, description="判定依据")
    review_status: str | None = Field(default=None, description="复核状态")
    decided_at: DateTimeStr | None = Field(default=None, description="判定时间")


class VerifyJobQueryParam(BaseQueryParam):
    """作业列表筛选。"""

    name: str | None = Field(default=None, max_length=255, description="作业名称", json_schema_extra={"q": "like"})
    status: str | None = Field(default=None, max_length=20, description="作业状态", json_schema_extra={"q": "eq"})


class VerifyRowQueryParam(BaseQueryParam):
    """行结果筛选；job_id 必填，避免跨作业全表扫描。"""

    job_id: int = Field(..., ge=1, description="所属作业ID", json_schema_extra={"q": "eq"})
    verdict: VerdictLiteral | None = Field(default=None, description="三档结论", json_schema_extra={"q": "eq"})
    reason_code: str | None = Field(default=None, max_length=32, description="原因码", json_schema_extra={"q": "eq"})
    row_no: int | None = Field(default=None, ge=1, description="源文件行号", json_schema_extra={"q": "eq"})
