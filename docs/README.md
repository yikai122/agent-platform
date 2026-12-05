# 文档索引与唯一真源

> 工程起点：刚收到需求、尚未开始业务开发；不据此推断仓库实现现状。研发采用 OpenSpec 原生流程，先读 [WORKFLOW](./engineering/WORKFLOW.md)。
> 既有 v5.2 内容保留为需求与方案输入；不继承旧任务进度，不以文档存在证明完成。

## 1. 入口文档

| 文档 | 用途 | 状态 |
|---|---|---|
| [../README.md](../README.md) | 项目一页纸、冻结范围、阅读与实现入口 | 当前 |
| [requirements.md](./requirements.md) | 原始需求、范围约束、完成目标 | 需求输入，待按能力规格化 |
| [requirements-summary.md](./requirements-summary.md) | 面向评审与面试的摘要 | 当前 |
| [architecture.md](./architecture.md) | 5 分钟架构速览 | 方案输入，实施前复核 |
| [PLAN.md](./PLAN.md) | 阶段顺序、依赖、出口与回滚 | 当前路线图，不承担变更任务清单 |

## 2. 设计文档

下列内容作为方案输入与系统级参考，不自动批准实现。具体变更先写 OpenSpec delta specs 与 design；详细行为不得在两处同步维护。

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
| [engineering/WORKFLOW.md](./engineering/WORKFLOW.md) | OpenSpec 原生研发流程、规格写法、审查与对账 | 当前，研发流程真源 |
| [../openspec/config.yaml](../openspec/config.yaml) | 原生 schema、上下文与产物规则 | 当前，工具配置 |
| [../openspec/specs/](../openspec/specs/) | 已同步的当前能力规格 | 初始为空 |
| [../openspec/changes/](../openspec/changes/) | 活动提案、增量规格、设计、任务及归档 | 初始无变更 |
| [engineering/TESTING.md](./engineering/TESTING.md) | 检查方法与待细化的业务验收覆盖 | 当前方法，业务测试未执行 |
| [engineering/TRACEABILITY.md](./engineering/TRACEABILITY.md) | 需求输入 → 规格/变更 → 测试 → 证据 | 初始追溯，未验收 |
| [engineering/RUNBOOK.md](./engineering/RUNBOOK.md) | 未来运行、实验、部署、排障与回滚的准备项 | 待实现后补齐实际命令 |
| [engineering/DEPLOYMENT.md](./engineering/DEPLOYMENT.md) | 脚手架历史部署说明 | 参考资料；当前部署验收以 RUNBOOK 与现有 `deploy.sh` 为准 |
| [engineering/archive/COVERAGE-BASELINE.md](./engineering/archive/COVERAGE-BASELINE.md) | 脚手架覆盖率基线 | 归档，非本项目门禁 |

## 4. 架构决策

| 文档 | 用途 | 状态 |
|---|---|---|
| [decisions/README.md](./decisions/README.md) | 架构决策及其状态 | 决策参考，适用性在新变更中复核 |

决策条目保留原有状态；新变更复核其适用范围，不把历史 `accepted` 当作当次 L2 实施批准；`superseded` 不作为当前实现依据。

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
| 需求来源、产品范围与完成目标 | `requirements.md`（输入，不维护第二份当前行为） |
| 当前详细行为 | `openspec/specs/<capability>/spec.md`（初始为空） |
| 本次提议的行为变化 | `openspec/changes/<name>/specs/`，批准后用于实施 |
| 本次提案、方案与任务 | 同一 change 的 `proposal.md`、`design.md`、`tasks.md` |
| 研发流程与 AI 权限 | `engineering/WORKFLOW.md`、根目录 `AGENTS.md` |
| 一页架构概览 | `architecture.md` |
| 系统级架构与脚手架参考 | `design/00-architecture.md`；变更级取舍在对应 design |
| 范围边界与未来演进 | `design/04-scope-and-evolution.md` |
| Agent 运行时与工具方案输入 | `design/03-agent-runtime.md` |
| 数据实体与文件产物 | `design/01-domain-and-artifacts.md` |
| CLI、文件与 Web API 方案输入 | `design/06-io-contracts.md` |
| 演示网站与上线验收 | `design/07-demo-and-repro.md` |
| 评测口径与迭代方法 | `design/05-evaluation-and-iteration.md` |
| 实施顺序与阶段出口 | `PLAN.md` |
| 测试与验收方法 | `engineering/TESTING.md` |
| 需求到证据的追溯 | `engineering/TRACEABILITY.md` |
| 实验、网站、部署与回滚 | `engineering/RUNBOOK.md` |
| 架构决策记录 | `decisions/README.md`，适用性在变更中确认 |

## 7. 文档状态

- `当前`：该职责的有效入口，不等于已经实现；
- `需求输入/方案输入`：待澄清或复核的来源材料，不自动批准开发；
- `参考资料`：用于实现指导，不新增项目需求；
- `归档`：保留历史，不进入当前验收；
- `已废弃`：仅作历史记录，不得作为实现依据；
- `设计项`：尚未实现，不得表述为已完成。

## 8. 维护规则

1. 一个事实只写一处，其他文档链接到真源；
2. 需求变化先进入 OpenSpec 活动变更；产品范围变化另行确认，未批准不实施；
3. 能力进入 OpenSpec 后，详细行为只维护规格，需求输入与参考方案改用链接；
4. 旧文档不得无条件标为“当前”；
5. 不得用设计文档替代可运行证据；
6. 不新增平行任务卡、模板库或自研变更生命周期；
7. 本轮建设工程文档与 OpenSpec 工具配置，不读取业务代码，不修改应用依赖、数据库、Docker 或部署脚本。
