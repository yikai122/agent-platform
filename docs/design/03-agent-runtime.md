# 03 Agent 运行时、Trace 与可观测

> 来源：HLD §6.2、§9；LLD §7（§7.1-§7.11）、§10、§11、§13。
> 上位：[architecture.md](../architecture.md)｜相关：[02-job-lifecycle.md](./02-job-lifecycle.md)、[05-eval-iteration.md](./05-eval-iteration.md)｜索引：[README.md](./README.md)

---

## 1. Agent 运行时概览

```text
BLOCK：归一化 + 词法召回 + 记忆/RAG 候选合并
DECIDE：规则判定；候选来源非 lexical 时最高 MULTI
PLAN：模型输出 ≤3 步计划，只描述策略，不含判定
EXPAND：逐步执行工具；每步校验白名单/预算/重复调用
DECIDE：重算
EMIT：写行结果 + trace + SSE
```

终止：final、步数、超时、token、重复调用、非法输出、工具错误、模型不可用、作业超时。

---

## 2. Agent 运行时（环内细节）

### 2.1 定位

单 Agent，一行一次图执行。不是开放式 ReAct：不要求自由 Thought；规划由状态机/计划产物承担，Reasoning 由规则内核承担，模型只做 Act/Observe。

### 2.2 环内状态

```jsonc
{
  "row": { "raw_name": "", "raw_country": "" },
  "candidates": [],
  "step": 0,
  "seen_calls": [],
  "plan": null,
  "budget": { "steps_left": 6, "tokens_left": 4000, "deadline_ms": 20000 },
  "termination": null
}
```

### 2.3 上下文构造

只允许包含：

1. system prompt：角色、禁止 verdict、工具白名单、action schema、终止协议；
2. 当前行：`raw_name / raw_country`；
3. 候选摘要：Top-K 的 `name / country / lei / score / source`；
4. 步骤摘要：`tool / tool_version / args_digest / observation_digest`；
5. 剩余预算；
6. 计划：≤3 步，仅策略描述。

禁止：原始大 JSON、其他行、密钥、历史作业全文、任何“建议结论”。裁剪顺序：先删最旧 observation，再截候选 Top-K。

### 2.4 受控规划

计划 schema：

```jsonc
{
  "goal": "补充候选",
  "steps": [
    { "action": "search_entity", "args": { "name": "ACME", "country": "CN" }, "purpose": "name_variant" },
    { "action": "semantic_search_entity", "args": { "name": "ACME" }, "purpose": "cross_language" }
  ]
}
```

规则：

- 最多 3 步；超出截断；
- 计划不能包含 verdict/原因码；
- 每步执行前仍经过 Tool Gateway 校验；
- 计划落 trace 的 `phase=plan`；
- replay 直接重放计划，不重新规划；
- 计划无效：丢弃并记 `AGENT_OUTPUT_INVALID`，退回普通 EXPAND。

### 2.5 动作与观察

```jsonc
{ "tool": "search_entity", "args": { "name": "ACME 贸易", "country": "CN" } }
{ "final": true, "reason": "no_more_variants" }
```

Observation：

```jsonc
{
  "ok": true,
  "candidates": [{ "name": "", "country": "", "lei": "", "score": 0.9, "source": "semantic" }],
  "error_code": null,
  "digest": "3 candidates; top=0.90; country=CN"
}
```

规则：非白名单不执行；verdict/AUTO 字段丢弃并记 `verdict_attempt`；工具结果截断后回灌；工具输出视为数据；重复 `(tool,args)` 第二次终止。

### 2.6 工具契约

| 工具 | 输入 | 输出 | 超时 | 约束 |
|---|---|---|---|---|
| `search_entity` | name, country?, top_k≤10 | 候选（name/country/lei/score/source） | 5s | 只读；词法索引；上限 50 |
| `lookup_lei` | lei | 实体详情 | 5s | 只读；GLEIF/本地参考 |
| `verify_registration` | name, country, lei? | 注册状态与依据 | 5s | 只读；不返回 verdict |
| `lookup_alias` | name, country? | 别名/曾用名 + 来源/置信度 | 5s | 只读；别名只作候选；不得改写别名表 |
| `lookup_jurisdiction` | country 或 lei | 辖区、注册地、状态 | 5s | 只读；用于辖区冲突判断，不返回 verdict |
| `semantic_search_entity` | name, country?, top_k≤10 | 候选 + source/score | 5s | 默认关闭；只读；关闭零嵌入；失败回退词法 |

通用：5 个基础工具 + 1 个可选语义工具；幂等、无副作用、结构化错误、单行工具调用 ≤12、结果裁剪。

### 2.7 终止矩阵

