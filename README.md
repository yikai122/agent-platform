# Agent Platform · module_verify

基于 GLEIF 公开数据的实体名单核验 Agent 闭环项目。项目目标不是交付生产级 Agent，而是证明能够完成：

```text
需求定义 → 公开数据 → 确定性基线 → 有限 Agent 增强
        → 规则判定 → Trace → 对照评测 → badcase 回归
        → 脚手架演示网站 → 现有链路上线
```

## 项目定位

- **目标岗位**：初级 AI 应用 / Agent 开发岗位；
- **核心场景**：实体名单逐行核验，输出 `AUTO / MULTI / UNABLE`；
- **数据来源**：GLEIF 官方公开数据；
- **交付重点**：最小可运行闭环、真实评测证据、脚手架演示网站、可复跑与可回滚材料；
- **明确不做**：生产级平台、Multi-Agent、RAG、MCP、长期记忆、多租户、CSV 批量上传、复杂管理后台。

## 当前冻结范围

| 必须完成 | 说明 |
|---|---|
| 公开数据与样本 | 固定快照、调试集、留出集、真值依据 |
| 确定性基线 | 名称归一化、候选召回、排序、三档判定 |
| 最小 Agent | 只处理困难样本，有限工具、有限预算、可降级 |
| 规则判定 | 模型不能直接放行，AUTO 必须有确定性证据 |
| Trace/Replay | 模型、工具、候选、规则、成本、终止原因可追溯 |
| 对照评测 | 基线与 Agent 同集比较质量、成本、时延 |
| badcase 迭代 | 至少一次归因、改动、回归与前后对比 |
| 脚手架演示网站 | 预置样例、单条输入、结果/Trace/评测展示 |
| 演示环境上线 | 现有链路部署、健康检查、日志、备份与回滚 |

## 当前状态

工程文档按“刚收到需求、尚未开始业务开发”建立，采用 OpenSpec 原生 `spec-driven` 流程。已有业务文档保留为需求与方案输入，不继承旧任务进度。

- `openspec/specs/` 初始无业务规格，`openspec/changes/` 尚无活动变更或归档记录；
- 阶段状态见 [PLAN](docs/PLAN.md)，验收证据见 [TRACEABILITY](docs/engineering/TRACEABILITY.md)；
- 本轮没有读取业务代码，以上是开发组织起点，不是代码现状审计，不代表功能已上线。

## 公网演示与源码

- 公网演示地址：发布时补充；
- Git 仓库地址：提供后补充；
- 演示账号：通过私密方式单独发放，不在公开文档中写死通用密码；
- 公网游客仅查看项目介绍、预置样例说明和公开摘要，不开放管理后台、原始数据、完整留出集真值、日志或凭证；
- 暴露边界以 [演示网站与复跑设计](docs/design/07-demo-and-repro.md) 为准。

## 快速开始

按以下顺序阅读和推进：

1. 阅读 [研发流程](docs/engineering/WORKFLOW.md) 和 [AI 协作边界](AGENTS.md)；
2. 从 [需求输入](docs/requirements.md) 澄清问题、范围、成功标准和未知项；
3. 按 [阶段路线图](docs/PLAN.md) 选择首个可独立验收的需求切片；
4. 使用 OpenSpec 生成 proposal、增量 specs、design、tasks，确认后再 apply；
5. 实施后完成 [测试验收](docs/engineering/TESTING.md)、独立审查和规格对账；
6. 同步主规格并归档，按实际证据更新 [追溯记录](docs/engineering/TRACEABILITY.md) 和 [运行手册](docs/engineering/RUNBOOK.md)。

具体命令以实现后的脚本为准；当前文档不承诺尚未实现的命令。

## 文档入口

- [文档索引与唯一真源](docs/README.md)
- [需求输入](docs/requirements.md)
- [OpenSpec 原生研发流程](docs/engineering/WORKFLOW.md)
- [需求摘要](docs/requirements-summary.md)
- [架构速览](docs/architecture.md)
- [设计文档索引](docs/design/README.md)
- [实施计划](docs/PLAN.md)
- [测试与验收](docs/engineering/TESTING.md)
- [需求追溯矩阵](docs/engineering/TRACEABILITY.md)
- [运行手册](docs/engineering/RUNBOOK.md)

## 完成标准

项目只有在以下证据齐全后才算完成：

- 可运行基线；
- 可运行最小 Agent；
- 至少一条完整 Trace；
- 同一留出集上的对照评测；
- 至少一个 badcase 回归；
- 可复跑说明；
- 面试官可通过网站完成预置样例和单条输入；
- 网站展示与后端结果、Trace 和评测报告一致；
- 演示环境可按 RUNBOOK 部署、验证和回滚；
- 诚实的边界与未实现项说明。

只有需求文档、架构图、成功样例或静态截图，不算完成。

## 与脚手架的关系

项目在当前 FastapiAdmin 脚手架内开发：

- 后端能力位于 `app/plugin/module_verify`；
- 演示前端使用 `frontend/web`；
- 复用现有登录、RBAC、菜单、插件发现和响应信封；
- 部署复用现有 Nginx、后端服务和 `deploy.sh`；
- 不另起项目，不修改脚手架核心。

进入代码开发需明确的变更任务；涉及数据库迁移、依赖、CI、Docker 或 `deploy.sh` 等 L2 项时，先确认影响面并取得当次实施批准。
