"""名单核验入参/出参 Schema（M2/M3）。

对齐 docs/design/LLD.md §5.1 接口契约：作业创建、列表分页与详情。
分页复用底座 ``PageResultSchema``，时间字段复用 ``DateTimeStr``。
"""

from datetime import date
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from app.core.base_schema import BaseQueryParam, BaseSchema, UserByQueryParam, UserBySchema
from app.core.validator import DateTimeStr


class VerifyJobCreateSchema(BaseModel):
    """作业创建时的落库字段（文件内容解析后由 Service 组装）。"""

    name: str = Field(..., min_length=1, max_length=255, description="作业名称")
    data_date: date | None = Field(default=None, description="数据日期")


class VerifyJobUpdateSchema(BaseModel):
    """作业更新字段（M4 执行器回填状态/耗时/调用次数）。"""

    name: str | None = Field(default=None, max_length=255, description="作业名称")
    status: str | None = Field(default=None, max_length=20, description="作业状态")
    total_rows: int | None = Field(default=None, ge=0, description="导入总行数")
    data_date: date | None = Field(default=None, description="数据日期")
    rule_version: str | None = Field(default=None, max_length=20, description="规则版本")
    run_mode: str | None = Field(default=None, max_length=10, description="运行模式 fresh/replay")
    replay_of: int | None = Field(default=None, description="重跑来源作业ID")
    cancel_requested: bool | None = Field(default=None, description="是否已请求取消")
    model_calls: int | None = Field(default=None, ge=0, description="模型调用次数")
    elapsed_ms: int | None = Field(default=None, ge=0, description="作业耗时(毫秒)")
    finished_at: DateTimeStr | None = Field(default=None, description="完成时间")


class VerifyJobOutSchema(BaseSchema, UserBySchema):
    """作业响应模型。"""

    model_config = ConfigDict(from_attributes=True)

    name: str = Field(..., description="作业名称")
    status: str = Field(..., description="作业状态 PENDING/RUNNING/DONE/FAILED/CANCELLED")
    total_rows: int = Field(default=0, description="导入总行数")
    data_date: date | None = Field(default=None, description="数据日期")
    rule_version: str = Field(default="r1", description="规则版本")
    run_mode: str = Field(default="fresh", description="运行模式 fresh/replay")
    replay_of: int | None = Field(default=None, description="重跑来源作业ID")
    cancel_requested: bool = Field(default=False, description="是否已请求取消")
    model_calls: int = Field(default=0, description="模型调用次数")
    elapsed_ms: int = Field(default=0, description="作业耗时(毫秒)")
    finished_at: DateTimeStr | None = Field(default=None, description="完成时间")


class VerifyJobQueryParam(BaseQueryParam, UserByQueryParam):
    """作业列表查询参数。"""

    name: str | None = Field(None, max_length=255, description="作业名称", json_schema_extra={"q": "like"})
    status: str | None = Field(None, max_length=20, description="作业状态", json_schema_extra={"q": "eq"})
    data_date: date | None = Field(None, description="数据日期", json_schema_extra={"q": "eq"})


class VerifyRunSchema(BaseModel):
    """作业运行入参。"""

    mode: Literal["fresh", "replay"] = Field(default="fresh", description="运行模式：首次 fresh；有 trace 才可 replay")


class VerifyRowOutSchema(BaseSchema):
    """行结果响应模型。"""

    model_config = ConfigDict(from_attributes=True)

    job_id: int = Field(..., description="所属作业ID")
    row_no: int = Field(..., description="源文件行号")
    raw_name: str = Field(default="", description="原始公司名")
    raw_country: str | None = Field(default=None, description="原始国家/辖区")
    verdict: str | None = Field(default=None, description="三档结论 AUTO/MULTI/UNABLE")
    reason_code: str | None = Field(default=None, description="降级/原因码")
    lei: str | None = Field(default=None, description="匹配到的LEI")
    matched_name: str | None = Field(default=None, description="匹配到的名称")
    matched_jurisdiction: str | None = Field(default=None, description="匹配到的辖区")
    score: float | None = Field(default=None, description="最高候选相似度")
    evidence: dict | None = Field(default=None, description="判定依据")
    decided_at: DateTimeStr | None = Field(default=None, description="判定时间")


class VerifyRowQueryParam(BaseQueryParam):
    """行结果查询参数。"""

    job_id: int = Field(..., ge=1, description="作业ID", json_schema_extra={"q": "eq"})
    verdict: str | None = Field(None, max_length=10, description="三档结论", json_schema_extra={"q": "eq"})
    reason_code: str | None = Field(None, max_length=32, description="原因码", json_schema_extra={"q": "eq"})
    raw_name: str | None = Field(None, max_length=255, description="原始公司名", json_schema_extra={"q": "like"})


class VerifyTraceOutSchema(BaseSchema):
    """单行 trace 响应模型。"""

    model_config = ConfigDict(from_attributes=True)

    row_id: int = Field(..., description="行结果ID")
    step_no: int = Field(..., description="步序号")
    iteration: int = Field(default=1, description="EXPAND 轮次")
    decided_by: str = Field(..., description="决策来源 rule/model")
    tool: str | None = Field(default=None, description="工具名（模型步）")
    input: dict | None = Field(default=None, description="步骤输入")
    output: dict | None = Field(default=None, description="步骤输出")
    decision: dict | None = Field(default=None, description="判定/模型原始返回")
    verdict_attempt: bool = Field(default=False, description="模型是否尝试越权给出结论")
    elapsed_ms: int = Field(default=0, description="步骤耗时(毫秒)")
