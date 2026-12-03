# 领域模型与文件产物设计

> 对应需求：[requirements.md](../requirements.md) v5.2。本文定义逻辑实体和最小文件产物，不强制数据库表结构。

## 1. 建模原则

- 以实验可复现为中心，不以业务数据库设计为中心；
- 每个实体都有明确标识、版本和来源；
- 结果、Trace、报告可独立持久化；
- 可使用 JSON、JSONL、CSV 或 SQLite，但契约保持稳定；
- 不要求 Alembic 迁移，不要求在线数据库。

## 2. 核心实体

| 实体 | 用途 | 关键标识 |
|---|---|---|
| `DatasetSnapshot` | GLEIF 参考数据快照 | `data_version` |
| `SampleSet` | 输入样本、真值、调试/留出划分 | `dataset_version` |
| `InputRow` | 单行待核验输入 | `row_id` |
| `BaselineResult` | 无 Agent 的候选与判定 | `baseline_id` |
| `AgentRun` | 单行 Agent 增强过程 | `agent_run_id` |
| `ToolCall` | 单次工具调用 | `tool_call_id` |
| `TraceEvent` | Agent 执行事件 | `event_id` |
| `Decision` | 规则内核最终判定 | `decision_id` |
| `EvalReport` | 基线与 Agent 对照报告 | `eval_report_id` |
| `Badcase` | 失败样本与归因 | `badcase_id` |
| `ChangeRecord` | 针对 badcase 的改动 | `change_id` |
| `RegressionReport` | 改动后的回归结果 | `regression_report_id` |
| `DemoCase` | 面试展示样例 | `demo_case_id` |

## 3. DatasetSnapshot

### 3.1 字段

| 字段 | 说明 |
|---|---|
| `data_version` | 快照版本 |
| `source` | GLEIF 官方来源 |
| `acquired_at` | 获取日期 |
| `snapshot_id` | 发布标识或文件哈希 |
| `checksum` | 文件校验和 |
| `record_count` | 记录数 |
| `fields` | 可用字段列表 |
| `license_note` | 许可与限制 |
| `quality_report` | 缺失、重复、异常统计 |

### 3.2 约束

- 无来源和校验和不得进入主实验；
- 不同快照不得混用而不记录；
- 数据质量问题必须进入报告，不得静默清洗。

## 4. SampleSet

### 4.1 字段

| 字段 | 说明 |
|---|---|
| `dataset_version` | 样本集版本 |
| `split` | `dev` / `holdout` |
| `sample_type` | clear/variant/ambiguous/low_info/no_match/country_conflict |
| `source_type` | real/derived/synthetic |
| `truth_status` | positive/negative/uncertain |
| `truth_basis` | 真值依据 |
| `construction_note` | 构造方式 |
| `data_version` | 关联参考快照 |

### 4.2 约束

- 留出集不得用于 Prompt 和阈值调试；
- 合成样本必须显式标记；
- 模糊样本不得强行标为正例或负例；
- 样本变更必须生成新版本。

## 5. InputRow

| 字段 | 说明 |
|---|---|
| `row_id` | 样本内唯一标识 |
| `raw_name` | 原始公司名 |
| `normalized_name` | 归一化名称 |
| `country` | 可选辖区 |
| `lei` | 可选 LEI |
| `metadata` | 与实验有关的必要字段 |

约束：

- `row_id` 在同一 `dataset_version` 内唯一；
- 原始字段不得被归一化结果覆盖；
- 模型上下文只使用必要字段。

## 6. Candidate

| 字段 | 说明 |
|---|---|
| `lei` | 候选 LEI |
| `name` | 候选名称 |
| `jurisdiction` | 候选辖区 |
| `status` | 数据源状态 |
| `score` | 排序分数 |
| `source` | lexical/model/tool 等来源 |
| `evidence` | 命中依据 |
| `rank` | 候选排名 |

约束：

- 候选必须能回到参考快照；
- 同 LEI 候选应去重并保留来源；
- 模型生成的候选不能跳过规则核验。

## 7. BaselineResult

| 字段 | 说明 |
|---|---|
| `baseline_id` | 唯一标识 |
| `row_id` | 输入行 |
| `candidates` | 候选列表 |
| `verdict` | AUTO/MULTI/UNABLE |
| `reason_code` | 原因码 |
| `score` | 最高分 |
| `margin` | 最高与次高分差 |
| `rule_version` | 规则版本 |
| `data_version` | 数据版本 |
| `elapsed_ms` | 基线耗时 |

约束：

