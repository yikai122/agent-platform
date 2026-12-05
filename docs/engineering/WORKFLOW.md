# 研发流程：OpenSpec 原生 spec-driven

> 本文件是项目研发流程的导航与使用说明，流程定义以已确认版本的 OpenSpec 官方规范为准。采用内置 `spec-driven`，不派生 schema，不自建任务卡、模板库或平行需求文档；强制约束见 [AGENTS §5](../../AGENTS.md#5-红线)。
> AI 权限见 [AGENTS](../../AGENTS.md)，验收命令见 [TESTING §3](./TESTING.md#3-环境与检查命令)，文档分工见 [文档索引](../README.md)。这里的 Agent 指研发助手，不是系统内运行的业务 Agent。

## 1. 起点与唯一真源

工程按“刚收到需求、尚未开始业务开发”组织文档。该起点不是对仓库代码现状的审计结论，也不授权删除或重置已有实现。

| 内容 | 唯一真源 |
|---|---|
| 当次目标、范围与授权 | 用户当次明确指令 |
| 当前行为 | `openspec/specs/<capability>/spec.md` |
| 本次行为增量 | `openspec/changes/<change-name>/specs/<capability>/spec.md` |
| 本次目标、非目标、来源与影响 | 同一 change 的 `proposal.md` |
| 本次方案、风险与回滚 | 同一 change 的 `design.md` |
| 本次实施步骤 | 同一 change 的 `tasks.md` |
| 阶段顺序与出口 | [PLAN](../PLAN.md) |
| 工程外部参考 | 仅从 [文档索引](../README.md#3-工程外部参考) 进入 |

OpenSpec 原生流程不要求独立需求文档。产品行为只维护在主规格或活动变更的 delta specs 中；工程文档不复制需求正文。

## 2. 原生目录与产物

```text
openspec/
  config.yaml                         # 项目上下文与原生产物规则
  specs/
    <capability>/spec.md              # 已同步的当前行为
  changes/
    <change-name>/                     # 原生工具创建，kebab-case 命名
      .openspec.yaml                  # 变更元数据
      proposal.md                     # 为什么做、改什么、影响什么
      specs/<capability>/spec.md      # 本次行为增量
      design.md                       # 如何实现、取舍、风险与回滚
      tasks.md                        # 可逐项验收的实施步骤
    archive/                          # 归档流程产生的历史目录
```

目录、文件名、模板标题与产物依赖均以当前 CLI 的 `status`、`instructions` 返回为准。新变更由原生 `new change` 创建元数据，再按依赖生成所需产物；不手工预建变更目录、空产物或第二套模板。

| 产物 | 回答的问题 | 不承担的职责 |
|---|---|---|
| proposal | 为什么现在做；目标、非目标；新增/修改能力；影响范围 | 不直接授权 L2 实施 |
| specs | 必须具备什么可观察行为；哪些场景证明它 | 不写实现步骤或任务进度 |
| design | 技术方案、替代方案、兼容性、风险、回滚、未决问题 | 不复制完整业务规格 |
| tasks | 按什么顺序实现、测试和交付 | 不代替需求与验收场景 |

`propose`、`apply`、`verify`、`sync`、`archive` 是原生工作流动作，不是额外必建文档。所需产物及生成依赖以当前内置 schema 和 CLI 返回为准，不把目录展示顺序另行规定为强制生命周期。

## 3. 一项需求怎样推进

沿用 [官方 Quickstart](https://openspec.dev/docs/quickstart) 的 Explore → Propose → Review → Apply → Archive。需求明确时可直接 Propose；实施中发现计划有误，修订原产物后继续，不增加新的流程阶段。

### 3.1 澄清：explore

先读用户当次要求、当前规格、活动变更和 PLAN 对应阶段，明确用户、问题、成功标准、非目标、约束与未知项。

- 需求来源可以是用户描述、问题记录或已有研究材料，但不自动成为已批准规格。外部能力参考经目录索引进入；proposal/design 记录采纳、调整或不采纳及理由，经确认的可观察行为进入 specs，参考中的“必做”本身不是验收依据。
- 阻塞实施的未知项必须确认；非阻塞假设明确标注，不能写成事实。
- 代码检查、测试、数据库初始化或服务启动以当次任务授权为边界。

### 3.2 提案与规格：propose

使用原生 propose 工作流，或按 CLI 的 `status`、`instructions` 逐个生成产物：

1. `proposal.md` 明确目标、非目标、需求来源、允许/禁止范围、影响与 L0/L1/L2 级别；
2. delta specs 描述新增、修改、删除的行为与验收场景；
3. 按变更需要及当前 schema 的要求维护 `design.md`，给出实现方案、兼容性、风险、回滚和未决问题；
4. `tasks.md` 将工作拆成可检验的小步，包含测试、对账与交付，不复制规格正文。

生成产物不等于批准；Propose 停在计划，不自动执行代码。

### 3.3 审阅与修订：review

按官方建议审阅 proposal 的问题与范围、specs 的验收行为、tasks 是否覆盖这些规格且没有额外工作，并核对 design 的方案。四类产物须围绕同一变更范围保持一致；发现遗漏或矛盾就修订已有产物，不以新增流程解决。

范围、行为和验收标准由人确认后才进入 Apply。L2 必须有当次明确实施批准；文档迁移任务完成不能代替业务规格对应的实施任务。若当前 tasks 仅覆盖文档，而 specs 仍描述未实施业务目标，须先完成范围审阅与计划修订，不能直接实施或归档。

原生必需产物以 `openspec status`、`instructions` 为准。纯机械文档修订不必虚构产品能力；确无行为增量的纯文档变更可按原生规则使用 `skip_specs: true`，但不能据此跳过仍然存在的业务 delta。

### 3.4 实施与验证：apply

只执行已确认的 tasks；完成一项才勾选一项。出现范围扩大、规格矛盾、依赖变更或未知高风险操作时暂停，修订对应产物并取得所需批准后再继续。中断后从未勾选任务恢复，不增加单独状态体系。

以下是本项目在实施与交付时的验证要求，不是新增的 OpenSpec 生命周期阶段：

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
| 测试/说明过时或比规格新增行为 | 核对批准依据；已确认行为补入 Requirement/Scenario 后同步验证方法，未经确认先暂停；不以手册另立契约，不放宽有效断言 |
| 无法判断 | 记录待确认，不能标记验收完成 |
| 无差异 | 记录检查范围与证据，无须制造规格改动 |

### 3.5 归档：archive

官方 Archive 将已完成变更的 delta specs 合入主规格，并把变更目录移入原生 archive 路径。可按需要使用官方 verify 辅助验证或 sync 单独同步，但二者不构成项目新增的必经阶段，也不读取代码自动生成需求。

本项目仅在相应范围完成验证与审查后归档；有业务 delta 时须有对应实现与验收证据。无业务 delta 的纯文档变更按文档范围验证，不执行业务同步。不能以文档任务完成或 CLI 的 planning complete 代替业务交付：

1. 确认必需 tasks 完成、验证证据齐全、阻断问题关闭；
2. 有 delta specs 时查看其与当前主规格的差异，处理并行变更冲突；纯文档变更确认无待同步行为；
3. 仅对已验收的行为增量执行原生 sync 或归档时的同步，确认主规格实际更新；无业务 delta 时不执行业务同步；
4. 归档至 `openspec/changes/archive/YYYY-MM-DD-<change-name>/`；
5. 更新追溯链接，检查归档后的规格和文档引用。

不使用强制确认掩盖未完成任务，不跳过验证来制造“已完成”。归档也不等于部署上线。

## 4. 规格写法

沿用原生标题与关键字，正文可以使用中文。每个 Requirement 写一个可观察行为，至少有一个 Scenario，关键异常路径另列场景。

```markdown
## ADDED Requirements

### Requirement: 数据快照可追溯
系统 SHALL 为每次数据准备记录公开来源、获取日期、快照标识与校验和。

#### Scenario: 保存新快照
- **WHEN** 操作者完成一次数据准备
- **THEN** 数据清单包含来源、日期、快照标识与可复核的校验和
```

示例仅解释语法，不是已批准的业务 spec。修改现有行为使用 `MODIFIED Requirements` 并写完整的新要求；删除行为使用 `REMOVED Requirements` 并交代原因和后续处理。不能把旧规格全部复制到每次 change。

当前契约使用 `capability → Requirement → Scenario` 定位，不使用旧需求编号作为主键。历史归档保留原编号，仅用于溯源。

## 5. 工具接入与日常命令

项目使用 OpenSpec CLI 与内置 `spec-driven`。安装或升级 CLI 属于开发工具管理，不写入应用依赖或锁文件；其他开发者应先确认本机版本，不由仓库配置文件推断安装状态。

仓库根目录常用命令：

```powershell
openspec.cmd list
openspec.cmd status --change <change-name>
openspec.cmd instructions apply --change <change-name> --json
```

`new change` 只创建变更元数据；`instructions` 返回当前产物的模板与规则，不执行实施。验收与结构校验命令统一见 [TESTING §3](./TESTING.md#3-环境与检查命令)，不在其他入口复制一套不一致的命令。

Windows 示例使用 `openspec.cmd` 以避免 PowerShell 脚本执行策略影响；其他平台使用 `openspec`。CLI 校验只验证文档结构，不证明实现正确。

## 6. 分级授权

| 级别 | 范围 | 实施权限 |
|---|---|---|
| L0 机械 | 格式、import、样板、词条、样式、测试脚手架 | 当次范围内可直接实施，按范围检查 |
| L1 业务 | service、executor、业务 Agent 节点、页面逻辑 | 经确认的变更范围内实施，复核边界与错误路径 |
| L2 高风险 | 数据模型、迁移、Schema、接口、权限、规则内核、评测真值/口径、依赖、CI、Docker、文档体系重建 | 先给方案与影响面，当次明确确认后实施 |

L2 方案必须覆盖改动、影响、兼容性、迁移/回滚和验证。编写者不能独自完成自己的 L2 批准；独立审查不替代人工授权。

## 7. Git 与交付

一项变更对应一个可独立验收的 change 和 PR；过大的工作在提案阶段拆成多个切片，不因总路线图存在就一次展开所有 tasks。并行活动任务不超过两个。

- 开工前检查 Git 状态，保留他人已有改动，不自动切分支、暂存、提交或推送。
- 提交信息使用 Conventional Commits；提交目标分支由维护者确认。
- PR 使用 [模板](../../.github/PULL_REQUEST_TEMPLATE.md) 链接变更产物、测试、审查与回滚，不复制完整规格。
- 回滚仅撤销本次明确范围内的改动；未提交工作按本次 diff 反向恢复，不能重置整个工作区。

## 8. 采用依据

- [官方 Quickstart](https://openspec.dev/docs/quickstart)：Explore、Propose、Review、Apply、Archive 与标准变更产物。
- [OpenSpec 官方文档](https://openspec.dev/docs)：规格、CLI 与配置说明；具体语法与必需产物以项目已确认版本的内置 schema、模板及 CLI 说明为准。
- [OpenSpec 官方仓库](https://github.com/Fission-AI/OpenSpec)：原生实现与版本来源；不得为项目改写官方安装包、技能或模板。

分级授权、独立审查和证据要求是本项目补充约束，落在既有入口和原生产物中，不声称是 OpenSpec 自动提供的门禁。
