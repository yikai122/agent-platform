# 批次执行与规则判定设计

> 对应需求：[requirements.md](../requirements.md) v5.2。本文定义最小批处理流程，不引入生产调度、SSE、分布式恢复或复核队列。

## 1. 执行目标

一次运行完成以下事情：

1. 读取固定样本集；
2. 对每行执行确定性基线；
3. 仅对未达 AUTO 的困难样本执行 Agent 增强；
4. 由规则内核产出最终结论；
5. 保存结果、Trace 和用量；
6. 输出可评测的版本化结果。

## 2. 运行状态

### 2.1 批次状态

```text
PENDING → RUNNING → COMPLETED
                  → FAILED
                  → CANCELLED
```

约束：

- 终态不再修改；
- 失败必须记录失败阶段和原因；
- 取消后不再发起新的模型或工具调用；
- 重跑生成新的运行标识，不覆盖旧结果。

### 2.2 行状态

```text
PENDING → BASELINE_DONE → AGENT_RUNNING → DECIDED
                                  ↓
                            BASELINE_KEPT
```

降级行使用 `BASELINE_KEPT`，仍必须有最终 verdict 和原因码。

### 2.3 不引入的状态

本期不引入：

- `RETRYING` 作业状态；
- 复核队列状态；
- Shadow 状态；
- 审批状态；
- 在线灰度状态。

## 3. 单行处理流程

```text
InputRow
  ↓
validate input
  ↓
normalize name
  ↓
recall lexical candidates
  ↓
rank candidates
  ↓
rule decision
  ├─ AUTO → emit final result
  └─ MULTI/UNABLE → Agent enhance
                      ↓
              merge candidates
                      ↓
              rule decision(recompute)
                      ↓
                 final result
```

## 4. 输入校验

| 情况 | 处理 |
|---|---|
| 缺少公司名 | `UNABLE + INPUT_NAME_MISSING` |
| 名称仅为空白 | 同缺少公司名 |
| LEI 格式异常 | 记录质量问题，不使用异常 LEI 作为 AUTO 依据 |
| 辖区缺失 | 不直接失败，但不得在缺少必要辖区证据时 AUTO |
| 重复行 | 按 `row_id` 保留，不静默丢弃 |
| 编码异常 | 明确失败，不静默替换为乱码 |

## 5. 名称归一化

归一化至少处理：

- Unicode 规范化；
- 大小写；
- 首尾空白；
- 标点与全半角；
- 常见公司后缀；
- 国家/辖区代码规范化。

约束：

- 保留原始名称；
- 归一化规则版本化；
- 不得用归一化结果覆盖证据字段。

## 6. 候选召回

### 6.1 词法召回

最小实现可使用：

- LEI 精确匹配；
- 归一化名称精确匹配；
- 前缀或索引键召回；
- 模糊匹配补充候选。

### 6.2 候选约束

- 候选必须来自固定参考快照；
- 同 LEI 去重；
- 保留来源和命中依据；
- 候选数量超过上限时记录 `CANDIDATE_OVERFLOW`；
- 无候选时记录 `NO_CANDIDATE`。

## 7. 候选排序

排序特征可包括：

- 名称精确度；
- Token 重合度；
- 编辑距离；
- 辖区一致性；
- LEI 精确命中；
- 数据源状态。

约束：

- 分数必须可解释；
- 保存最高分与次高分差；
- 排序规则版本化；
- 阈值与分差在实验前确定，不在留出集上反复调整。

## 8. 规则判定

### 8.1 AUTO

必须同时满足：

- 唯一候选；
- LEI 明确；
- 辖区一致；
- 必要字段完整；
- 数据源状态可用（提供时）；
- 分数达到 AUTO 阈值；
- 分差达到要求。

### 8.2 MULTI

满足以下任一情况：

- 有多个可靠候选；
- 最高分达到 MULTI 阈值但未满足 AUTO；
- 证据不完整但存在合理候选。

### 8.3 UNABLE

满足以下任一情况：

- 无候选；
- 最高分过低；
- 辖区冲突且无法可靠判断；
- 输入信息不足；
- 数据源不可用；
- Agent 失败且无有效基线。

## 9. Agent 增强入口

只有以下行进入 Agent：

- 基线结论不是 AUTO；
- 输入包含可供搜索的信息；
- 数据源可用；
- 剩余预算允许。

以下行不进入 Agent：

- 基线已 AUTO；
- 输入缺名称；
- 数据源不可用；
- 实验配置关闭 Agent。

## 10. Agent 结果合并

Agent 返回的候选按以下规则处理：

1. 校验候选结构；
2. 回到参考快照核验 LEI 和辖区；
3. 与词法候选去重；
4. 保留候选来源；
5. 重新排序；
6. 重新执行规则判定。

Agent 不能直接修改最终 verdict。

## 11. 失败与降级

| 失败 | 处理 |
|---|---|
| 模型不可用 | 保留基线，记录 `MODEL_UNAVAILABLE` |
| 工具超时 | 记录 `TOOL_TIMEOUT`，可有限重试 |
| 工具错误 | 记录 `TOOL_ERROR`，可有限重试 |
| 输出不合法 | 记录 `AGENT_OUTPUT_INVALID`，拒绝输出 |
| 超步数 | 记录 `AGENT_STEP_LIMIT_REACHED` |
| 超预算 | 记录 `AGENT_BUDGET_EXHAUSTED` |
| 检测到循环 | 记录 `AGENT_LOOP_DETECTED` |
| 数据质量冲突 | 记录 `DATA_QUALITY_CONFLICT` |

核心不变量：

> Agent 增强失败不得把已有有效基线结果劣化为更差结论。

## 12. 结果输出

每行最终结果至少包含：

- `row_id`；
- 原始名称与归一化名称；
- 候选及来源；
- 匹配 LEI、名称、辖区；
- 分数与分差；
- 最终 verdict；
- 原因码；
- 规则、数据、样本版本；
- 是否使用 Agent；
- Trace 标识；
- 成本、时延、终止原因。

## 13. 批次产物

一次运行至少产出：

```text
runs/<run_id>/
├── manifest.json          # 版本与配置
├── input_rows.jsonl       # 输入样本
├── baseline_results.jsonl # 基线结果
├── agent_runs.jsonl       # Agent 运行与工具调用
├── traces.jsonl           # Trace 事件
├── final_results.jsonl    # 最终结果
└── summary.json           # 汇总指标
```

具体文件名可调整，但契约见 [06-io-contracts.md](./06-io-contracts.md)。

## 14. 需求追溯

| 需求 | 设计落点 |
|---|---|
| FR-BASE-01~06 | 归一化、召回、排序、判定、结果保存、同集对照 |
| FR-AGT-01~10 | Agent 入口、合并、终止与降级 |
| FR-TRACE-01~05 | 行结果、Trace 与静态回放 |
| FR-DATA-01~07 | 输入、快照、样本与版本 |
| 业务定义 | 三档结论、AUTO 门槛、原因码、依据字段 |
