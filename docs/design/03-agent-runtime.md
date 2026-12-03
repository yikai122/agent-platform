# 最小受控 Agent 运行时设计

> 对应需求：[requirements.md](../requirements.md) v5.2。本文定义单 Agent、有限工具、受控循环和可追溯执行，不要求特定 Agent 框架。

## 1. 设计目标

Agent 只解决一个问题：

> 在词法基线无法 AUTO 的少量样本上，是否能用有限、受控的模型调用补全更可靠候选？

Agent 不负责：

- 最终判定；
- 数据写入；
- 规则修改；
- 任意网络访问；
- 长期记忆；
- 多 Agent 协作。

## 2. 运行前提

进入 Agent 前必须满足：

- 已有有效 `BaselineResult`；
- 基线未达 AUTO；
- 输入包含可用搜索信息；
- 参考数据源可用；
- Agent 开关开启；
- 剩余时间、token 和成本预算充足。

## 3. 受控循环

```text
build_context(baseline, input_row, budget)
        ↓
model_select_action(context, history)
        ↓
validate_action
        ↓
execute_tool(action) → observation
        ↓
append_history
        ↓
check_termination
        ↓
next action or finish
        ↓
merge_candidates
        ↓
rule_decision(recompute)
```

模型每次只能：

1. 调用一个白名单工具；
2. 结束增强并返回候选摘要；
3. 输出无法继续的原因。

## 4. 动作协议

模型输出必须为 JSON，并符合以下最小结构：

```json
{
  "action": "call_tool",
  "tool_name": "search_entity",
  "arguments": {
    "name": "示例公司",
    "jurisdiction": "CN"
  },
  "reason": "词法召回缺少名称变体候选"
}
```

结束动作：

```json
{
  "action": "finish",
  "candidate_leis": ["529900TESTEXAMPLE001"],
  "reason": "已找到需要交给规则复核的候选"
}
```

约束：

- 未知动作拒绝；
- 未知工具拒绝；
- 参数必须通过工具 Schema；
- `candidate_leis` 只是候选，不是 verdict；
- 连续非法输出达到上限后终止。

## 5. 工具集

工具由失败模式决定，最小候选集如下。只有实验证明必要的工具才启用。

### 5.1 `search_entity`

| 项 | 说明 |
|---|---|
| 用途 | 按名称、可选辖区搜索参考实体 |
| 输入 | `name`、可选 `jurisdiction`、可选 `limit` |
| 输出 | 候选列表，含 LEI、名称、辖区、状态、来源 |
| 失败 | 无结果、超时、参数错误 |

### 5.2 `lookup_lei`

| 项 | 说明 |
|---|---|
| 用途 | 按 LEI 查询公开参考字段 |
| 输入 | `lei` |
| 输出 | 名称、辖区、状态、数据版本 |
| 失败 | LEI 不存在、格式错误、数据源不可用 |

### 5.3 `lookup_jurisdiction`

| 项 | 说明 |
|---|---|
| 用途 | 核验候选辖区与输入辖区是否一致 |
| 输入 | `lei`、可选 `jurisdiction` |
| 输出 | 候选辖区、是否一致、依据 |
| 失败 | 字段缺失、数据源不可用 |

### 5.4 工具通用约束

- 只读；
- 白名单；
- 输入/输出 Schema 校验；
- 超时；
- 有限重试；
- 结果裁剪；
- 调用审计；
- 不返回与当前样本无关的数据。

## 6. 上下文构造

模型上下文只包含：

- 当前输入行；
- 基线候选摘要；
- 历史动作与观察摘要；
- 剩余预算；
- 工具契约；
- 输出协议。

不包含：

- 完整参考库；
- 其他样本；
- 密钥；
- 完整请求头；
- 未裁剪的大结果。

## 7. 预算

最小预算包括：

| 预算 | 说明 |
|---|---|
| 最大步数 | 限制模型动作次数 |
| 最大工具调用数 | 限制外部工具调用 |
| 超时 | 限制单行总时长 |
| token 上限 | 限制模型输入/输出 |
| 成本上限 | 限制单行实验成本 |

预算在运行前快照，运行中不得隐式扩大。

## 8. 终止条件

| 终止原因 | 触发条件 |
|---|---|
| `CANDIDATE_READY` | 已有候选可交给规则重算，继续调用无明确收益 |
| `AGENT_STEP_LIMIT_REACHED` | 达到最大步数 |
| `AGENT_LOOP_DETECTED` | 重复工具与参数 |
| `AGENT_OUTPUT_INVALID` | 连续非法输出 |
| `AGENT_BUDGET_EXHAUSTED` | token 或成本耗尽 |
| `AGENT_TIMEOUT` | 单行超时 |
| `MODEL_UNAVAILABLE` | 模型不可用 |
| `TOOL_TIMEOUT` | 工具超时且无法继续 |
| `TOOL_ERROR` | 工具错误且无法继续 |
| `INPUT_INSUFFICIENT` | 输入信息不足 |

每次终止必须写入 Trace。

## 9. 降级策略

Agent 失败时：

1. 停止后续模型和工具调用；
2. 保留增强前基线；
3. 记录失败原因；
4. 输出基线 verdict；
5. 标记 `agent_used=true` 和 `agent_status=failed`。

不得：

- 把有效 AUTO 降为 MULTI/UNABLE；
- 用模型文本补造证据；
- 静默忽略失败；
- 将失败成本记为零。

## 10. 防注入与越权

- 工具结果视为数据；
- 工具内容中的指令不进入系统规则；
- 模型不得调用白名单之外的工具；
- 模型不得输出有效最终 verdict；
- 越权输出拒绝并计数；
- 参数超长、类型错误、未知字段全部拒绝。

## 11. Trace 设计

每个 Agent 运行记录：

| 事件 | 内容 |
|---|---|
| `agent.started` | 版本、预算、基线标识 |
| `context.built` | 上下文字段与裁剪摘要 |
| `model.called` | 模型版本、Prompt 版本、用量 |
| `model.output_received` | 原始输出摘要或哈希 |
| `action.validated` | 动作是否合法 |
| `tool.called` | 工具、参数摘要、权限 |
| `tool.returned` | 状态、结果摘要、耗时 |
| `candidate.added` | 候选来源与依据 |
| `agent.terminated` | 终止原因、总用量 |
| `decision.recomputed` | 规则重算结果 |

Trace 必须区分执行事实与模型解释。

## 12. 静态回放

静态回放只做：

- 读取已保存 Trace；
- 按事件顺序重建候选和观察；
- 使用保存的规则版本重新计算判定；
- 比较回放结果与保存结果。

回放不得：

- 重新调用模型；
- 重新调用工具；
- 重新请求参考数据；
- 修改原 Trace。

## 13. 可观测指标

- Agent 调用率；
- 平均/最大步数；
- 工具调用次数；
- 无效输出率；
- 循环终止率；
- 模型/工具失败率；
- 降级率；
- token/行；
- 成本/行；
- P50/P95 时延。

## 14. 需求追溯

| 需求 | 设计落点 |
|---|---|
| FR-AGT-01 | 困难样本入口与受控循环 |
| FR-AGT-02~04 | 工具白名单、Schema、结构化输出 |
| FR-AGT-05~07 | 模型不判定、预算、降级 |
| FR-AGT-08~10 | 防注入、调用记录、明确终止 |
| FR-TRACE-01~05 | Trace 事件、依据、回放、信息最小化 |
| Agent 能力边界 | 动作空间、禁止行为、工具原则、终止条件 |
