# Tasks

## 1. 规格迁移校验

- [x] 1.1 校验 proposal 与九个 capability delta specs，确认每个 Requirement 均含 SHALL/MUST、Scenario 含 WHEN/THEN，且能力路径与 proposal 一致；验证命令：`openspec validate establish-verify-specifications --strict --no-interactive`
- [x] 1.2 对照迁移前需求分组检查九个 specs 的覆盖情况，记录任何删减、合并或拆分决定；验证方式：形成逐 capability 的覆盖核对结果，且不把旧编号作为新契约标识

## 2. OpenSpec 上下文与文档索引

- [x] 2.1 更新 `openspec/config.yaml`，移除对 `docs/requirements.md` 的上下文依赖并指向活动变更与主规格；验证方式：配置可被 `openspec status --change establish-verify-specifications --json` 正常读取
- [x] 2.2 重构 `docs/README.md`，建立 OpenSpec 当前规格、活动变更、工程手册和外部参考目录入口；验证方式：`docs/requirements.md` 不再被索引，外部参考只链接 `docs/external/README.md`
- [x] 2.3 更新根 `README.md` 的文档入口与规格说明；验证方式：根 README 只链接原生 OpenSpec 入口和工程索引，不复制需求正文
- [x] 2.4 建立 `docs/external/`，迁移范围基线并新增项目外部参考文件，删除旧 `docs/SCOPE-BASELINE.md`；验证方式：外部目录仅由 `docs/external/README.md` 索引，工程文档不直接链接外部文件

## 3. 工程流程与验收文档

- [x] 3.1 重构 `docs/PLAN.md`，按原生变更流程重排阶段、顺序与出口，移除旧需求章节和旧编号引用；验证方式：阶段只引用 OpenSpec 产物，且 `grep` 当前文档无 `docs/requirements.md` 与旧 `FR-*` / `NFR-*` 编号
- [x] 3.2 重构 `docs/engineering/WORKFLOW.md`，明确 proposal/specs/design/tasks、L0/L1/L2、独立审查、对账、sync/archive 边界；验证方式：流程与内置 `spec-driven` 一致，且不新增平行任务或模板体系
- [x] 3.3 重构 `docs/engineering/TESTING.md`，保持唯一验收命令入口，并把覆盖映射改为 capability、Requirement、Scenario；验证方式：命令块可执行，当前文档引用不指向旧需求文件
- [x] 3.4 重构 `docs/engineering/TRACEABILITY.md`，按 capability、Requirement、Scenario、测试与证据建立追溯方法；验证方式：当前契约不再依赖旧需求编号，历史归档仅作溯源
- [x] 3.5 重构 `docs/engineering/RUNBOOK.md`，保留运行、排障、备份、回滚与发布证据步骤，并引用对应能力规格；验证方式：手册不复制需求正文，且关键操作均有验证与回滚点
- [x] 3.6 清除 OpenSpec 规格与当前工程文档中的外部参考内容，统一迁移到外部目录；验证方式：当前工程文档与规格不复制外部参考正文，历史归档和外部目录除外

## 4. 协作入口与 PR 模板

- [x] 4.1 更新 `AGENTS.md` 的文档职责、阅读顺序和真源表，使其指向活动变更与 OpenSpec 主规格；验证方式：不再把 `docs/requirements.md` 作为需求输入，并保持禁止读取 `docs/interview/`
- [x] 4.2 重构 `CONTRIBUTING.md`，说明原生变更流程、文档维护规则与交付证据要求；验证方式：贡献指南与 WORKFLOW、TESTING 的命令入口一致
- [x] 4.3 更新 `.github/PULL_REQUEST_TEMPLATE.md`，加入 capability、Requirement/Scenario、规格校验、测试证据、对账与回滚字段；验证方式：模板不再要求填写旧需求编号，且区分文档检查与实现验收

## 5. 旧需求源移除与引用清理

