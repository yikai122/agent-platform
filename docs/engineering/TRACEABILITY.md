# 规格与交付证据追溯

> 本文件定义追溯方法，不继承旧任务进度，也不依据现有代码推断完成状态。
> 当前行为以 `openspec/specs/` 为准；目标增量以相应活动变更的 delta specs 为准。当前主规格尚未同步，以下入口指向 `establish-verify-specifications` 的九份目标规格，不表示已实施。
> 测试方法见 [TESTING](./TESTING.md)，运行与证据采集见 [RUNBOOK](./RUNBOOK.md)，流程见 [WORKFLOW](./WORKFLOW.md)。

## 1. 追溯链

```text
capability
  → Requirement
  → Scenario
  → change / tasks
  → 测试或操作
  → 真实输出与证据
  → 独立审查与对账
  → 主规格与归档
```

当前契约不使用旧需求编号作为主键。历史归档保留原编号，仅用于理解迁移来源；当前测试、PR 和交付说明统一使用 `capability → Requirement → Scenario` 定位。

## 2. 记录方式

每项验收证据至少记录：

| 字段 | 内容 |
|---|---|
| capability | 能力目录名，如 `entity-verification` |
| Requirement | 规格中的 Requirement 标题 |
| Scenario | 规格中的 Scenario 标题 |
| change / task | 对应活动变更与实际 task，或已交付的主规格/稳定归档路径；文档迁移任务不能充当业务实施证据 |
| 测试或操作 | 测试文件、测试用例、命令或 RUNBOOK 步骤 |
| 环境与版本 | 数据、样本、规则、Prompt、模型、Agent 等适用版本 |
| 实际结果 | 退出码、关键输出、结果文件或走查记录 |
| 证据位置 | 可复核链接；敏感原始产物不进入公开仓库 |
| 审查状态 | 未审查、通过、有阻断问题、已关闭 |
| 未覆盖项 | 未执行或不适用的范围与原因 |

不得仅因为文档存在、task 已勾选或 change 已归档而把运行证据标记为“已具备”。

## 3. 当前能力映射

以下表格是规格与证据的定位索引，不承担流程、任务或完成状态。当前尚无业务实施验收证据；后续按原生变更的实际产物更新链接，不从已有文档反推功能完成。

| capability | 目标规格入口 | Requirement 定位示例 | 主要证据 |
|---|---|---|---|
| `reference-data` | [reference-data](../../openspec/changes/establish-verify-specifications/specs/reference-data/spec.md) | 公开参考数据边界；参考数据质量检查；样本分层与留出集；真值来源可追溯；真值判定边界；合成样本显式标记；数据与规则版本固定 | 数据清单、质量报告、样本划分、真值说明、manifest |
| `entity-verification` | [entity-verification](../../openspec/changes/establish-verify-specifications/specs/entity-verification/spec.md) | 名称归一化；候选召回；候选排序；三档风险判定；原因码契约；基线结果保存；同集基线对照；AUTO 证据门槛 | 基线结果、原因码表、字段完整性、门槛边界测试 |
| `controlled-agent` | [controlled-agent](../../openspec/changes/establish-verify-specifications/specs/controlled-agent/spec.md) | 困难样本受控增强；受控循环；Function calling 动作协议；工具白名单；工具只读与变更隔离；工具结果规范化与截断；上下文窗口管理；结构化判定输出；判定与执行隔离；执行预算；受控降级；可审计终止 | Agent Trace、协议关联、Observation 与窗口边界、失败注入、降级记录 |
| `trace-and-replay` | [trace-and-replay](../../openspec/changes/establish-verify-specifications/specs/trace-and-replay/spec.md) | Trace 关联标识；关键步骤记录；判定依据追溯；静态回放；Trace 信息最小化 | Trace、回放差异报告、脱敏检查 |
| `evaluation-and-iteration` | [evaluation-and-iteration](../../openspec/changes/establish-verify-specifications/specs/evaluation-and-iteration/spec.md) | 核心评估指标；同集同口径比较；失败注入；版本化评测报告；badcase 归因与回归；迭代假设与前后差异；保留无效迭代 | 评测报告、badcase、回归报告、实验台账 |
| `delivery-evidence` | [delivery-evidence](../../openspec/changes/establish-verify-specifications/specs/delivery-evidence/spec.md) | 产品范围冻结；假设与范围冻结；完成定义；演示样例可复现；证据状态真实；能力边界可见 | 范围批准记录、复跑说明、交付材料 |
| `demo-web` | [demo-web](../../openspec/changes/establish-verify-specifications/specs/demo-web/spec.md) | 演示首页；预置样例；单条自定义输入；Web 不承载判定逻辑；作业状态可见；Trace 展示；页面状态完整；结论变更可见 | 页面走查、作业记录、Web 与后端对照 |
| `demo-operations` | [demo-operations](../../openspec/changes/establish-verify-specifications/specs/demo-operations/spec.md) | 现有链路上线；环境配置注入；健康检查；成本控制；备份与回滚；公网暴露面最小化；发布卫生与数据暴露边界；作业幂等 | 发布记录、健康检查、权限与暴露面检查、回滚记录 |
| `document-qa` | [document-qa](../../openspec/changes/establish-verify-specifications/specs/document-qa/spec.md) | 默认关闭；固定语料范围；索引可复现；混合检索；元数据过滤；只读操作；回答引用；证据不足时拒答；旁路隔离；问答质量评估 | 语料清单、融合配置与索引版本、多版本过滤与通道故障测试、固定问题集评测 |

