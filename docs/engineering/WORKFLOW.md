# 研发流程：从需求开始使用 OpenSpec

> 本文件是研发流程唯一入口，替代自研任务卡与独立任务目录。采用 OpenSpec 原生 `spec-driven` schema，不复制工具模板、不自建变更状态机。
> AI 权限见 [AGENTS](../../AGENTS.md)，验收方法见 [TESTING](./TESTING.md)，文档分工见 [文档索引](../README.md)。这里的 Agent 指研发助手，不是系统内运行的业务 Agent。

## 1. 起点与职责

按“刚收到需求、尚未开始业务开发”组织工程文档。这是本轮确定的工作起点，不是对仓库代码现状的审计结论。

- 需求输入：[requirements](../requirements.md)；已有架构和设计仅作为待复核的方案输入，不自动成为某次变更的批准结论。
- 阶段安排：[PLAN](../PLAN.md)，只记录顺序、依赖、阶段出口，不维护第二份实现任务清单。
- 当前规格：`openspec/specs/<capability>/spec.md`，初始为空，不从未经检查的代码反推需求。
- 活动变更：`openspec/changes/<change-name>/`，真正开始一项需求后再创建。
- 历史记录：`openspec/changes/archive/`，初始为空，不把旧任务包装成已完成变更。

业务范围不因工程文档重建而增删。尚未规格化的需求不等于已批准实现；已生成文档、已实现、已验收分别说明。

## 2. 原生目录与产物

```text
openspec/
  config.yaml                         # 项目上下文与原生产物规则
  specs/                              # 已同步的当前能力规格，初始为空
  changes/
    <change-name>/                     # 按需创建，kebab-case 命名
      .openspec.yaml                  # OpenSpec 变更元数据
      proposal.md                     # 为什么做、改什么、影响什么
      specs/<capability>/spec.md      # 本次行为增量
      design.md                       # 如何实现、取舍、风险与回滚
      tasks.md                        # 可逐项验收的实施步骤
    archive/                          # 完成后由归档流程产生历史目录
```

`<change-name>` 部分是结构说明，不是需要预建的模板。空目录中的 `.gitkeep` 只用于 Git 跟踪。

目录、文件名、模板标题与产物依赖均沿用当前 OpenSpec 内置 `spec-driven`；以原生 `status`、`instructions` 返回的要求为准，不复制或修改一套项目自有模板。新变更由原生 `new change` 创建元数据，再按依赖生成所需产物，不手工预建变更目录或填充空产物。

既有 README、需求输入、PLAN 和工程手册是项目辅助文档，不是 OpenSpec 必建产物：需求输入说明来源与范围，PLAN 只说明阶段依赖，具体规格、设计和实施任务分别进入上述原生产物。不要为开始开发主动重排 `docs/`，另建平行的任务、设计、ADR 或模板目录；额外结构调整须由用户明确提出并确认。