- [x] 5.1 在删除前搜索全仓当前文档中的 `docs/requirements.md`、`requirements.md` 与旧 `FR-*` / `NFR-*` 引用，逐项替换或确认仅存在于历史归档；验证方式：保留搜索结果与处理说明
- [x] 5.2 删除 `docs/requirements.md`，保留 `docs/external/` 作为非规范性外部参考目录；验证方式：旧需求文件与旧范围基线文件不存在，外部参考只由目录索引和 AGENTS 全局入口指向

## 6. 集成校验与交付

- [x] 6.1 执行 OpenSpec strict validate、Markdown 本地链接检查与 `git diff --check`；验证方式：三项检查均通过，并记录实际命令、退出码与关键输出
- [x] 6.2 复核本次变更仅涉及批准的文档、规格与 OpenSpec 配置文件；验证方式：`git status --short` 与 diff 文件清单确认无业务代码、依赖、CI、Docker 或部署脚本改动
- [x] 6.3 完成独立审查与交付对账，记录未覆盖项、风险与回滚点；验证方式：交付说明明确文档迁移完成不等于业务功能验收，且所有未执行项未被勾选

## Workflow follow-up

- 本变更只建立已批准的目标规格与工程文档基线；相关能力尚未实现和验收，不执行 sync/archive。
- 后续针对具体能力实施并通过验证后，再通过相应 OpenSpec 变更同步当前行为并归档。
- 归档后复核主规格与文档索引，确保当前行为、活动变更和外部参考边界清晰。

## Verification Evidence

### 覆盖核对（1.2）

- 旧需求按业务链路迁移到九个 capability，旧 `FR-*` / `NFR-*` 编号不再作为当前契约主键。
- 独立审查后补回：真值判定边界、15 个最小原因码及新增码规则、完整结果字段、工具只读与禁止修改规则/阈值/数据/真值。
- `document-qa` 保留为 v5.3 已批准的默认关闭选做切片；proposal 记录其相对 v5.2 的范围变更，不改变主闭环完成定义。

### 旧引用搜索（5.1）

- 当前工程文档与 capability specs 中无 `docs/requirements.md`、`docs/SCOPE-BASELINE.md`、旧 `FR-*` / `NFR-*` 引用。
- 旧文件名与旧编号仅保留在历史归档、变更迁移说明和 tasks 验证描述中。
- 归档 `requirements.md` 的当前入口已改指本 change 的 proposal。

### 校验命令（6.1）

- `openspec.cmd validate establish-verify-specifications --strict --no-interactive`：退出码 0，输出 `Change 'establish-verify-specifications' is valid`。
- `openspec.cmd validate --all --strict --no-interactive`：退出码 0，输出 `Totals: 1 passed, 0 failed (1 items)`。
- `git --no-pager diff --check`：退出码 0；仅有仓库既有 LF→CRLF 提示。
- 按 `docs/engineering/TESTING.md` §3.1 执行本地 Markdown 链接检查：退出码 0，输出 `Local Markdown links: OK (27 files)`。

### 范围复核（6.2）

- 改动仅涉及文档、OpenSpec 规格与配置、PR 模板和外部参考目录。
- 未修改业务代码、依赖、CI、Docker、数据库迁移或部署脚本。
- 未读取、引用、修改、删除或移动 `docs/interview/`。

### 独立审查与对账（6.3）

- CodeReview 首次结论提出 3 个阻断问题与 3 个警告。
- 已修复：产品非目标与范围冻结、`document-qa` 范围变更依据、原因码/真值边界/工具只读/结果字段、归档断链、验收证据留存。
- 已明确本变更不执行 sync/archive，避免把未实现目标行为同步为当前行为。
- 未覆盖项：业务实现、业务测试、运行验收、部署与上线均未执行，不能表述为功能完成。
- 回滚点：可通过 Git 恢复本次文档与规格改动；不覆盖用户既有工作区变更。
