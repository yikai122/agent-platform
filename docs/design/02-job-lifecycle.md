# 02 作业生命周期、规则内核与人机协同

> 来源：HLD §4.2、§6.1、§6.6；LLD §6、§7.8、§12、§15。
> 上位：[architecture.md](../architecture.md)｜相关：[01-domain-model.md](./01-domain-model.md)、[03-agent-runtime.md](./03-agent-runtime.md)、[06-api-contract.md](./06-api-contract.md)｜索引：[README.md](./README.md)

---

## 1. 作业生命周期

```text
上传 → 建 Job → PENDING → RUNNING
  → 行队列（并发可配）
  → 每行：BLOCK → DECIDE →（候选不足）PLAN? → EXPAND → DECIDE → EMIT
  → DONE / FAILED / CANCELLED
```

- `run` 立即返回 202，后台执行；
- 每行独立事务；单行失败不连累批次；
- 取消为协作式：取行、BLOCK、工具调用、嵌入/记忆检索前检查；
- 重跑默认 `replay`；版本变化必须 `fresh`；
- 作业启动时校验数据版本/数据集版本；缺失或过期按 `DATA_VERSION_MISSING`/`DATA_SOURCE_UNAVAILABLE` 降级并留痕；
- 行级重试只对可重试原因码，在单行 20s/4000 token 总预算内执行，不重置预算；行状态机见 requirements §4.0.3；
- 作业级基础设施失败且无已完成行时，创建 `retry_of` 新 job（最多 2 次）；有已完成行走人工重跑/续跑。

---

## 2. 人机协同

```text
本期：MULTI/UNABLE → 人工改判/回滚 → 审计
设计预留：复核队列 → 领取 → 判定 → 双控/外部审批
```

- 本期只实现基础改判/回滚；
- 复核队列、SLA、双控、外部审批为设计预留，不暴露菜单/接口。

---

## 3. 作业执行器