- 不调用模型和外部工具；
- 同输入、同规则、同数据必须得到一致结果；
- 作为 Agent 降级基线保留。

## 8. AgentRun 与 ToolCall

### 8.1 AgentRun

| 字段 | 说明 |
|---|---|
| `agent_run_id` | 唯一标识 |
| `row_id` | 输入行 |
| `baseline_id` | 增强前基线 |
| `agent_version` | Agent 版本 |
| `prompt_version` | Prompt 版本 |
| `model_version` | 模型版本 |
| `status` | running/completed/failed/timeout/budget_exhausted |
| `termination_reason` | 终止原因 |
| `total_tokens` | 总 token |
| `total_cost` | 总成本 |
| `elapsed_ms` | 总耗时 |

### 8.2 ToolCall

| 字段 | 说明 |
|---|---|
| `tool_call_id` | 唯一标识 |
| `agent_run_id` | 所属 Agent 运行 |
| `step_no` | 步骤号 |
| `tool_name` | 工具名 |
| `tool_version` | 工具版本 |
| `args_digest` | 参数摘要或哈希 |
| `result_digest` | 结果摘要或哈希 |
| `status` | allowed/denied/timeout/error/success |
| `elapsed_ms` | 耗时 |
| `tokens` | 相关用量 |

约束：

- 非白名单工具不得执行；
- 参数和结果必须可追溯；
- 敏感信息不得进入摘要。

## 9. TraceEvent

| 字段 | 说明 |
|---|---|
| `event_id` | 唯一标识 |
| `trace_id` | 所属 Trace |
| `row_id` | 输入行 |
| `step_no` | 步骤号 |
| `phase` | context/model/tool/decision/termination |
| `event_type` | 事件类型 |
| `payload` | 结构化事件内容 |
| `created_at` | 时间 |

约束：

- 执行事实与自然语言解释分开；
- Trace 不包含密钥和不必要的个人信息；
- Trace 结构有版本号。

## 10. Decision

| 字段 | 说明 |
|---|---|
| `decision_id` | 唯一标识 |
| `row_id` | 输入行 |
| `verdict` | 最终结论 |
| `reason_code` | 原因码 |
| `matched_lei` | 匹配 LEI |
| `matched_name` | 匹配名称 |
| `matched_jurisdiction` | 匹配辖区 |
| `score` | 分数 |
| `margin` | 分差 |
| `candidate_source` | 候选来源 |
| `rule_version` | 规则版本 |
| `data_version` | 数据版本 |
| `dataset_version` | 样本版本 |
| `trace_id` | Trace 标识 |
| `agent_used` | 是否使用 Agent |
| `termination_reason` | Agent 终止原因 |
| `decided_at` | 判定时间 |

## 11. 评测与迭代实体

### 11.1 EvalReport

至少包含：

- 报告版本与时间；
- 数据、样本、规则、Prompt、模型、Agent 版本；
- 样本量与分组样本量；
- 基线与 Agent 指标；
- 收益样本和退化样本；
- 成本、时延、调用次数；
- 失败注入结果；
- 结论与限制。

### 11.2 Badcase

至少包含：

- `badcase_id`；
- 样本与 Trace 引用；
- 期望值、实际值；
- 原因码；
- 归因类别；
- 发现阶段；
- 状态。

### 11.3 ChangeRecord

至少包含：

- `change_id`；
- 关联 badcase；
- 改动内容；
- 预期改善指标；
- 改动前后版本；
- 回归报告引用。

### 11.4 RegressionReport

至少包含：

- 改动前后版本；
- 同集指标；
- 修复样本；
- 新增退化；
- 成本变化；
- 结论。

## 12. 实体关系

```text
DatasetSnapshot 1 ── N SampleSet
SampleSet       1 ── N InputRow
InputRow        1 ── 1 BaselineResult
BaselineResult   1 ── 0..1 AgentRun
AgentRun        1 ── N ToolCall
AgentRun        1 ── N TraceEvent
InputRow        1 ── 1 Decision
Decision        1 ── 0..1 Trace
EvalReport      N ── N InputRow（通过结果引用）
Badcase         N ── 1 InputRow
ChangeRecord    N ── N Badcase
RegressionReport 1 ── 1 ChangeRecord
```

## 13. 生命周期与保留

- 原始公开数据和结果文件保留到项目验收完成；
- 留出集和报告一旦发布，不得静默覆盖；
- 新实验生成新版本目录；
- badcase 和回归报告只追加；
- 包含密钥或敏感信息的内容不得进入任何实体。
