# 文档索引与唯一真源

> 工程采用 OpenSpec 原生 `spec-driven` 流程。产品行为以 `openspec/specs/` 与活动变更的 delta specs 为唯一真源；`docs/` 只承担索引、路线、流程、测试、追溯和运行职责。
> 研发流程入口：[WORKFLOW](./engineering/WORKFLOW.md)；AI 权限入口：[AGENTS](../AGENTS.md)。

## 1. OpenSpec 入口

| 入口 | 用途 | 当前状态 |
|---|---|---|
| [openspec/config.yaml](../openspec/config.yaml) | 原生 schema、项目上下文与产物规则 | 当前 |
| [openspec/specs/](../openspec/specs/) | 已同步的当前能力规格 | 初始为空，待相关能力实现并验证后同步 |
| [openspec/changes/](../openspec/changes/) | 活动变更与原生归档 | 当前活动变更见下 |
| [establish-verify-specifications](../openspec/changes/establish-verify-specifications/proposal.md) | 需求规格整理与工程文档修订 | 原文档迁移完成；当前修订见 [tasks](../openspec/changes/establish-verify-specifications/tasks.md)，业务实施计划仍须 Review，未归档 |

原生流程不要求独立需求文档。`proposal.md` 记录目标、范围与影响；`specs/<capability>/spec.md` 记录行为契约；`design.md` 记录方案；`tasks.md` 记录实施步骤。

流程与产物规范严格沿用官方定义，强制约束见 [AGENTS §5](../AGENTS.md#5-红线)，具体用法见 [WORKFLOW](./engineering/WORKFLOW.md)。规格入口由 [TRACEABILITY §3](./engineering/TRACEABILITY.md#3-当前能力映射) 定位；不由文档迁移任务完成推断业务已实现或可同步。

## 2. 工程文档

| 文档 | 职责 | 不承担的职责 |
|---|---|---|
| [根 README](../README.md) | 项目定位、冻结范围、阅读与交付入口 | 不复制需求正文 |
| [PLAN](./PLAN.md) | 阶段顺序、依赖、出口与回滚点 | 不替代 change tasks |
| [WORKFLOW](./engineering/WORKFLOW.md) | 官方流程导航、原生用法与项目授权/验证说明 | 不重定义流程、产物、schema 或模板 |
| [TESTING](./engineering/TESTING.md) | 唯一验收命令入口与测试覆盖方法 | 不以文档检查代替实现验收 |
| [TRACEABILITY](./engineering/TRACEABILITY.md) | capability、Requirement、Scenario 到测试与证据的追溯 | 不使用旧需求编号作为当前主键 |
| [RUNBOOK](./engineering/RUNBOOK.md) | 数据、实验、网站、部署、排障与回滚步骤 | 不复制行为契约 |
| [CONTRIBUTING](../CONTRIBUTING.md) | 贡献要求、验证与交付规则 | 不另建流程阶段 |
| [PR 模板](../.github/PULL_REQUEST_TEMPLATE.md) | 变更关联、验证、审查、对账与回滚清单 | 不复制完整规格 |

## 3. 工程外部参考

| 参考 | 用途 | 边界 |
|---|---|---|
| [外部参考目录](./external/README.md) | 范围裁决与项目外部参考资料的统一索引 | 非工程规范、非需求真源、非 OpenSpec 产物；不参与审批、验收或完成判定 |

外部参考资料只通过目录索引访问。其他文档需要说明取舍时，应链接本节或引用已批准的范围依据，不直接复制外部资料，也不把它当作需求或验收契约。proposal/design 记录采纳或不采纳的决定，只有经确认并写入 specs 的行为才进入验收。

## 4. 唯一真源

| 内容 | 唯一真源 |
|---|---|
| 当前行为 | `openspec/specs/<capability>/spec.md` |
| 本次行为增量 | `openspec/changes/<name>/specs/<capability>/spec.md` |
| 本次目标、范围与影响 | 同一 change 的 `proposal.md` |
| 本次方案与实施步骤 | 同一 change 的 `design.md`、`tasks.md` |
| 阶段顺序与出口 | `docs/PLAN.md` |
| 研发流程与 AI 权限 | `docs/engineering/WORKFLOW.md`、`AGENTS.md` |
| 测试与验收方法 | `docs/engineering/TESTING.md` |
| 规格到证据的追溯 | `docs/engineering/TRACEABILITY.md` |
| 运行、排障与回滚 | `docs/engineering/RUNBOOK.md` |
| 外部参考资料 | `docs/external/`，仅通过目录索引访问 |

## 5. 文档状态与维护规则

- `当前`：该职责的有效入口，不等于功能已经实现或验收。
- `规划完成`：OpenSpec 产物已生成，不代表已经 apply、verify 或 archive。
- `待证据`：尚未采集可复核的运行或测试证据。
- `归档`：仅作历史溯源，不作为当前实现依据。

维护时遵守：

1. 一个事实只维护一处，其他文档链接到真源。
2. 需求或行为变化先进入 OpenSpec 活动变更；批准后再实施。
3. 当前契约使用 `capability → Requirement → Scenario` 定位，不再维护 `FR-*` / `NFR-*` 编号。
4. 工程文档不复制需求正文，不以路线图替代行为契约。
5. 不新增平行任务卡、模板库、ADR 目录或自研变更生命周期。
6. 文档检查、OpenSpec validate、实现验收和上线是不同结论，不互相代替。
7. `docs/interview/` 禁止读取、引用、修改、删除或移动，也不得在代码或文档中链接。

## 6. 历史工程文档

用户明确要求保留的旧文档从 [工程文档归档索引](./archive/README.md) 进入。该目录仅用于工程文档溯源，不是 OpenSpec 必需目录，也不承担当前需求、任务或验收职责。

[2026-12-05 重编排前基线](./archive/README.md#2026-12-05-重编排前基线) 保存需求 v5.2、路线图 v2.0 及测试、追溯、运行手册快照。历史文件保留原编号，仅用于理解迁移来源；当前契约以 OpenSpec 规格为准。
