import { request } from "@utils";

const API_PATH = "/verify";

export type VerifyVerdict = "AUTO" | "MULTI" | "UNABLE";
export type RunStatus = "queued" | "running" | "completed" | "failed";

/** 核验输入（与后端 VerificationInput 对齐） */
export interface VerifyInput {
  name: string;
  country: string | null;
  lei: string | null;
}

/** 单次判定结果（与后端 DecisionSchema 对齐） */
export interface VerifyDecision {
  verdict: VerifyVerdict;
  reason_code: string;
  lei: string | null;
  matched_name: string | null;
  matched_jurisdiction: string | null;
  score: number | null;
  score_gap: number | null;
  candidate_source: string | null;
}

/** 候选证据（含重算分数） */
export interface VerifyCandidate {
  lei: string;
  name: string;
  jurisdiction: string | null;
  source: string;
  status: string;
  verified: boolean;
  score: number;
}

/** 对外结果（与后端 RunResultSchema 对齐） */
export interface VerifyRunResult {
  baseline: VerifyDecision;
  final: VerifyDecision;
  normalized_name: string;
  candidates: VerifyCandidate[];
  agent_used: boolean;
  termination_reason: string;
  suggestion: Record<string, unknown> | null;
  synthetic: boolean;
}

/** 用量与费用（未知用量保持 null，不显示为零） */
export interface VerifyUsage {
  model_calls: number;
  tool_calls: number;
  input_tokens: number | null;
  output_tokens: number | null;
  total_tokens: number | null;
  cost_usd: string | null;
  unknown: boolean;
  elapsed_ms: number;
}

/** 人工改判记录（只追加，不覆盖系统原判） */
export interface VerifyReview {
  id: number;
  from_verdict: VerifyVerdict;
  verdict: VerifyVerdict;
  lei: string | null;
  operator_id: number;
  reason: string;
  evidence_refs: string[];
  created_time: string;
}

/** 单条运行资源（与后端 RunOutSchema 对齐） */
export interface VerifyRun {
  run_id: string;
  trace_id: string;
  status: RunStatus;
  input: VerifyInput;
  result: VerifyRunResult | null;
  error: { code: string; message: string } | null;
  usage: VerifyUsage;
  versions: Record<string, unknown>;
  review_revision: number;
  current_review: VerifyReview | null;
  created_time: string;
  finished_at: string | null;
}

/** 白名单 Trace 步骤（不含思维链、原始 Prompt、密钥与完整工具响应） */
export interface VerifyTraceStep {
  step: number;
  phase: string;
  elapsed_ms: number;
  data: Record<string, unknown>;
  created_time: string;
}

export interface VerifyTrace {
  trace_id: string;
  versions: Record<string, unknown>;
  complete: boolean;
  steps: VerifyTraceStep[];
}

/** 静态回放报告：零外部调用、零业务写入 */
export interface VerifyReplayReport {
  trace_id: string;
  complete: boolean;
  consistent: boolean | null;
  reason: string;
  differences?: Record<string, unknown>;
  missing?: string[];
  external_calls: number;
  business_writes: number;
}

export interface VerifySample {
  sample_id: string;
  synthetic: boolean;
  title: string;
  input: VerifyInput;
  expected: VerifyVerdict | null;
}

export interface VerifyEvaluationSummary {
  report_id: string;
  version: string;
  created_time: string;
  summary: Record<string, unknown>;
}

export interface VerifyEvaluationReport {
  report_id: string;
  version: string;
  report: Record<string, unknown>;
}

/** 创建运行：预置样例与自定义输入二选一，禁止额外字段 */
export type RunCreatePayload =
  | { sample_id: string }
  | { name: string; country?: string | null; lei?: string | null };

export interface ReviewCreatePayload {
  verdict: VerifyVerdict;
  reason: string;
  evidence_refs: string[];
  lei?: string | null;
  expected_revision: number;
}

export interface RunListQuery extends PageQuery {
  status?: RunStatus;
}

const VerifyAPI = {
  /** 创建单条异步运行（严格 JSON，无文件上传） */
  createRun(data: RunCreatePayload) {
    return request<ApiResponse<VerifyRun>>({
      url: `${API_PATH}/runs`,
      method: "post",
      data,
    });
  },

  /** 查询本人运行列表 */
  listRuns(query: RunListQuery) {
    return request<ApiResponse<PageResult<VerifyRun>>>({
      url: `${API_PATH}/runs`,
      method: "get",
      params: query,
    });
  },

  /** 查询运行详情（状态、结果、用量、版本与当前改判） */
  getRun(runId: string) {
    return request<ApiResponse<VerifyRun>>({
      url: `${API_PATH}/runs/${runId}`,
      method: "get",
    });
  },

  /** 显式重试失败运行（重复请求合并，不自动重放已付费调用） */
  retryRun(runId: string) {
    return request<ApiResponse<VerifyRun>>({
      url: `${API_PATH}/runs/${runId}/retry`,
      method: "post",
    });
  },

  /** 查询脱敏 Trace */
  getTrace(runId: string) {
    return request<ApiResponse<VerifyTrace>>({
      url: `${API_PATH}/runs/${runId}/trace`,
      method: "get",
    });
  },

  /** 只读静态回放 */
  replayRun(runId: string) {
    return request<ApiResponse<VerifyReplayReport>>({
      url: `${API_PATH}/runs/${runId}/replay`,
      method: "post",
    });
  },

  /** 查询人工改判记录 */
  listReviews(runId: string) {
    return request<ApiResponse<VerifyReview[]>>({
      url: `${API_PATH}/runs/${runId}/reviews`,
      method: "get",
    });
  },

  /** 追加人工改判（按 expected_revision 做并发校验） */
  createReview(runId: string, data: ReviewCreatePayload) {
    return request<ApiResponse<VerifyReview>>({
      url: `${API_PATH}/runs/${runId}/reviews`,
      method: "post",
      data,
    });
  },

  /** 查询固定合成样例 */
  listSamples() {
    return request<ApiResponse<VerifySample[]>>({
      url: `${API_PATH}/samples`,
      method: "get",
    });
  },

  /** 查询评测摘要 */
  listEvaluations() {
    return request<ApiResponse<VerifyEvaluationSummary[]>>({
      url: `${API_PATH}/evaluations`,
      method: "get",
    });
  },

  /** 查询版本化评测报告 */
  getEvaluation(reportId: string) {
    return request<ApiResponse<VerifyEvaluationReport>>({
      url: `${API_PATH}/evaluations/${reportId}`,
      method: "get",
    });
  },
};

export default VerifyAPI;