表中只列定位示例，完整 Requirement 与 Scenario 以对应 spec 为准；归档后更新为主规格或稳定归档链接，不维护第二份行为正文。能力参考的采纳理由见 [design 的能力映射](../../openspec/changes/establish-verify-specifications/design.md#6-能力采纳与契约定位)，完成状态由对应变更的真实证据决定。

## 4. Scenario 到测试的映射

测试设计不从 Requirement 名称猜覆盖，而是逐 Scenario 确认：

1. **正常路径**：WHEN 条件成立时，THEN 的可观察结果出现。
2. **边界路径**：阈值、空输入、缺失字段、预算上限等边界有独立断言。
3. **错误路径**：模型、工具、数据、权限或存储失败时，系统按规格降级、终止或拒绝。
4. **安全路径**：注入、越权工具、敏感字段和公网暴露面有拒绝或脱敏证据。
5. **一致性路径**：Web、CLI、Trace、评测报告与原始产物使用同一版本和口径。

一个 Scenario 可以由多个测试共同覆盖；一个测试也可以覆盖多个 Scenario，但映射必须明确，不能用“整体通过”代替场景级证据。

## 5. 完成定义追溯

| 完成条件 | 至少对应的 capability | 必要证据 |
|---|---|---|
| 规格与范围可追溯 | `delivery-evidence` | proposal、批准记录、Requirement/Scenario 映射 |
| 数据可复现 | `reference-data` | 来源、快照、质量报告、样本与真值说明 |
| 基线可运行 | `entity-verification` | 命令、结果文件、复跑记录、AUTO 门槛测试 |
| Agent 受控 | `controlled-agent` | 工具契约、Trace、预算、终止与降级测试 |
| 执行可审计 | `trace-and-replay` | 完整 Trace、回放零外部调用/业务写入证明、原证据不变与差异报告、脱敏检查 |
| 效果可比较 | `evaluation-and-iteration` | 同集报告、收益与退化、失败注入 |
| 迭代可复核 | `evaluation-and-iteration` | badcase、改动假设、回归与无效迭代记录 |
| 演示可自助 | `demo-web` | 预置样例、单条输入、页面状态与一致性走查 |
| 环境可恢复 | `demo-operations` | 发布、健康检查、备份、回滚与暴露面记录 |
| 问答若启用则受控 | `document-qa` | 固定语料、引用、拒答、预算与隔离评测 |

## 6. 证据状态

| 状态 | 含义 |
|---|---|
| `待证据` | 尚未采集可复核证据 |
| `部分具备` | 有部分产物，但未覆盖全部场景或版本 |
| `已具备` | 产物存在，且可按 RUNBOOK 复核 |
| `不适用` | 明确不在本次范围，并记录批准依据 |

状态更新必须注明适用版本、对应场景、实际操作、结果与证据位置。原始日志、凭据、完整留出集真值和敏感数据不直接放入公开仓库。

## 7. 迁移说明

本次迁移把旧需求分组按业务链路重组为九个 capability，并移除旧编号。迁移核对以“旧需求意图 → 新 Requirement/Scenario”为原则，不保留旧编号作为当前契约标识。历史工程文档仅用于溯源，不参与当前审批、验收或完成判定。
