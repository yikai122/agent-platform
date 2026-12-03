# 文档索引与唯一真源

> 当前项目按 v5.2 冻结范围维护。文档体系遵循“单一索引 + 一页架构 + 主题化设计 + 工程手册”的 Agent 项目结构。

## 1. 入口文档

| 文档 | 用途 | 状态 |
|---|---|---|
| [../README.md](../README.md) | 项目一页纸、冻结范围、阅读与实现入口 | 当前 |
| [requirements.md](./requirements.md) | 需求、范围、完成定义、验收口径 | 当前，唯一需求真源 |
| [requirements-summary.md](./requirements-summary.md) | 面向评审与面试的摘要 | 当前 |
| [architecture.md](./architecture.md) | 5 分钟架构速览 | 当前 |
| [PLAN.md](./PLAN.md) | 最小闭环、演示站、上线顺序与回滚 | 当前 |

## 2. 设计文档

| 文档 | 用途 |
|---|---|
| [design/README.md](./design/README.md) | 设计文档索引与阅读顺序 |
| [design/00-architecture.md](./design/00-architecture.md) | 最小闭环架构、脚手架集成、模块边界、数据流 |
| [design/01-domain-and-artifacts.md](./design/01-domain-and-artifacts.md) | 逻辑实体、文件产物、标识、版本与生命周期 |
| [design/02-execution-flow.md](./design/02-execution-flow.md) | 批次执行、基线、规则判定、降级 |
| [design/03-agent-runtime.md](./design/03-agent-runtime.md) | 最小 Agent、工具、预算、Trace/Replay |
| [design/04-scope-and-evolution.md](./design/04-scope-and-evolution.md) | 当前范围、Web/上线边界、非目标、未来演进 |
| [design/05-evaluation-and-iteration.md](./design/05-evaluation-and-iteration.md) | 数据评测、对照实验、badcase 回归 |
| [design/06-io-contracts.md](./design/06-io-contracts.md) | CLI、文件、Web API、结果、Trace 与报告契约 |
| [design/07-demo-and-repro.md](./design/07-demo-and-repro.md) | 演示网站、自助测试、上线验收、复跑与面试证据 |

## 3. 工程手册

| 文档 | 用途 | 状态 |
|---|---|---|
| [engineering/TESTING.md](./engineering/TESTING.md) | 基线、Agent、Trace、评测、Web、一致性与部署验收 | 当前 |
| [engineering/TRACEABILITY.md](./engineering/TRACEABILITY.md) | 需求 → 设计 → 测试 → 证据矩阵 | 当前 |
| [engineering/RUNBOOK.md](./engineering/RUNBOOK.md) | 数据校验、实验复跑、网站运行、部署、排障与回滚 | 当前 |
| [engineering/TASK-CARD.md](./engineering/TASK-CARD.md) | 任务卡模板 | 当前 |
| [engineering/DEPLOYMENT.md](./engineering/DEPLOYMENT.md) | 脚手架历史部署说明 | 参考资料；当前部署验收以 RUNBOOK 与现有 `deploy.sh` 为准 |
| [engineering/archive/COVERAGE-BASELINE.md](./engineering/archive/COVERAGE-BASELINE.md) | 脚手架覆盖率基线 | 归档，非本项目门禁 |

## 4. 架构决策

| 文档 | 用途 | 状态 |
|---|---|---|
| [decisions/README.md](./decisions/README.md) | 当前有效 ADR 与已废弃决策状态 | 当前 |

旧 ADR 不删除，但只有标记为 `accepted` 的决策约束当前版本；`superseded` 仅作历史记录。

## 5. 脚手架参考资料

| 文档 | 处理 |
|---|---|
| [UI-ENGINEERING-SPEC.md](./UI-ENGINEERING-SPEC.md) | 作为 `frontend/web` 实现参考，新增页面需遵循现有样式与状态规范 |
| [DESIGN-SPEC.md](./DESIGN-SPEC.md) | 作为品牌与视觉资料参考 |
| [engineering/DEPLOYMENT.md](./engineering/DEPLOYMENT.md) | 历史部署资料；不得替代当前 RUNBOOK 和真实 `deploy.sh` |
| [engineering/archive/COVERAGE-BASELINE.md](./engineering/archive/COVERAGE-BASELINE.md) | 归档，不作为项目门禁 |

## 6. 唯一真源

| 内容 | 唯一真源 |
|---|---|
| 项目范围、需求、完成定义 | `requirements.md` |
| 一页架构概览 | `architecture.md` |
| 详细架构与脚手架集成 | `design/00-architecture.md` |
| 范围边界与未来演进 | `design/04-scope-and-evolution.md` |
| Agent 运行时与工具契约 | `design/03-agent-runtime.md` |
| 数据实体与文件产物 | `design/01-domain-and-artifacts.md` |
| CLI、文件与 Web API 契约 | `design/06-io-contracts.md` |
| 演示网站与上线验收 | `design/07-demo-and-repro.md` |
| 评测口径与迭代方法 | `design/05-evaluation-and-iteration.md` |
| 实施顺序与阶段出口 | `PLAN.md` |
| 测试与验收方法 | `engineering/TESTING.md` |
| 需求到证据的追溯 | `engineering/TRACEABILITY.md` |
| 实验、网站、部署与回滚 | `engineering/RUNBOOK.md` |
| 当前有效架构决策 | `decisions/README.md` 中 `accepted` 条目 |

## 7. 文档状态

- `当前`：约束 v5.2 范围，修改需同步相关真源；
- `参考资料`：用于实现指导，不新增项目需求；
- `归档`：保留历史，不进入当前验收；
- `已废弃`：仅作历史记录，不得作为实现依据；
- `设计项`：尚未实现，不得表述为已完成。

## 8. 维护规则

1. 一个事实只写一处，其他文档链接到真源；
2. 需求变化先改 `requirements.md`，再同步 design、TESTING、PLAN；
3. 接口、文件、Trace、Web 或指标口径变化必须更新契约文档；
4. 旧文档不得无条件标为“当前”；
5. 不得用设计文档替代可运行证据；
6. 不新增第二份计划、规范或检查清单；
7. 本轮只改文档，不修改代码、数据库、Docker 或部署脚本。