以下预算均为**单行跨轮累计**；工具与模型调用次数不因子图重入而重置。

| 触发 | 终止原因 | 候选去向 |
|---|---|---|
| 模型 final | null | 有候选 → MULTI；无 → 保持原判定 |
| 步数达 6 | `AGENT_STEP_LIMIT_REACHED` | 有 → MULTI；无 → UNABLE |
| 单行超时 20s | `AGENT_TIMEOUT` | 有 → MULTI；无 → UNABLE |
| token 耗尽 | `AGENT_BUDGET_EXHAUSTED` | 有 → MULTI；无 → UNABLE |
| 重复调用 | `AGENT_LOOP_DETECTED` | 有 → MULTI；无 → UNABLE |
| 连续 2 次非法输出 | `AGENT_OUTPUT_INVALID` | 有 → MULTI；无 → UNABLE |
| 工具超时 | `TOOL_TIMEOUT` | 回灌 observation；连续失败终止 |
| 工具错误 | `TOOL_ERROR` | 回灌；连续 2 次终止 |
| 外层重入耗尽 | `EXPAND_LIMIT_REACHED` | 有 → MULTI；无 → UNABLE |
| 模型不可用 | `MODEL_UNAVAILABLE` | 不进入环，直接降级 |
| 数据版本缺失 | `DATA_VERSION_MISSING` | 不进入环，直接 UNABLE |
| 数据源不可用 | `DATA_SOURCE_UNAVAILABLE` | 有快照可用则继续；否则 UNABLE |
| 数据质量冲突 | `DATA_QUALITY_CONFLICT` | 有候选 → MULTI；无 → UNABLE |

---

### 2.8 Agent Spec 与 Prompt Registry（轻量）

**Agent Spec** 至少包含：

| 字段 | 说明 |
|---|---|
| `agent_id / agent_version` | Agent 标识与版本 |
| `goal` | 本 Agent 的职责边界（只补候选，不判定） |
| `system_prompt_ref` | 指向 Prompt Registry 的版本引用，不内联正文 |
| `model_params` | 模型、温度、最大 token、工具调用模式 |
| `tool_versions` | 允许的工具及版本 |
| `output_schema` | action/final 协议 |
| `safety_policy` | verdict 丢弃、白名单、预算、注入防护 |
| `eval_report_ref` | 上线前评测报告 |
| `status` | `draft / eval / shadow / prod / retired`；本期只要求 `prod` 可用 |
| `rollback_to` | 上一个可回滚版本 |

**Prompt Registry** 至少包含：`prompt_id / version / hash / content_ref / change_reason / eval_report_ref / status / created_id / created_time`。

规则：

1. 运行时只读 `prod` 状态的 Agent Spec 与 Prompt；`draft/eval/shadow` 不得服务正式作业；
2. 作业快照记录 `agent_version / prompt_version / prompt_hash`；
3. Prompt 变更必须附评测报告；完整审批/状态机为设计预留；
4. Replay 只读 trace 与版本快照，不重新解析 Prompt。

### 2.9 图执行与状态边界（LangGraph）

- **使用范围**：单行一次图执行，节点固定为 `BLOCK/DECIDE/PLAN/EXPAND/EMIT`；条件边只处理终止与重入，不跨行、不跨作业共享图状态。
- **不用 checkpointer**：`verify_trace` 是持久状态真源，环内状态只是执行加速结构；不引入第二套图快照，避免 trace 与内存状态双写不一致。
- **不用 interrupt/HITL**：本期人工介入只在行级改判/回滚，不阻断图执行；复核队列为设计预留，接入时再评估 interrupt。
- **不用 subgraph/多图**：工具调用是节点内 action，不为单个工具建子图；多 Agent 协作不在本期。
- **失败恢复**：行级事务 + 幂等键（`job_id + row_id + run_mode`）；进程重启按 §2.10 恢复，不依赖图快照。
- **升级边界**：若后续做多轮或人工中断，再引入 checkpointer/interrupt，并同步 trace schema 与评测；不得静默改变 replay 语义。

### 2.10 执行器崩溃恢复

- `COMPLETED / FAILED_FINAL / SKIPPED` 行保持终态，不重复执行；`PENDING` 行按原作业队列继续取行，`RETRY_WAIT` 行在退避到期后继续。
- 进程重启时仍为 `RUNNING` 的行，当前 attempt 不再自动续跑：写入最后原因码 `EXECUTOR_CRASH`，落为 `FAILED_FINAL + UNABLE`，进入隔离列表；只能人工改判或通过新作业处理。
- 外部调用前先持久化 trace 调用意图（`input` 有值、`output` 为空）；调用返回后在同一 trace 步骤上补写结果与 usage。重启发现被标记为调用意图的 trace 步骤仍为 `output` 为空，即视为调用结果未知，补写 `output.usage_status=unknown` 与 `EXECUTOR_CRASH`，不得静默重放该调用。
- 已持久化的 token/成本按 trace 唯一键幂等汇总；未能持久化的用量标记为“待对账”，不得按 0 计费，也不得伪造精确成本。对账完成后回写作业与报告。
- 进程重启不自动创建重试作业，无论是否已有已完成行；其他作业级基础设施失败仍按 FR-BIZ-13 处理，旧 job 与 trace 保留。