用户已要求保留的旧文档及索引仅作历史资料，不代表完成了 OpenSpec 变更，不迁入 `openspec/changes/archive/`，也不据此自动建立新的归档规则或流程阶段。现有历史入口见 [文档索引](../README.md#9-历史工程文档)。

| 产物 | 回答的问题 | 不承担的职责 |
|---|---|---|
| proposal | 为什么现在做；目标、非目标；新增/修改能力；影响范围 | 不直接授权 L2 实施 |
| specs | 必须具备什么可观察行为；哪些场景证明它 | 不写类名、实现步骤或任务进度 |
| design | 技术方案、替代方案、兼容性、风险、回滚、未决问题 | 不复制完整业务规格 |
| tasks | 按什么顺序实现、测试和交付 | 不代替需求与验收场景 |

产物按工具的依赖关系生成，不要求刚收到需求就一次填满。`propose` 是动作，`proposal.md` 是产物；`apply`、`verify`、`sync`、`archive` 不是额外必建文档。

## 3. 一项需求怎样推进

### 3.1 澄清：explore

先读需求输入和当前规格，明确用户、问题、成功标准、非目标、约束与未知项。未知项必须保留，不由 AI 编成已确认事实。

当前阶段仅允许文档研究；不能为了补全方案读取代码、运行业务测试、初始化数据库或启动服务。进入实际开发时再由该次任务授权代码检查。

第一项业务变更建议围绕 [PLAN](../PLAN.md) 的 S1 数据与样本选取可独立验收的切片，先确定来源、许可、快照、真值依据与样本隔离；不从旧 M 编号任务继续，也不把整个项目塞进一个 change。

### 3.2 提案与规格：propose

使用原生 propose 工作流，或按 CLI 的 `status`、`instructions` 逐个生成产物：

1. proposal 明确目标、非目标、需求来源、允许/禁止改动范围与 L0/L1/L2 级别；
2. delta specs 描述新增、修改、删除的行为与验收场景；
3. design 给出实现方案、兼容性、风险、回滚和未决问题；
4. tasks 将工作拆成可检验的小步，包含测试、对账与交付，不复制规格正文。

范围、行为和验收标准由人确认后才进入 apply。L2 还必须有当次明确的实施批准；文档生成完毕不等于批准。批准依据记录在变更产物或关联 PR 中。

### 3.3 实施：apply

只执行已确认的 tasks；完成一项才勾选一项。出现范围扩大、规格矛盾、依赖变更或未知高风险操作时暂停，先修订对应产物并取得所需批准。

原生 `spec-driven` 的必需产物以 `openspec status` 为准，不通过伪造空 spec 或勾满 tasks 绕过要求。纯错别字等不改变行为的机械修订可直接提交文档 diff，无须虚构产品能力。

### 3.4 验证、审查与实现对账

- 运行 [TESTING](./TESTING.md) 中与变更相关的检查，保留命令、环境、退出码、关键输出与未覆盖项。
- 对照“批准的规格 ↔ 实现 ↔ 测试 ↔ 文档”检查完整性、正确性与一致性；原生 verify 可辅助，但不能替代真实测试。
- 业务逻辑、权限、状态机、契约和 L2 变更需要独立审查。可以使用新的只读审查上下文；纯机械变更不强制子代理。审查者不能批准自己编写的 L2 改动。
- 给审查者提供目标/非目标、批准依据、完整变更 diff、验证输出、风险及回滚。发现至少包含严重程度、位置、触发条件、影响、契约依据、证据与建议。
- 审查结论记录在 PR；未建 PR 时可先写入 tasks 的验收记录。不强制增加 `review.md`、`verification.md` 等平行产物。

对账不是让规格无条件服从代码：

| 差异 | 处理 |
|---|---|
| 实现违反正确规格 | 修实现、补回归 |
| 规格确有错漏 | 先修订提案与规格并批准，再修改实现 |
| 存在未授权行为 | 停止，补审批或撤回该行为 |
| 测试/说明过时 | 按已批准契约修正，不放宽有效断言 |
| 无法判断 | 记录待确认，不能标记验收完成 |
| 无差异 | 记录检查范围与证据，无须制造规格改动 |

### 3.5 规格同步与归档：sync / archive

`sync` 将已批准的 delta specs 合入主规格，不读代码生成需求；`archive` 收束变更并保存历史，可先执行规格同步。

本项目在验证与审查通过后才同步交付态主规格并归档。这是项目约定，不是 OpenSpec 自动强制的审批机制：

1. 确认必需 tasks 完成、验证证据齐全、阻断问题关闭；
2. 查看 delta specs 与当前主规格的差异，处理并行变更冲突；
3. 执行原生 sync 或归档时的同步，确认主规格实际更新；
4. 归档至 `openspec/changes/archive/YYYY-MM-DD-<change-name>/`；
5. 更新追溯链接，检查归档后的规格和文档引用。

不使用强制确认掩盖未完成任务，不跳过验证来制造“已完成”。OpenSpec 允许对不完整变更给出警告后归档，项目的完成门禁仍由人和证据负责。归档也不等于部署上线。

## 4. 规格写法与真源边界

沿用原生标题与关键字，正文可以用中文。每个 Requirement 写一个可观察行为，至少有一个 Scenario，关键异常路径另列场景。

```markdown
## ADDED Requirements

### Requirement: 数据快照可追溯
系统 SHALL 为每次数据准备记录公开来源、获取日期、快照标识与校验和。

#### Scenario: 保存新快照
- **WHEN** 操作者完成一次数据准备
- **THEN** 数据清单包含来源、日期、快照标识与可复核的校验和
```

示例仅解释语法，不是已批准的业务 spec。修改现有行为使用 `MODIFIED Requirements` 并写完整的新要求；删除行为使用 `REMOVED Requirements` 并交代原因和后续处理。不能把旧规格全部复制到每次 change。

需求输入保留原始意图与来源；某能力进入 OpenSpec 后，其详细行为只在主规格及该次增量中维护，输入文档只补指向规格的索引，不跟着复制修改。仍未规格化的输入继续作为澄清材料，不形成第二套当前行为真源。

## 5. 工具接入与可复制命令

本轮已获准安装 OpenSpec CLI **2.3.0**，通过官方 `init --tools none --language Chinese --no-animation` 初始化项目。未生成 IDE 专用集成，也未修改应用依赖或锁文件。安装和升级属于开发工具管理，不是业务功能实现。

Windows 使用用户级 npm 安装；以下为本轮使用的安装命令，其他开发者执行前应确认本机 Node 满足该版本要求（`>=22.20.0`）：

```powershell
npm.cmd install --global @fission-ai/openspec@2.3.0 --registry=https://registry.npmjs.org
```

在仓库根目录检查原生结构：

```powershell
openspec.cmd --version
openspec.cmd list
openspec.cmd list --specs
```

本轮输出分别为 `2.3.0`、`No active changes found.`、`No specs found.`；没有创建业务变更或运行代码测试。新机器的安装状态须重新检查，不由仓库中的配置文件推断。

官方入口：[安装](https://openspec.dev/docs)、[CLI](https://openspec.dev/docs/cli)、[工作流能力](https://openspec.dev/docs/skills)。Windows 示例用 `.cmd` 避免 PowerShell 脚本执行策略影响；其他平台使用 `openspec`。

`init --tools none` 不生成 IDE 指令；需要 IDE 集成时按官方支持列表选择工具并检查将产生的 diff。不要手写一套同名指令冒充官方集成。

开始一项实际需求时，以下为逐步生成路线；`define-data-baseline` 仅是示例名称：

```powershell
openspec.cmd new change define-data-baseline
openspec.cmd status --change define-data-baseline
openspec.cmd instructions proposal --change define-data-baseline
```

根据原生模板写好 proposal 后，再按 status 指示获取 specs、design、tasks 的 instructions。`new change` 只创建元数据，不生成全部文档；`instructions` 只返回说明，不执行实施。

完整产物进入评审时：

```powershell
openspec.cmd validate define-data-baseline --strict --no-interactive
```

本机已按 OpenSpec 完整 profile 安装 12 个工作流（propose、explore、new、continue、apply、update、ff、sync、archive、bulk-archive、verify、onboard）及 router，Qoder 可直接调用。日常主链使用 propose/explore → apply → verify → sync → archive；new+continue 与 ff 是按产物逐步或一次生成提案的替代入口，onboard 仅用于首次熟悉流程，bulk-archive 仅在多变更并行归档时使用。不要假设所有版本命令名相同；CLI 校验只验证文档结构，不证明实现正确。

## 6. Git 与交付

一项变更对应一个可独立验收的 change 和 PR；过大的工作在提案阶段拆成多个切片，不因总路线图存在就一次展开所有 tasks。并行活动任务不超过两个。

- 开工前检查 Git 状态，保留他人已有改动，不自动切分支、暂存、提交或推送。
- 提交信息使用 Conventional Commits；提交目标分支由维护者确认，不沿用脚手架默认分支。
- PR 使用 [原有模板](../../.github/PULL_REQUEST_TEMPLATE.md) 链接变更产物、测试、审查与回滚，不复制完整规格。
- 回滚仅撤销本次明确范围内的改动；未提交工作按本次 diff 反向恢复，不能重置整个工作区。

## 7. 采用依据

- [OpenSpec 官方仓库](https://github.com/Fission-AI/OpenSpec)：原生目录、`spec-driven`、产物依赖与工作流。
- [官方规格写法](https://github.com/Fission-AI/OpenSpec/blob/main/docs/writing-specs.md)：Requirement、Scenario 与 delta 分类。
- [官方配置说明](https://github.com/Fission-AI/OpenSpec/blob/main/docs/customization.md)：仅使用项目级 context/rules，不派生 schema。
- [moneymind 的 openspec 目录](https://github.com/datori/moneymind/tree/main/openspec)：可在 GitHub 核对 `config.yaml`、`specs/`、`changes/` 的实际使用；不据此推断其团队规模或交付质量。

分级授权、独立审查、证据要求是本项目补充约束，落在既有入口和原生产物中，不声称是 OpenSpec 自动提供的门禁。
