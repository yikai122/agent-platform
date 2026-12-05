# Design

## Context

See [proposal.md](./proposal.md) 的动机与范围。当前需求正文位于 `docs/requirements.md`，工程手册同时引用其章节和旧 `FR-*` / `NFR-*` 编号；OpenSpec 主规格为空，导致产品契约、测试映射与阶段路线分散。

本次只调整文档与规格，不读取业务代码，不推断任何功能已完成。现有 `openspec/config.yaml` 使用内置 `spec-driven`，目录与产物依赖保持不变。v5.2 曾排除文档 RAG，v5.3 经用户明确批准新增默认关闭的 `document-qa` 独立切片；本变更按 v5.3 已批准范围迁移，并在 proposal 中记录该范围变更。

## Goals / Non-Goals

**Goals:**

- 让活动变更成为本次产品需求的唯一增量载体，主规格在归档后承载当前行为。
- 按 capability 重组需求顺序，移除旧编号，使用 Requirement 与 Scenario 作为契约定位方式。
- 让工程文档只承担索引、路线、流程、测试、追溯与运行职责，不再复制需求正文。
- 将范围裁决与项目外部参考资料迁移到 `docs/external/`，工程文档只保留目录索引入口，不复制外部参考内容。
- 提供可执行、可验证、可回滚的文档迁移任务。

**Non-Goals:**

- 不修改业务代码、接口、数据库、依赖、CI、Docker 或部署脚本。
- 不从代码现状反推并批准需求，不声明功能已完成。
- 不新增自定义 OpenSpec schema、目录层级或平行任务体系。
- 不读取、引用、修改、删除或移动 `docs/interview/`。

## Decisions

### 1. 使用九个 flat capability 路径

采用 `reference-data`、`entity-verification`、`controlled-agent`、`trace-and-replay`、`evaluation-and-iteration`、`delivery-evidence`、`demo-web`、`demo-operations`、`document-qa` 九个平级 capability，与 proposal 保持一致。`document-qa` 是 v5.3 批准的默认关闭选做切片，不改变主闭环完成定义；其余产品非目标在 proposal 与 `delivery-evidence` 中冻结。

替代方案是按旧 `FR` 分组建立多个目录。该方案会延续旧编号与平行分类，且部分需求跨多个组，因此不采用。

### 2. 移除旧需求编号，以能力与语义名称定位

当前契约不再使用 `FR-*` / `NFR-*` 编号。每个 capability 内部按业务链路重新排序，追溯与测试覆盖使用 `capability → Requirement → Scenario` 定位。

替代方案是保留编号并重新连续编号。该方案仍把编号作为跨文档主键，容易在需求增删后再次错位，也不符合 OpenSpec 以语义需求为契约的原生方式，因此不采用。

### 3. 活动变更承载 delta，归档后同步主规格

本变更的 `specs/` 使用 `ADDED Requirements`。实施完成并验证后，通过 OpenSpec 原生 sync/archive 将能力规格同步到 `openspec/specs/`，不在当前阶段手工预建主规格。

替代方案是直接写主规格。该方案会混淆“计划行为”和“当前行为”，因此不采用。

### 4. 工程文档按单一职责重构

- `docs/README.md`：总索引、真源边界、唯一外部参考入口。
- `docs/PLAN.md`：阶段顺序与出口，不复制需求正文。
- `docs/engineering/WORKFLOW.md`：原生 OpenSpec 流程与授权边界。
- `docs/engineering/TESTING.md`：唯一验收命令入口与测试类型。
- `docs/engineering/TRACEABILITY.md`：能力、需求、测试与证据映射方法。
- `docs/engineering/RUNBOOK.md`：运行、排障、备份与回滚步骤。
- 根 README、CONTRIBUTING、PR 模板：项目入口、贡献要求与交付清单。

替代方案是继续维护详细需求、设计与任务章节。该方案会复制 OpenSpec 内容并产生多个真源，因此不采用。

### 5. 外部参考目录化

`docs/external/` 是非规范性外部参考目录：`scope-baseline.md` 只维护知识点档位与取舍方法，`job-map.md` 集中维护项目外部参考资料。`docs/external/README.md` 是唯一目录索引；`AGENTS.md` 只保留一个指向该索引的全局入口。工程规格与工程文档不复制外部参考内容，也不把外部参考作为审批、验收或完成判定依据。

替代方案是继续保留根目录范围基线并在工程文档中零散提及外部参考。该方案会混合产品契约与外部材料，因此不采用。

## Risks / Trade-offs

- [旧引用失效] → 删除 `docs/requirements.md` 前先搜索全部引用，按文档职责改为活动变更、capability 或主规格链接。
- [需求迁移遗漏] → 按九个 capability 逐项核对旧需求分组，并用 OpenSpec strict validate 检查结构。
- [编号移除影响历史理解] → 历史归档保留原编号；当前 TRACEABILITY 改为语义定位，并在迁移说明中记录映射原则。
- [文档范围膨胀] → 工程手册只写流程与方法，详细行为统一引用 OpenSpec，不再复制需求正文。
- [外部参考内容泄漏到工程真源] → 外部参考资料集中到 `docs/external/`；工程规格与文档只保留产品行为、验证和交付方法。

## Migration Plan

1. 在活动变更中完成 proposal、九个 delta specs、design 与 tasks。
2. 执行 `openspec validate establish-verify-specifications --strict --no-interactive`。
3. 重构 `openspec/config.yaml` 与工程文档，移除对 `docs/requirements.md` 的依赖。
4. 全仓搜索旧文件名与旧编号，修复当前文档引用；历史归档不改写。
5. 删除 `docs/requirements.md` 与 `docs/SCOPE-BASELINE.md`，建立 `docs/external/` 目录并迁移外部参考。
6. 重新执行 OpenSpec 校验、Markdown 链接检查与 `git diff --check`，记录实际命令和退出码。
7. 如迁移引入不可接受的问题，可通过 Git 恢复本次文档改动；不回滚或删除用户既有工作区变更。
8. 本变更只建立已批准的目标规格与工程文档基线；相关能力尚未实现和验收，不执行 sync/archive，不把目标行为同步为“当前行为”。

## Open Questions

无。本次为纯文档与规格迁移，能力边界和文件职责已由用户当次要求明确。