---

---

## 3. Model Gateway

接口：`complete(messages, tools, budget, auth) -> {content, tool_calls, usage, model_version, provider_request_id, fallback}`。

| 能力 | 要求 |
|---|---|
| 超时 | 连接 10s、总 60s；行级预算优先 |
| 重试 | 429/5xx 最多 1 次；指数退避 |
| 熔断 | 连续失败打开；半开探测 |
| 限流/配额 | 按作业/数据域；超限排队或降级 |
| 路由 | 主模型 → 备模型（备模型可选）；未配置备模型时直接降级；记录路由与降级原因 |
| 成本 | 按 token/模型单价计算；归因到作业/行；与供应商 usage 对账 |
| 版本 | 模型版本 pin；请求日志记录 |

失败处理：主备均失败 → `MODEL_UNAVAILABLE`，不抛 5xx 给前端。

---

---

## 4. Tool Gateway

接口：`invoke(tool, args, auth, budget) -> observation`。

| 能力 | 要求 |
|---|---|
| 白名单 | 仅白名单工具（5 个基础 + 1 个可选语义）；非白名单不执行 |
| schema | 参数类型/长度/枚举校验 |
| 权限 | `module_verify:tool:<name>` |
| 超时 | 默认 5s |
| 重试 | 只读工具最多 1 次 |
| 幂等 | 相同 `(tool,args)` 去重 |
| 裁剪 | 结果上限 50 条；摘要回灌 |
| 审计 | 参数摘要、耗时、结果状态、trace_id、tool_version |

**Tool Registry（轻量）** 字段：

| 字段 | 说明 |
|---|---|
| `tool_id / name / version` | 工具标识与版本 |
| `description` | 给模型的用途说明 |
| `input_schema / output_schema` | 参数与返回契约 |
| `permission` | `module_verify:tool:<name>` |
| `timeout_ms` | 默认 5s |
| `status` | `active / deprecated` |
| `replaced_by` | 弃用后的替代工具 |
| `eval_report_ref` | 工具变更的评测报告 |

规则：只有 `active` 可被模型调用；工具 schema 变更必须附评测报告；作业快照记录工具版本；生产环境不做动态工具发现。

MCP 服务端复用同一 Tool Gateway 与工具契约，不复制业务逻辑；MCP 只暴露 `search_entity / lookup_lei / lookup_jurisdiction`，不暴露写入与判定工具。

---

---

## 5. Trace 与 Replay

Trace 必填字段见 [01-domain-model.md §2](./01-domain-model.md)。写入策略：每个步骤在外部调用前持久化调用意图，调用返回后立即补写结果、usage 与耗时；进入 EMIT 后写入最终 decision。trace 写入失败重试 1 次，仍失败 → `UNABLE + TRACE_WRITE_FAILED`。不使用仅在行结束时一次性落盘的 buffer，以支持最多 12 步执行与崩溃恢复。

重试与 trace：

- trace 唯一键：`(job_id, row_id, attempt_no, step_no)`；行结果记录最终的 `attempt_no/max_attempts/retry_reason`；
- 每次尝试独立写 trace，重试历史保留，不覆盖前一次；
- 成本/token 按 attempt 汇总到作业；行级只记最终 attempt 的结论；
- replay 默认取该行最大 `attempt_no` 的 trace 重放；历史 attempt 不作为 replay 输入。

Replay：

1. 校验版本快照（agent/prompt/model/tool/rule/index/embedding/data/dataset/trace_schema）；不一致 → 409 `REPLAY_MISMATCH`；
2. 按 `job_id, row_id, 最大 attempt_no, step_no` 读 trace；缺 trace → `UNABLE + TRACE_MISSING`；调用结果未知的 attempt 不得作为成功 replay 输入；
3. 用 trace 的 output/observation_digest 重建状态，不调模型/工具/嵌入/记忆；
4. 用同一规则重算，与 trace decision 字段级比对；
5. 不一致 → `UNABLE + REPLAY_MISMATCH`；
6. 作业断言：`model_calls=0`、`tool_calls=0`、`embedding_calls=0`。

---

## 6. 可观测

### 6.1 Trace

