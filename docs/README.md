# 文档索引

> 唯一文档入口。结构参考成熟项目的「单一索引 + 小型架构页 + 主题化设计文档」。
> 批次 1 已归位旧文档；批次 2 已把 HLD / LLD 拆为 `design/00-07` 与 `decisions/`；批次 3 合并前端规范。

## 1. 入口

| 文档 | 用途 | 读者 |
|---|---|---|
| [README.md](../README.md) | 项目总览与快速开始 | 访客 / 开发 |
| [AGENTS.md](../AGENTS.md) | AI 工作指令：权限、流程、边界 | AI / 开发 |
| [PATCH.md](../PATCH.md) | 与 FastapiAdmin 上游的偏离记录 | 维护者 |
| [SKILL.md](../SKILL.md) | 脚手架用法 | 开发 |
| [CONTRIBUTING.md](../CONTRIBUTING.md) | 贡献流程与验收命令 | 贡献者 |
| [CHANGELOG.md](../CHANGELOG.md) | 变更记录 | 发布 |

## 2. 计划与需求

| 文档 | 用途 |
|---|---|
| [PLAN.md](./PLAN.md) | 范围、里程碑、门禁、回滚（唯一计划真源） |
| [requirements.md](./requirements.md) | 需求、状态机、验收口径 |

## 3. 架构与设计

| 文档 | 用途 | 状态 |
|---|---|---|
| [architecture.md](./architecture.md) | 5 分钟速览：边界、模块、运行模式、质量门禁 | 当前 |
| [design/README.md](./design/README.md) | 设计文档索引（00-07） | 当前 |
| [design/00-architecture.md](./design/00-architecture.md) | 架构原则、上下文、选型、模块、部署、风险 | 当前 |
| [decisions/README.md](./decisions/README.md) | 架构决策记录（25 条） | 当前 |

## 4. 工程手册

| 文档 | 用途 |
|---|---|
| [engineering/TASK-CARD.md](./engineering/TASK-CARD.md) | 任务卡模板 |
| [engineering/TESTING.md](./engineering/TESTING.md) | 用例、命令、验收标准 |
| [engineering/RUNBOOK.md](./engineering/RUNBOOK.md) | 故障处置 |
| [engineering/archive/COVERAGE-BASELINE.md](./engineering/archive/COVERAGE-BASELINE.md) | 归档：脚手架覆盖率基线（非门禁） |

## 5. 前端规范

| 文档 | 用途 | 状态 |
|---|---|---|
| [UI-ENGINEERING-SPEC.md](./UI-ENGINEERING-SPEC.md) | 前端工程契约 | 过渡，批次 3 归入 `ux/` |
| [DESIGN-SPEC.md](./DESIGN-SPEC.md) | 品牌与视觉 | 过渡，批次 3 拆为 `ux/BRAND.md` |

## 6. 唯一真源

| 内容 | 真源 |
|---|---|
| 优先级、里程碑、门禁 | `PLAN.md` |
| 需求、范围、验收口径 | `requirements.md` |
| 架构、选型、ADR | `architecture.md` + `design/00-architecture.md` + `decisions/README.md` |
| 文件 / 接口 / 表契约 | `design/01-domain-model.md` + `design/06-api-contract.md` |
| 工程规范、用例、验收 | `engineering/TESTING.md` |
| 与上游偏离 | `../PATCH.md` |
