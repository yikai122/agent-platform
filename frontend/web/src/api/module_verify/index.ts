import { request } from "@utils";

const API_PATH = "/verify";

export interface VerifyPingData {
  pong: boolean;
  username: string;
}

export type VerifyVerdict = "AUTO" | "MULTI" | "UNABLE";

/** 作业列表项（与后端 VerifyJobOutSchema 对齐） */
export interface VerifyJob extends BaseType {
  name: string;
  status: string;
  total_rows: number;
  data_source?: string | null;
  data_version?: string | null;
  dataset_version?: string | null;
  index_version?: string | null;
  rule_version?: string | null;
  run_mode?: string | null;
  total_tokens?: number;
  estimated_cost?: number;
  elapsed_ms?: number;
  created_id?: number | null;
  finished_at?: string | null;
}

/** 作业详情：附三档计数与配置快照 */
export interface VerifyJobDetail extends VerifyJob {
  counts: Record<string, number>;
  decided_rows: number;
  config_snapshot?: Record<string, unknown> | null;
}

/** 行结果与判定依据（与后端 VerifyRowOutSchema 对齐） */
export interface VerifyRow extends BaseType {
  job_id: number;
  row_no: number;
  raw_name: string;
  raw_country?: string | null;
  verdict?: VerifyVerdict | null;
  reason_code?: string | null;
  status: string;
  lei?: string | null;
  matched_name?: string | null;
  matched_jurisdiction?: string | null;
  score?: number | null;
  candidate_source?: string | null;
  dataset_version?: string | null;
  data_version?: string | null;
  trace_id?: string | null;
  attempt_no?: number;
  evidence?: Record<string, unknown> | null;
  decided_at?: string | null;
}

export interface VerifyJobQuery extends PageQuery {
  name?: string;
  status?: string;
}

export interface VerifyRowQuery extends PageQuery {
  job_id: number;
  verdict?: VerifyVerdict;
  reason_code?: string;
  row_no?: number;
}

const VerifyAPI = {
  /** M1 探针：验证插件路由、权限与统一响应包装 */
  ping() {
    return request<ApiResponse<VerifyPingData>>({
      url: `${API_PATH}/ping`,
      method: "get",
    });
  },

  /** 上传名单并同步完成导入与判定（multipart：file + name） */
  createJob(body: FormData) {
    return request<ApiResponse<VerifyJob>>({
      url: `${API_PATH}/job`,
      method: "post",
      data: body,
      headers: { "Content-Type": "multipart/form-data" },
    });
  },

  getJobList(query: VerifyJobQuery) {
    return request<ApiResponse<PageResult<VerifyJob>>>({
      url: `${API_PATH}/job`,
      method: "get",
      params: query,
    });
  },

  getJobDetail(id: number) {
    return request<ApiResponse<VerifyJobDetail>>({
      url: `${API_PATH}/job/${id}`,
      method: "get",
    });
  },

  getRowList(query: VerifyRowQuery) {
    return request<ApiResponse<PageResult<VerifyRow>>>({
      url: `${API_PATH}/row`,
      method: "get",
      params: query,
    });
  },
};

export default VerifyAPI;
