/**
 * 作业时间线 SSE 客户端（M5 实现）
 *
 * 复用后端 ``app/core/sse_manager.py`` 广播；连接管理没有 job_id 维度，
 * 前端按事件载荷里的 ``job_id`` 过滤，见 docs/design/LLD.md §10.3.3。
 */
export const VERIFY_SSE_EVENTS = [
  "job.started",
  "job.cancel_requested",
  "stage.entered",
  "stage.left",
  "expand.called",
  "agent.step",
  "agent.tool_call",
  "agent.loop_terminated",
  "row.decided",
  "job.degraded",
  "job.finished",
  "metrics.updated",
] as const;

export type VerifySseEvent = (typeof VERIFY_SSE_EVENTS)[number];
