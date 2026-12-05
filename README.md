# Agent Platform · module_verify

基于 GLEIF 公开数据的实体名单核验 Agent 闭环项目。目标不是交付生产级 Agent 平台，而是证明能够完成：

```text
OpenSpec 规格 → 公开数据 → 确定性基线 → 有限 Agent 增强
             → 规则判定 → Trace → 对照评测 → badcase 回归
             → 脚手架演示网站 → 现有链路上线
```

## 项目定位

- **项目类型**：基于 GLEIF 公开数据的实体名单核验 Agent 闭环。
- **核心场景**：实体名单逐行核验，输出 `AUTO / MULTI / UNABLE`。
- **数据来源**：GLEIF 官方公开数据。
- **交付重点**：最小可运行闭环、真实评测证据、脚手架演示网站、可复跑与可回滚材料。
- **能力边界**：以 OpenSpec 中已批准的 capability 规格为准，不在本 README 维护第二份行为清单。

## 当前状态

工程采用 OpenSpec 原生 `spec-driven` 流程：

- 当前活动变更为 [establish-verify-specifications](openspec/changes/establish-verify-specifications/proposal.md)，原文档迁移已完成，九份业务规格仍为目标；文档修订与独立审查状态见其 tasks，不能据此宣称业务完成；
- `openspec/specs/` 初始为空；业务实施前须按官方 Review 确认 proposal/specs/design/tasks 范围一致，完成对应实现与验证后才通过原生流程同步当前行为；
- 阶段顺序见 [PLAN](docs/PLAN.md)，证据状态见 [TRACEABILITY](docs/engineering/TRACEABILITY.md)；
- 当前没有读取业务代码，也没有执行实现验收；以上是文档与规格建设状态，不代表功能已上线。

## 快速开始

1. 阅读 [研发流程](docs/engineering/WORKFLOW.md) 和 [AI 协作边界](AGENTS.md)。
2. 从 [文档索引](docs/README.md) 进入当前规格、活动变更与工程手册。
3. 按 [阶段路线图](docs/PLAN.md) 澄清本次需求，使用原生 Propose 生成或修订对应变更产物，不预建无关文件。
4. 按官方 Review 审阅 proposal、specs、design、tasks 的范围、方案与验收；确认并取得所需授权后再 Apply。
5. 实施后按 [测试验收](docs/engineering/TESTING.md) 执行检查，完成独立审查与规格对账。
6. 完成后通过原生 Archive 同步相应主规格并保存变更历史，按真实证据更新 [追溯记录](docs/engineering/TRACEABILITY.md) 和 [运行手册](docs/engineering/RUNBOOK.md)。

具体命令以实现后的脚本与 [TESTING](docs/engineering/TESTING.md) 为准；当前文档不承诺尚未实现的命令。

## 文档入口

- [文档索引与唯一真源](docs/README.md)
- [OpenSpec 当前规格](openspec/specs/)
- [OpenSpec 活动变更](openspec/changes/)
- [OpenSpec 原生研发流程](docs/engineering/WORKFLOW.md)
- [实施路线图](docs/PLAN.md)
- [测试与验收](docs/engineering/TESTING.md)
- [规格追溯](docs/engineering/TRACEABILITY.md)
- [运行手册](docs/engineering/RUNBOOK.md)

## 完成标准

完成定义以 [delivery-evidence 规格](openspec/changes/establish-verify-specifications/specs/delivery-evidence/spec.md) 为准。项目只有在代码、测试、可复跑证据、文档与规格同步、独立审查均完成后才算交付；只有需求文档、架构图、成功样例或静态截图不算完成。

## 与脚手架的关系

项目在当前 FastapiAdmin 脚手架内开发：

- 后端能力位于 `app/plugin/module_verify`；
- 演示前端使用 `frontend/web`；
- 复用现有登录、RBAC、菜单、插件发现和响应信封；
- 部署复用现有 Nginx、后端服务和 `deploy.sh`；
- 不另起项目，不修改脚手架核心。

进入代码开发需明确的变更任务；涉及数据库迁移、依赖、CI、Docker 或 `deploy.sh` 等 L2 项时，先确认影响面并取得当次实施批准。
