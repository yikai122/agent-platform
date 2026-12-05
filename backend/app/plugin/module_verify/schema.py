"""单条核验运行契约；外部输入严格校验，输出仅公开白名单字段。"""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.core.base_schema import BaseQueryParam
from app.core.validator import DateTimeStr
from app.plugin.module_verify.kernel.normalize import normalize_country, normalize_name, valid_lei

VerdictLiteral = Literal["AUTO", "MULTI", "UNABLE"]
RunStatus = Literal["queued", "running", "completed", "failed"]


class StrictSchema(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class VerificationInput(StrictSchema):
    model_config = ConfigDict(str_strip_whitespace=False)

    name: str = Field(min_length=1, max_length=255)
    country: str | None = Field(default=None, max_length=64)
    lei: str | None = Field(default=None, max_length=20)

    @field_validator("name")
    @classmethod
    def meaningful_name(cls, value: str) -> str:
        if not normalize_name(value):
            raise ValueError("名称必须包含可核验字符")
        return value

    @field_validator("country")
    @classmethod
    def country_code(cls, value: str | None) -> str | None:
        if value is None:
            return None
        code = normalize_country(value)
        if not code:
            raise ValueError("辖区无法识别")
        return code

    @field_validator("lei")
    @classmethod
    def lei_code(cls, value: str | None) -> str | None:
        if value is not None and not valid_lei(value):
            raise ValueError("LEI格式或校验位错误")
        return value


class RunCreateSchema(StrictSchema):
    model_config = ConfigDict(str_strip_whitespace=False)

    name: str | None = Field(default=None, min_length=1, max_length=255)
    country: str | None = Field(default=None, max_length=64)
    lei: str | None = Field(default=None, max_length=20)
    sample_id: str | None = Field(default=None, min_length=1, max_length=64)

    @model_validator(mode="after")
    def exclusive_input(self) -> RunCreateSchema:
        if self.sample_id is not None:
            if self.model_fields_set & {"name", "country", "lei"}:
                raise ValueError("预置样例和自定义输入不能混用")
        else:
            parsed = VerificationInput(name=self.name, country=self.country, lei=self.lei)
            self.name, self.country, self.lei = parsed.name, parsed.country, parsed.lei
        return self


class DecisionSchema(BaseModel):
    verdict: VerdictLiteral
    reason_code: str
    lei: str | None = None
    matched_name: str | None = None
    matched_jurisdiction: str | None = None
    score: float | None = None
    score_gap: float | None = None
    candidate_source: str | None = None


class RunErrorSchema(BaseModel):
    code: str
    message: str


class UsageSchema(BaseModel):
    model_calls: int = 0
    tool_calls: int = 0
    input_tokens: int | None = 0
    output_tokens: int | None = 0
    total_tokens: int | None = 0
    cost_usd: str | None = "0"
    unknown: bool = False
    elapsed_ms: int = 0


class RunResultSchema(BaseModel):
    baseline: DecisionSchema
    final: DecisionSchema
    normalized_name: str
    candidates: list[dict[str, Any]]
    agent_used: bool
    termination_reason: str
    suggestion: dict[str, Any] | None = None
    synthetic: bool = False


class RunOutSchema(BaseModel):
    run_id: str
    trace_id: str
    status: RunStatus
    input: VerificationInput
    result: RunResultSchema | None = None
    error: RunErrorSchema | None = None
    usage: UsageSchema = Field(default_factory=UsageSchema)
    versions: dict[str, Any] = Field(default_factory=dict)
    review_revision: int = 0
    current_review: dict[str, Any] | None = None
    created_time: DateTimeStr
    finished_at: DateTimeStr | None = None


class RunQueryParam(BaseQueryParam):
    status: RunStatus | None = None


class ReviewCreateSchema(StrictSchema):
    verdict: VerdictLiteral
    reason: str = Field(min_length=1, max_length=255)
    evidence_refs: list[str] = Field(min_length=1, max_length=10)
    lei: str | None = Field(default=None, max_length=20)
    expected_revision: int = Field(default=0, ge=0)

    @field_validator("evidence_refs")
    @classmethod
    def nonempty_refs(cls, values: list[str]) -> list[str]:
        if any(not value.strip() or len(value) > 255 for value in values):
            raise ValueError("每条依据须为1至255字符")
        return [value.strip() for value in values]

    @model_validator(mode="after")
    def explicit_identity(self) -> ReviewCreateSchema:
        if self.lei is not None and not valid_lei(self.lei):
            raise ValueError("LEI无效")
        if self.verdict == "AUTO" and self.lei is None:
            raise ValueError("人工确认AUTO必须提供LEI")
        return self
