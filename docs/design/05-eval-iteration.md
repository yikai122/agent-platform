# 05 评测与效果迭代

> 来源：HLD §6.3、§6.7、§6.9；LLD §14。
> 上位：[architecture.md](../architecture.md)｜相关：[02-job-lifecycle.md](./02-job-lifecycle.md)、[04-rag-memory.md](./04-rag-memory.md)｜索引：[README.md](./README.md)

---

## 1. 数据与评测流程

```text
离线：GLEIF 快照 → 数据清单（来源/版本/校验和/记录数/负责人）
      → 归一化 → 词法索引 →（可选）embedding 索引
      → 真值/标注/复核 → 固定评测集（L1/L2/L3/注入/对抗）
在线：作业引用数据清单与索引版本 → 逐行判定 → trace
评测：同数据同版本 → baseline / +model / +semantic / +memory
      → 端到端指标 + 轨迹指标 + 消融 + 失败注入
      → 版本化评测报告
```

- 主集真实数据；合成数据单独标记；
- 评测报告绑定数据版本、索引版本、规则/模型/prompt/tool 版本；
- 同版本必须可复跑；
- 迭代：badcase → 归因 → 改动 → 回归 → 对比，见 §2。

---

## 2. 效果迭代闭环概览

```text
采集：评测失败 / 人工改判 / UNABLE 抽样 / 低分候选
  → badcase（来源、row/trace、期望/实际、状态）
归因：data / recall / tool / prompt / rule / threshold / model
  → 归因结果 + 人工复核
改动：prompt / 工具 / 规则 / 阈值 / 模型
  → 改动登记（关联 badcase、预期影响、责任人）
回归：同集 + 固定种子 + 留出集
  → 门禁（错配 0、召回降 ≤2pp、成本/P95 升 ≤10%）
对比：改动前后质量 / P95 / token/行 / 成本/行
  → 迭代报告（版本化，可一键复跑）
```

约束：

- 迭代只改候选质量与策略，不改判定权；判定仍由规则内核产出；
- 回归必须使用未参与调参的留出集，防止过拟合；
- 未通过门禁的改动不得标记生效，不进入正式作业快照；
- 迭代报告是发布前置证据，与评测报告同属可复现产物；
- 迭代闭环复用 trace 与评测数据，不引入新框架、不新增外部依赖。

---

## 3. Shadow（设计预留）

- 候选版本在后台跑同一批数据；
- 结果写 `verify_shadow_run`，不写正式 `verify_row/verify_trace`；
- 输出差异报告：结论差异、召回、时延、成本；
- 不影响线上结论；本期不实现。

---

## 4. 评测

### 4.1 数据清单

`verify_dataset` 必填：`dataset_id / source / version / snapshot_path / checksum / record_count / truth_source / labeler / reviewer / license / status / created_time`。

规则：

- 主集真实数据；合成数据单独标记，不混入主集；
- 数据清单可回指 GLEIF 快照与人工别名来源；
- 作业/行/评测报告必须引用 `dataset_id/dataset_version`；
- 缺失数据版本 → `DATA_VERSION_MISSING`。

### 4.2 离线评测

- 数据集：L1 原名、L2 变形、L3 跨语言/词序、注入集、对抗集；
- 指标：准确率、召回率、错配率、UNABLE 率、P95、token/行、成本；
- 版本固定：agent/prompt/model/tool/rule/index/embedding/data/dataset；
- 报告落 `eval/reports/<version>.json`。

### 4.3 轨迹评测

- 从 trace 提取工具选择、参数、步数、无效调用、循环、终止原因；
- 与金标标注比对，按 L1/L2/L3 分组；
- 报告不得用人工估算替代 trace 数据。

### 4.4 消融实验

- 配置：lexical-only / +model / +semantic / +memory；
- 同一数据集、同一数据版本、同一评测集；
- 输出质量、P95、token/行、成本/行；
- 结论必须可复跑。

### 4.5 失败注入

- 模型 429/超时、工具错误、索引不可用、trace 写失败；
- 验证降级码、错误率、接口不 5xx；
- 报告留痕。

### 4.6 回归门禁

门禁数值以 [requirements.md](../requirements.md) 的 FR-EVAL-02 为唯一真源：

- 错配必须为 0；
- 召回率相对基线下降不超过 2pp；
- 成本与 P95 相对基线上升不超过 10%；
- 阈值可按配置收紧，不得在没有需求变更的情况下放宽；
- 不达标阻断发布。

### 4.7 红队

提示注入、工具滥用、越权 verdict、数据外泄、记忆污染、索引投毒。

### 4.8 RAG 与记忆评测指标