- `run` 立即返回 202 + job_id；
- 行队列有界（并发 × 2），`asyncio.Semaphore(row_concurrency)` 控制并发；
- 每行独立事务；单行失败不连累批次；
- 幂等键：`job_id + row_id + run_mode`；已完成行跳过；`run_mode` 取 `fresh/replay/retry/demo_rerun`；
- 行级重试：仅 `MODEL_UNAVAILABLE/TOOL_TIMEOUT/TOOL_ERROR`（`AGENT_TIMEOUT` 可选）；`max_attempts=2` 含首次；退避 1s 起、倍数 2、带抖动；重试不重置单行 20s/4000 token 总预算；业务失败不重试；
- 作业级恢复：基础设施失败且无已完成行 → 新 job（`retry_of`、`run_mode=retry`），最多 2 次；有已完成行不自动重试；旧 job/trace 保留；
- 执行器进程重启继续原 job，按 [03-agent-runtime.md §2.10](./03-agent-runtime.md#210-执行器崩溃恢复) 处理 RUNNING 行，不额外创建重试 job；

### 3.1 幂等与去重

| 层级 | 键 | 规则 |
|---|---|---|
| 逻辑行 | `job_id + row_id + run_mode` | 同一逻辑行只落一个最终结论 |
| 尝试 | `逻辑行 + attempt_no` | 每次重试独立 trace，不覆盖 |
| trace | `job_id + row_id + attempt_no + step_no` | replay 只取最大 attempt |
| SSE | `job_id + row_id + attempt_no + event_type + step_no` | 允许重复投递，客户端去重；无行/步骤的事件以 `event_id` 唯一标识 |
| 导出 | `job_id + export_version` | 重复导出不产生重复行 |

外部工具只读、无副作用；成本按 attempt 汇总，逻辑行只计最终结论；MCP 只读调用不参与判定。
- 取消检查点：取行前、BLOCK 前、工具调用前、嵌入/记忆检索前；
- 作业超时：剩余行 `UNABLE + JOB_TIMEOUT`；
- 终态事件在事务提交后发送；
- 作业启动时校验 `data_version/dataset_version/index_version`；缺失或快照不可用 → `UNABLE + DATA_VERSION_MISSING/DATA_SOURCE_UNAVAILABLE`，不静默继续；
- 主链路使用真实模型/嵌入；`mock` 只允许在测试配置启用，生产路径禁止。

---

---

## 4. 人机协同（改判与回滚）

- 本期：`MULTI/UNABLE` 可人工改判/回滚；改判必填原因，写 `verify_decision`；审计留痕；
- 改判原因可进评测集；改判自动生成 badcase 候选（`source=override`）；进记忆需审批；
- 复核队列、领取、分派、超时、升级、双控、外部审批为设计预留；
- 设计预留项不暴露菜单/接口；
- 后续阶段：`ApprovalGateway` 适配外部审批，不自建 BPM。

---

---

## 5. SSE 事件契约

| 事件 | 触发 | payload |
|---|---|---|
| `job.started` | 作业开始 | job_id, status |
| `stage.entered/left` | 阶段切换 | stage, at |
| `expand.called` | 进入 EXPAND | row_id, iteration |
| `plan.created` | 计划生成 | row_id, steps |
| `agent.step` | 每步 | row_id, attempt_no, step_no, tool, status |
| `agent.tool_call` | 工具完成 | row_id, attempt_no, step_no, tool, tool_version, elapsed_ms, ok |
| `agent.loop_terminated` | 环终止 | row_id, attempt_no, step_no, reason_code |
| `row.retry_scheduled` | 行重试排期 | row_id, attempt_no, reason_code, next_retry_at |
| `row.decided` | 行完成 | row_id, row_no, verdict, reason_code, attempt_no |
| `job.degraded` | 降级 | job_id, reason_code, count |
| `metrics.updated` | 计量 | job_id, model_calls, tool_calls, embedding_calls, total_tokens, cost |
| `iteration.regression.started` | 回归开始 | change_id, dataset_version |
| `iteration.regression.finished` | 回归结束 | change_id, passed, metrics |
| `doc.index.started` | 文档索引开始 | doc_id, index_version |
| `doc.index.finished` | 文档索引结束 | doc_id, status, chunk_count |
| `job.finished` | 终态 | job_id, status, elapsed_ms |

顺序：`job.started → stage.entered(DECIDE) → plan/expand/agent.* →（可选）row.retry_scheduled → row.decided → stage.left(DECIDE) → stage.entered(EMIT) → stage.left(EMIT) → job.finished`；终态事件提交后发送；前端按 `job_id` 过滤；完整率 100%。

契约：

- 每个事件带 `event_id`（按 job 单调递增）、`event_type`、`schema_version`、`job_id`、`row_id?`、`attempt_no?`；
- 同一行事件按 `step_no` 有序，跨行不保证全局有序；
- 断线重连带 `Last-Event-ID`，服务端补发窗口内事件；超出窗口返回 `RESUME_EXPIRED`，前端全量刷新；
- 客户端按 `(job_id,row_id,attempt_no,event_type,step_no)` 去重；
- 事件 schema 变更必须升 `schema_version`，旧版本至少保留一个迭代周期。

---

---

## 6. 分层职责

| 层 | 职责 | 不允许 |
|---|---|---|
| 接入层 | 鉴权、限流、参数校验、统一响应 | 写业务逻辑 |
| 作业层 | 状态机、队列、事务、幂等、取消、重试/退避 | 直接调模型 SDK |
| Agent 层 | 计划、工具选择、观察、终止 | 产出 verdict |
| 规则层 | 三档判定、候选来源分级 | 调外部服务 |
| 检索层 | 入库、索引、检索、引用 | 修改判定 |
| 数据层 | 数据清单、快照、真值、质量 | 无来源数据进主链路 |
| 迭代层 | badcase 采集、归因、改动登记、回归触发、对比报告 | 直接改判定规则或写死评测样本 |
| 旁路层 | 文档 RAG 只读问答、MCP 只读工具出口 | 参与判定、写入业务数据、成为主链路依赖 |
| 网关层 | 模型/工具统一入口、预算、熔断 | 绕过审计 |
| 人机层 | 改判、回滚、审计 | 自建 BPM |

---

## 7. 候选来源与判定上限

`BLOCK` 为候选标注 `lexical / semantic / memory / model`。`DECIDE` 硬规则：**最高候选来源不是 `lexical` 时，结论最高只能到 `MULTI`**。任何模型/语义/记忆候选不得直接 AUTO。
