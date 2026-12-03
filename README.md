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

当前已完成 **v5.2 文档范围定义**，工程实现尚未据此完成。

- 网站、Web API 和部署能力仍属于待实现项；
- 运行证据状态以 [TRACEABILITY.md](docs/engineering/TRACEABILITY.md) 为准；
- 不得把文档存在表述为功能已上线。

## 快速开始

按以下顺序阅读和推进：

1. 阅读 [需求摘要](docs/requirements-summary.md)；
2. 阅读 [架构速览](docs/architecture.md)；
3. 按 [实施计划](docs/PLAN.md) 准备数据、样本与基线；
4. 按 [输入输出与 Web 契约](docs/design/06-io-contracts.md) 实现运行入口；
5. 按 [Agent 运行时设计](docs/design/03-agent-runtime.md) 实现最小 Agent；
6. 按 [评测设计](docs/design/05-evaluation-and-iteration.md) 生成对照报告；
7. 按 [演示网站设计](docs/design/07-demo-and-repro.md) 实现面试官自助测试；
8. 按 [运行手册](docs/engineering/RUNBOOK.md) 复跑实验、部署和回滚。

具体命令以实现后的脚本为准；当前文档不承诺尚未实现的命令。

## 文档入口

- [文档索引与唯一真源](docs/README.md)
- [需求规格说明书](docs/requirements.md)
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

涉及代码、数据库迁移、依赖、CI、Docker 或 `deploy.sh` 的实施需另开任务，并按 L2 规则确认影响面。
