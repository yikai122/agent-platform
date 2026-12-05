# 参与开发

本项目基于 FastapiAdmin 脚手架开发实体核验能力。当前工程起点是需求澄清与文档建设，不从已有代码或旧任务推断完成状态。

## 开始前

1. 阅读 [文档索引](docs/README.md)、[需求输入](docs/requirements.md) 与 [阶段路线图](docs/PLAN.md)。
2. 按 [WORKFLOW](docs/engineering/WORKFLOW.md) 使用 OpenSpec 原生流程；检查当前规格和活动变更，避免重复工作。
3. 明确本次目标、非目标、允许/禁止范围、验收和回滚；权限遵循 [AGENTS](AGENTS.md)。
4. 本轮仅建设文档，不读取业务代码。开始实际开发需另有明确任务授权。

## 一项变更

- 用原生 proposal、specs、design、tasks 完成澄清与方案确认，不另填任务卡。
- 规格写可观察行为，tasks 写实施步骤；先批准后 apply，L2 须有当次明确实施授权。
- 一个 change 对应一个可独立验收的 PR；大需求按可交付切片拆分，不按目录数量拆分。
- 实施、测试、独立审查与对账通过后，同步主规格并归档；不把“已生成文档”当成“已完成开发”。
- 工具接入及操作命令统一见 [WORKFLOW §5](docs/engineering/WORKFLOW.md#5-工具接入与可复制命令)。

## 环境与验证

项目环境、测试命令与适用条件见 [TESTING §3](docs/engineering/TESTING.md#3-环境与检查命令)。脚手架用法参考 [SKILL](SKILL.md)，但不能覆盖项目授权和安全边界。

不得为验证临时修改 Docker、脚手架核心或依赖锁文件；不要直接照搬上游安装、迁移、启动命令。缺环境先报告，由维护者批准对应操作。

业务规格初始为空，业务测试未执行。进入实现阶段后，在该 change 中记录真实环境、命令和输出；不在贡献指南中编造跑通记录。

## Git 与 PR

- 修改前检查 Git 状态，保留已有工作；不自动暂存、提交、推送或切换分支。
- 提交信息遵循 [Conventional Commits](https://www.conventionalcommits.org/zh-hans/)：`feat|fix|docs|refactor|test|chore|perf|build|ci(scope): 描述`。
- 使用 [PR 模板](.github/PULL_REQUEST_TEMPLATE.md) 链接 change、规格、验证输出、独立审查、风险与回滚。
- PR 目标分支由维护者确认，不默认向上游或某个固定分支提交。
- 不绕过 Git hooks，不为通过检查修改无关文件或放宽有效断言。

## 许可与来源

项目许可见 [LICENSE](LICENSE)。引用开源工程经验应注明来源；引入外部代码须先确认许可证和兼容性，不能把上游社区入口当成本项目的贡献入口。
