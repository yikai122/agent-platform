# 实施路线图

> 本文件只管理阶段顺序、依赖、出口与回滚点，不描述需求正文，也不替代各变更的 `tasks.md`。
> 当前业务实现与验收状态未经审计；阶段状态只由对应 OpenSpec 变更的真实证据更新。
> 流程见 [WORKFLOW](./engineering/WORKFLOW.md)，验收方法见 [TESTING](./engineering/TESTING.md)。

## 1. 规划原则

1. 先建立规格与范围基线，再按可独立验收的切片实施。
2. 先数据与样本，后确定性基线，再受控 Agent。
3. 先形成可复跑闭环，再建设演示网站与演示环境。
4. 每个阶段必须留下可复核证据；未通过出口条件的阶段不得标记完成。
5. Web 与 CLI 共用后端执行链，不在前端复制规则、阈值或编排。
6. 复用现有脚手架认证、RBAC、菜单、插件发现、响应信封与部署链路。
7. 需求或行为变化先进入 OpenSpec 活动变更；本路线图只同步阶段影响。

## 2. 阶段顺序

| 阶段 | 目标 | 关联 capability | 必须产出 | 出口条件 |
|---|---|---|---|---|
| S0 规格与范围基线 | 建立唯一行为契约与文档入口 | 全部 capability | 已批准的 proposal、delta specs、design、tasks | OpenSpec 结构校验通过，文档引用收敛 |
| S1 数据与样本 | 固定公开数据、分层样本与真值边界 | `reference-data` | 数据清单、样本说明、真值依据、版本标识 | 来源与版本可查，调试集和留出集分离 |
| S2 确定性基线 | 不调用模型输出三档结论 | `entity-verification` | 基线结果、候选与分数、原因码、规则版本 | 固定样本可复跑，AUTO 证据门槛可验证 |
| S3 受控 Agent | 仅增强困难样本 | `controlled-agent` | Agent 结果、工具契约、预算与降级记录 | 白名单、Schema、预算、终止和降级路径通过 |
| S4 Trace 与回放 | 执行过程可审计、可复现 | `trace-and-replay` | Trace 样例、脱敏检查、静态回放报告 | 关键步骤完整，回放零外部调用与业务写入，原始证据不变 |
| S5 对照评测 | 比较基线、Agent 与人工结果 | `evaluation-and-iteration` | 同集评测报告、收益与退化样本 | 同集同口径，质量、成本、时延和失败路径可查 |
| S6 badcase 迭代 | 完成一次归因与回归闭环 | `evaluation-and-iteration` | badcase、改动假设、回归报告 | 修复与新增退化同时可见，无效迭代被保留 |
| S7 展示与复跑 | 形成可复核的交付证据链 | `delivery-evidence` | 演示样例、复跑说明、边界说明 | 三档结论与 Agent 有效/失败样例均可复跑 |
| S8 脚手架演示站 | 评审者可自助完成单条核验 | `demo-web` | 演示页面、单条输入、结果/Trace/评测展示 | 真实后端链路、权限、页面状态与一致性通过 |
| S9 演示环境 | 现有链路上线、排障与回滚 | `demo-operations` | 发布记录、健康检查、暴露面检查、备份与回滚记录 | 现有链路可发布、可检查、可恢复 |
| S10 文档问答旁路（选做） | 在固定语料内提供只读问答 | `document-qa` | 语料清单、索引版本、引用与拒答评测 | 默认关闭，启用后引用、拒答、预算与隔离通过 |

`document-qa` 默认关闭，不阻塞 S1—S9；只有明确批准启用及实施范围后才安排对应代码任务。

以上 S0—S10 是产品建设路线，不是 OpenSpec 生命周期。每次开发仍按官方 Explore → Propose → Review → Apply → Archive 推进；实施前审阅本次产物范围与任务覆盖，不用路线图或文档迁移的完成代替业务批准。

## 3. 当前规格入口

当前主规格尚未同步，九个目标规格位于 [establish-verify-specifications](../openspec/changes/establish-verify-specifications/proposal.md)。以下是目标入口，不是业务完成清单；验证证据定位见 [TRACEABILITY §3](./engineering/TRACEABILITY.md#3-当前能力映射)：

- [reference-data](../openspec/changes/establish-verify-specifications/specs/reference-data/spec.md)
- [entity-verification](../openspec/changes/establish-verify-specifications/specs/entity-verification/spec.md)
- [controlled-agent](../openspec/changes/establish-verify-specifications/specs/controlled-agent/spec.md)
- [trace-and-replay](../openspec/changes/establish-verify-specifications/specs/trace-and-replay/spec.md)
- [evaluation-and-iteration](../openspec/changes/establish-verify-specifications/specs/evaluation-and-iteration/spec.md)
- [delivery-evidence](../openspec/changes/establish-verify-specifications/specs/delivery-evidence/spec.md)
- [demo-web](../openspec/changes/establish-verify-specifications/specs/demo-web/spec.md)
- [demo-operations](../openspec/changes/establish-verify-specifications/specs/demo-operations/spec.md)
- [document-qa](../openspec/changes/establish-verify-specifications/specs/document-qa/spec.md)

主规格在相应行为完成实现、验证、审查并经原生同步后承载当前行为。当前活动变更的原 design/tasks 主要覆盖文档迁移，业务方案与任务尚待官方 Review 明确，不能据此开始业务 Apply 或执行 Archive。

## 4. 阶段状态规则

| 状态 | 含义 |
|---|---|
| 未开始 | 没有已批准且进入实施阶段的对应变更 |
| 实施中 | 对应变更已获批准，tasks 尚未全部完成 |
| 待验证 | 实施任务完成，但测试、审查或对账尚未完成 |
| 已完成 | 对应出口条件有真实证据，且变更已完成规定的同步或归档 |

不得从代码文件、任务清单或路线图推断阶段完成。状态更新必须链接对应变更与证据。

## 5. 阶段出口与回滚

| 阶段 | 回滚点 |
|---|---|
| S0 | 通过 Git 恢复本次文档与规格改动，不重置用户既有工作 |
| S1 | 保留旧快照与样本版本，新版本写入新目录 |
| S2 | 保留基线结果，仅回退规则实现并生成新规则版本 |
| S3 | 关闭 Agent 开关，继续运行基线，保留 Trace 与失败记录 |
| S4 | 保留旧 Trace，新结构使用新版本号 |
| S5 | 报告版本化保存，不覆盖旧报告 |
| S6 | 保留改动前后版本、badcase 与回归报告 |
| S7 | 展示材料独立版本化，不影响实验结果 |
| S8 | 关闭演示菜单和 Web 入口，保留 CLI 与后端实验能力 |
| S9 | 恢复上一版本静态资源、后端版本与兼容数据备份，保持 Alembic 迁移一致性 |
| S10 | 关闭问答旁路，不影响主核验链路；保留旧索引版本 |

## 6. 变更规则

1. 每个阶段由一个或多个可独立验收的 OpenSpec 变更组成，不按目录数量机械拆分。
2. 需求、接口、权限、评测口径或部署边界变化时，先修订对应变更并取得所需批准。
3. 数据、样本、规则、Prompt、模型或 Agent 版本变化后，必须重新执行相关评测。
4. 不得用旧报告证明新版本，也不得把设计项写成已完成项。
5. Web 与部署实施不得修改脚手架核心；涉及 Docker、`deploy.sh`、迁移或依赖时另开 L2 变更。
6. 路线图调整不自动授权实施；实际工作以当次用户指令和已批准变更为准。
