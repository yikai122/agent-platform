# 参与开发

本项目基于 FastapiAdmin 脚手架开发实体核验能力。工程采用 OpenSpec 原生 `spec-driven`，当前文档起点不代表已经审计代码或继承旧任务进度。

## 开始前

1. 阅读 [文档索引](docs/README.md)、[阶段路线图](docs/PLAN.md) 和 [研发流程](docs/engineering/WORKFLOW.md)。
2. 检查 `openspec/specs/` 的当前规格与 `openspec/changes/` 的活动变更，避免重复工作。
3. 明确本次目标、非目标、允许/禁止范围、验收和回滚；权限遵循 [AGENTS](AGENTS.md)。
4. 代码检查、测试、数据库初始化或服务启动以当次任务授权为边界。

工程不维护独立需求正文。产品行为只进入 OpenSpec 主规格或活动变更的 delta specs；工程文档只承担索引、路线、流程、测试、追溯和运行职责。

## 一项变更

- 沿用官方 Explore → Propose → Review → Apply → Archive，使用当前 schema 要求的原生产物，不另填任务卡；不得改造流程、格式或目录，强制约束见 [AGENTS §5](AGENTS.md#5-红线)。
- 规格写可观察 Requirement 与 Scenario，tasks 写实施步骤；先批准后 apply，L2 须有当次明确实施授权。
- 一个 change 对应一个可独立验收的 PR；大需求按可交付切片拆分，不按目录数量拆分。
- 有行为增量的变更在实施、测试、独立审查与对账通过后，通过原生 Archive 同步主规格并保存历史；无业务 delta 的纯文档变更按自身范围验收。发现四类产物范围不一致时先 Review 修订，不把“文档任务完成”当成“业务开发完成”。
- 当前追溯使用 `capability → Requirement → Scenario`，不使用旧需求编号作为主键。
- 工具接入与日常命令见 [WORKFLOW §5](docs/engineering/WORKFLOW.md#5-工具接入与日常命令)。

## 文档维护

- 一个事实只维护一处，其他文档链接到真源，不复制需求正文。
- 需求或行为变化先进入 OpenSpec 活动变更；批准后再实施。
- 主规格只维护已同步的当前行为，活动变更只承载本次增量。
- 工程外部参考仅从 [外部参考目录](docs/external/README.md) 进入，不作为需求、审批或验收依据。
- 不新增平行任务卡、模板库、ADR 目录或自研变更生命周期。
- 文档检查、OpenSpec validate、实现验收和上线是不同结论，不互相代替。
- `docs/interview/` 禁止读取、引用、修改、删除或移动，也不得在代码或文档中链接。

## 环境与验证

项目环境、测试命令与适用条件见 [TESTING §3](docs/engineering/TESTING.md#3-环境与检查命令)。脚手架用法参考 [SKILL](SKILL.md)，但不能覆盖项目授权和安全边界。

不得为验证临时修改 Docker、脚手架核心或依赖锁文件；不要直接照搬上游安装、迁移、启动命令。缺环境先报告，由维护者批准对应操作。

进入实现阶段后，在对应 change 或 PR 中记录真实环境、命令、退出码、关键输出和未覆盖项；不在贡献指南中编造跑通记录。

## Git 与 PR

- 修改前检查 Git 状态，保留已有工作；不自动暂存、提交、推送或切换分支。
- 提交信息遵循 [Conventional Commits](https://www.conventionalcommits.org/zh-hans/)：`feat|fix|docs|refactor|test|chore|perf|build|ci(scope): 描述`。
- 使用 [PR 模板](.github/PULL_REQUEST_TEMPLATE.md) 链接 change、capability/Requirement/Scenario、验证输出、独立审查、风险与回滚。
- PR 目标分支由维护者确认，不默认向上游或某个固定分支提交。
- 不绕过 Git hooks，不为通过检查修改无关文件或放宽有效断言。

## 许可与来源

项目许可见 [LICENSE](LICENSE)。引用开源工程经验应注明来源；引入外部代码须先确认许可证和兼容性，不能把上游社区入口当成本项目的贡献入口。