| 指标 | 定义 | 目标 |
|---|---|---|
| `recall@k` | 正确实体出现在 Top-K 的比例 | 按评测集基线，不得下降 |
| `MRR` | 正确实体排名倒数的均值 | 按基线，不得下降 |
| `citation_hit_rate` | 回答引用能定位到正确规则/行的比例 | 越高越好；无引用即未命中 |
| `no_citation_rate` | 无有效引用仍给出答案的比例 | 0 |
| `memory_hit_rate` | 记忆命中行占比 | 按基线，仅作观察 |
| `memory_precision` | 记忆命中候选中正确的比例 | 不得低于规则基线 |
| `revocation_latency` | 撤销记忆到不再命中的时间 | 下一次检索生效 |
| `pollution_rate` | 未审批/错误记忆写入比例 | 0 |
| `semantic_latency_p95` | 语义召回额外 P95 | ≤500ms |

规则：RAG 与记忆指标均纳入评测；语义召回关闭时相关指标记 0 调用，不参与分母。首期目标：文档集 `recall@5 ≥0.80`、`citation_hit_rate ≥0.90`、`no_citation_rate = 0`；未达标不阻断主链路，但报告必须标注。

### 4.9 效果迭代闭环

**badcase 采集**：

- 来源：`eval / override / unable / low_score`；
- 必填：`source / job_id / row_id / trace_id / expected / actual / created_time`；
- 人工改判自动写入一条 `source=override` 的 badcase 候选，状态 `open`。

**归因**：

- 闭集：`data / recall / tool / prompt / rule / threshold / model`；
- 归因可人工修正，修正留审计；未归因 badcase 不得进入改动登记。

**改动登记与回归**：

```jsonc
{
  "change_id": "chg-20261202-01",
  "change_type": "prompt",
  "change_scope": { "prompt_version": "p7" },
  "badcase_ids": ["bc-001", "bc-007"],
  "expected_impact": "L3 跨语言召回提升",
  "owner_id": 12,
  "baseline_versions": { "prompt_version": "p6", "rule_version": "r1" },
  "candidate_versions": { "prompt_version": "p7", "rule_version": "r1" },
  "status": "draft"
}
```

- 回归必须同集、固定种子、使用留出集；
- 门禁同 §4.6：错配 0、召回降 ≤2pp、成本/P95 升 ≤10%；
- 未通过 → `failed`，不得进入正式作业快照；通过 → `passed`，人工确认后 `active`。

**迭代报告**：

字段：`report_id / iteration_id / attribution_stats / change_list / regression / comparison / conclusion / report_path`。

- `comparison` 至少含改动前后：准确率、召回、错配、UNABLE 率、P95、token/行、成本/行；
- 报告绑定前后版本快照与数据集版本；
- 一键复跑命令与评测命令一致，结论必须来自真实数据。

**模型/Prompt A/B**：

- 离线 A/B：同数据集、同数据版本、固定种子，按 `experiment_id` 同时跑 baseline/candidate；
- 在线 A/B：作业级稳定分流，`hash(job_id + experiment_id) % 100` 落入 variant；同一作业不混用版本；
- 记录 `experiment_id / variant / assignment_key / sample_size`；复用 `verify_iteration` 的实验字段，不单独建表；
- 门禁同 §4.6；样本量不足或错配 >0 不给结论；
- A/B 结果进迭代报告，不改变判定权。

### 4.10 文档 RAG 与 MCP 评测

| 项 | 指标/判据 | 要求 |
|---|---|---|
| 文档召回 | `recall@k`、`MRR` | 不低于基线；首期目标 recall@5 ≥0.80；关闭时不参与分母 |
| 引用 | `citation_hit_rate`、`no_citation_rate` | citation_hit_rate ≥0.90；no_citation_rate=0；无有效引用必须返回未命中 |
| 隔离 | 文档 RAG 开/关 | 判定结果完全一致；AUTO 数不增加 |
| 索引 | 重建/回滚 | 重建期间旧索引可查；切换原子 |
| MCP 契约 | `tools/list`、`tools/call` | schema 与内部契约一致；版本不兼容返回明确错误 |
| MCP 安全 | 鉴权/限流/越权 | 无 token 401；越权 403；超限 429 |
| MCP 隔离 | 服务不可用 | 主链路作业不受影响 |

### 4.11 评测协议

- **样本量**：L1/L2/L3 各 ≥100；注入集 ≥100；对抗集 ≥50；主集真实数据；
- **置信区间**：比例指标给 95% Wilson 区间；前后对比必须说明区间是否重叠，不重叠才可下结论；
- **固定版本**：数据/索引/规则/模型/prompt/tool 版本与随机种子全部固定；
- **LLM-as-judge**：仅作辅助指标，需与 ≥50 条人工标注校准并报告一致率；不得替代人工真值；
- **可复现**：报告记录数据校验和、版本快照、运行命令 hash；
- **结论门槛**：样本不足、错配 >0 或区间重叠时不给“提升/下降”结论。

---
