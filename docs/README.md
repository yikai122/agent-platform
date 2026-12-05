# 文档索引与唯一真源

> 工程起点：刚收到需求、尚未开始业务开发；不据此推断仓库实现现状。研发采用 OpenSpec 原生流程，先读 [WORKFLOW](./engineering/WORKFLOW.md)。
> 既有 v5.2 内容保留为需求与方案输入；不继承旧任务进度，不以文档存在证明完成。

## 1. 入口文档

| 文档 | 用途 | 状态 |
|---|---|---|
| [../README.md](../README.md) | 项目一页纸、冻结范围、阅读与实现入口 | 当前 |
| [requirements.md](./requirements.md) | 原始需求、范围约束、完成目标 | 需求输入，待按能力规格化 |
| [PLAN.md](./PLAN.md) | 阶段顺序、依赖、出口与回滚 | 当前路线图，不承担变更任务清单 |

## 2. 设计文档

当前不保留独立设计文档。系统级方案与取舍在对应 OpenSpec 变更的 `design.md` 中记录，不主动恢复独立设计文档目录。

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

## 4. 架构决策

当前无独立架构/设计文档或 ADR。系统级取舍随 OpenSpec 变更的 `design.md` 保存并归档，不主动另建 ADR 目录或模板。

## 5. 脚手架参考资料

不保留单独样式规范文档；品牌素材见 `docs/brand/`，设计令牌见 `design/tokens.json`，页面实现按现有脚手架约定与对应变更处理。

## 6. 唯一真源

| 内容 | 唯一真源 |
|---|---|
| 需求来源、产品范围与完成目标 | `requirements.md`（输入，不维护第二份当前行为） |
| 当前详细行为 | `openspec/specs/<capability>/spec.md`（初始为空） |
| 本次提议的行为变化 | `openspec/changes/<name>/specs/`，批准后用于实施 |
| 本次提案、方案与任务 | 同一 change 的 `proposal.md`、`design.md`、`tasks.md` |
| 研发流程与 AI 权限 | `engineering/WORKFLOW.md`、根目录 `AGENTS.md` |
| 系统架构与决策 | 对应 OpenSpec 变更的 `design.md`，随变更保留历史 |
| 实施顺序与阶段出口 | `PLAN.md` |
| 测试与验收方法 | `engineering/TESTING.md` |
| 需求到证据的追溯 | `engineering/TRACEABILITY.md` |
| 实验、网站、部署与回滚 | `engineering/RUNBOOK.md` |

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
8. 文件目录、命名及产物依赖遵循 [WORKFLOW §2](./engineering/WORKFLOW.md#2-原生目录与产物) 的 OpenSpec 原生结构；既有 `docs/` 仅承担辅助文档职责，不主动新增规范外目录或重排层级。

## 9. 历史工程文档

用户已要求保留的旧文档从 [工程文档归档索引](./archive/README.md) 进入，索引记录归档原因、原位置、历史文件与当前入口。这是本次明确要求的历史留存，不是 OpenSpec 必需目录或后续变更的前置步骤。

已保存 [2026-12-05 重编排前基线](./archive/README.md#2026-12-05-重编排前基线)：需求 v5.2、路线图 v2.0，以及测试、追溯、运行手册。本次仅保存旧版快照，当前入口仍保留，需求重写与任务重排尚未执行。后续新版本在原入口维护，不覆盖归档。

此处归档用于工程文档溯源，不扩展为平行的变更管理体系；与 `openspec/changes/archive/` 的原生变更归档、RUNBOOK 中的实验结果归档分别管理。