字段：`trace_id / job_id / row_id / step_no / phase / tool / tool_version / model_version / elapsed_ms / tokens / error_code / termination_reason`。

### 6.2 Metrics

成功率、P50/P95、token/行、成本、工具错误率、降级率、行级重试率/重试成功率、复核率、记忆命中率、RAG/文档 RAG 命中率、计划步数、badcase 归因覆盖率、迭代回归通过率、MCP 调用成功率/拒绝率。

### 6.3 轨迹指标

| 指标 | 定义 | 数据来源 |
|---|---|---|
| `tool_selection_accuracy` | 与金标期望工具一致的比例 | trace + 评测标注 |
| `tool_arg_accuracy` | 工具参数与金标一致的比例 | trace + 评测标注 |
| `steps_per_success` | 成功行平均步数 | trace |
| `unnecessary_call_rate` | 无新增候选/无决策影响的调用占比 | trace |
| `loop_rate` | 触发 `AGENT_LOOP_DETECTED` 的行占比 | trace |
| `termination_distribution` | 各终止原因分布 | trace |

---

### 6.4 遥测契约

| 指标 | 类型 | 单位 | 标签 |
|---|---|---|---|
| `verify_job_total` | counter | 次 | `status` |
| `verify_job_duration_ms` | histogram | ms | `status` |
| `verify_row_total` | counter | 次 | `verdict`、`reason_code` |
| `verify_row_retry_total` | counter | 次 | `reason_code`、`attempt_no` |
| `verify_model_tokens_total` | counter | token | `model_version` |
| `verify_cost_total` | counter | 元 | `model_version` |
| `verify_sse_lag_ms` | gauge | ms | `event_type` |

- trace span 字段：`trace_id / span_id / parent_span_id / name / status / attributes(job_id,row_id,attempt_no,tool)`；
- 日志字段：`level / ts / trace_id / job_id / row_id / attempt_no / event / error_code`；密钥与 PII 脱敏；
- 指标/日志/trace 统一带 `trace_id`，可通过 `job_id` 串联。

---

---

## 7. 可观测与评测

| 能力 | 内容 |
|---|---|
| Trace | agent/model/tool/retrieval/decision/human 全链路 |
| Metrics | 成功率、P50/P95、token/行、成本、工具错误率、降级率、记忆/RAG 命中率、计划步数 |
| 轨迹指标 | 工具选择准确率、参数准确率、步数效率、无效调用率、循环率、终止原因分布 |
| 离线评测 | 真实分层集 + 注入集 + 对抗集 + RAG/记忆评测；固定版本与种子 |
| 消融 | lexical-only / +model / +semantic / +memory 同集对比 |
| 失败注入 | 模型 429/超时、工具错误、索引不可用、trace 写失败 |
| 回归门禁 | 错配 0；召回降 ≤2pp；成本/P95 升 ≤10%；不达标阻断发布 |
| 效果迭代 | badcase 归因分布、改动清单、回归结果、前后对比；留出集防过拟合 |
| 文档 RAG | recall@k、citation_hit_rate、no_citation_rate；关闭时零调用 |
| MCP | 调用成功率、拒绝率、限流触发、平均耗时 |
| 红队 | 注入、越权、数据外泄、工具滥用 |
| 告警/SLO | 设计预留，本期不实现 |
| Shadow | 设计预留，本期不实现 |

**标准栈映射**：指标经 OpenTelemetry SDK 导出到 Prometheus，trace 经 OTLP 导出到 Tempo/Jaeger，日志结构化进 Loki，Grafana 统一看板；告警/SLO 仍为设计预留，但指标导出协议首期落地。

---

---

### 7.1 告警与 SLO

设计预留，本期不实现。基础健康检查、错误日志、错误码仍必须符合工程规范。

### 7.2 缓存策略（Redis）

| 项 | 规则 |
|---|---|
| 用途 | 会话/令牌（底座）、限流计数、SSE 连接辅助、热点只读缓存（版本快照、规则条款、工具 schema、文档元数据） |
| 不缓存 | 行结果判定、trace、模型输出作为判定依据；避免缓存导致 replay 不可复算 |
| Key | `verify:{env}:{domain}:{id}:{version}`，版本入 key；禁止无版本 key |
| TTL | 版本/规则/工具 schema 300s；文档元数据 60s；限流计数按窗口；会话走底座 |
| 失效 | 版本发布/配置变更主动删 `verify:{env}:meta:*`；索引切换后删旧 `index_version` key；不靠全库 SCAN |
| 降级 | Redis 不可用时只读缓存 miss 回源数据库；限流降级为进程内计数；不阻断主链路 |
| 一致性 | 只缓存只读数据；写路径先写库再删 key；不使用通配删除做业务失效 |

---
