# 架构决策记录（ADR）

> 当前范围依据 [requirements.md](../requirements.md) v5.2。旧决策保留用于追溯，但只有 `accepted` 条目约束当前实现。
>
> 本表替代旧的 28 条“全部 accepted”口径。文档化日期：2026-12-03；旧决策原日期未单独记录。

## 1. 当前有效决策

| ADR | 状态 | 决策 | 取舍 |
|---|---|---|---|
| ADR-01 | accepted | 使用单 Agent，不做 Multi-Agent | 保持可复现、可预算、可审计；放弃角色分工 |
| ADR-02 | accepted | 模型只产候选与解释，规则负责最终判定 | 限制模型能力，换取确定性与可验证性 |
| ADR-03 | accepted | AUTO 必须满足确定性证据门槛 | 可能降低覆盖率，但避免模型直接放行 |
| ADR-11 | accepted | 只使用 GLEIF 公开数据，不做实时多源接入 | 范围可控；结论不能外推到生产多源场景 |
| ADR-12 | accepted | 不修改脚手架核心，项目能力独立实现 | 升级安全；受现有底座边界约束 |
| ADR-14 | accepted | 版本、阈值与预算通过配置文件或 manifest 固定 | 便于复现；不建设运行时配置中心 |
| ADR-16 | accepted | 数据真实性、样本版本与可复现是一等约束 | 增加准备成本，换取可验证证据 |
| ADR-17 | accepted | 设计文档按主题组织，优先级只属于 PLAN | 避免同一事实多处维护 |
| ADR-18 | accepted | 不做客户现场或驻场交付 | 聚焦求职项目闭环 |
| ADR-20 | accepted | 名单核验作为权威主数据对齐实例 | 场景与规则解耦，但不建设通用平台 |
| ADR-26 | accepted | Agent 采用结构化 Act/Observe 受控循环 | 保留可审计循环，不采用自由文本驱动 ReAct |
| ADR-27 | accepted | Prompt、工具与版本资产以只读文件和 manifest 管理 | 降低复杂度；不建设 Registry 管理后台 |
| ADR-30 | accepted | 基线优先，Agent 增强失败不得劣化基线 | 保证可靠性；允许 Agent 无整体收益 |
| ADR-31 | accepted | 复用 FastapiAdmin 脚手架的登录、RBAC、菜单、插件发现、API 信封和前端体系 | 保持工程一致；受现有底座边界约束 |
| ADR-32 | accepted | 演示站只开放预置样例和单条自定义输入 | 满足自助测试；不开放批量、匿名或任意工具调用 |
| ADR-33 | accepted | 使用现有 Nginx、后端、`frontend/web` 和 `deploy.sh` 链路部署演示环境 | 复用发布与回滚能力；不引入新部署平台 |

## 2. 已废弃或已替代决策

| ADR | 状态 | 原决策 | 替代关系 / 原因 |
|---|---|---|---|
| ADR-04 | superseded | 文档 RAG 与实体 RAG 分工 | v5.1 将 RAG 移出冻结范围 |
| ADR-05 | superseded | PostgreSQL + pgvector | 当前不强制数据库与向量扩展 |
| ADR-06 | superseded | 语义召回默认关闭 | 当前不实现语义召回 |
| ADR-07 | superseded | 规划只做计划产物 | 最小 Agent 不要求独立规划阶段 |
| ADR-08 | superseded | 记忆只产候选 | 当前不实现长期记忆 |
| ADR-09 | superseded | HITL 只保留改判/回滚 | 当前不要求人工工作流 |
| ADR-10 | superseded | 不做 Shadow 实现 | 当前不涉及灰度与 Shadow |
| ADR-13 | superseded | 放弃多数据库兼容 | 当前不强制数据库选型 |
| ADR-15 | superseded | Agent 编排选 LangGraph | 当前未引入编排依赖，采用最小受控循环 |
| ADR-19 | superseded | P1/P2 分级的评测与迭代范围 | 由 PLAN 的 S1—S7 最小阶段替代 |
| ADR-21 | superseded | 5 个基础工具 + 1 个语义工具 | 当前只保留失败模式驱动的必要工具 |
| ADR-22 | superseded | 文档 RAG 只读问答旁路 | v5.1 将 RAG 移出冻结范围 |
| ADR-23 | superseded | MCP 只读工具出口 | v5.1 将 MCP 移出冻结范围 |
| ADR-24 | superseded | 离线 A/B + 在线稳定分流 | 当前只做离线同集对照，不做在线分流 |
| ADR-25 | superseded | 表结构参考 Agno，运行时不依赖 Agno | 当前不强制借鉴 Agno 表结构 |
| ADR-28 | superseded | 企业最小可用 RAG 切片 | v5.1 将 RAG 移出冻结范围 |
| ADR-29 | superseded | 采用 CLI、notebook 或最小服务实现，不要求前端或部署 | 由 ADR-31/32/33 替代：v5.2 要求脚手架演示站与现有链路上线 |

## 3. 决策状态说明

- `accepted`：约束当前 v5.2 范围与未来实现；
- `superseded`：仅作历史记录，不得作为实现依据；
- 新增 Web 与部署决策只定义目标架构，本轮文档实施不修改代码或部署文件。

## 4. 新 ADR 模板

```markdown
### ADR-NN <决策标题>

- 状态：proposed | accepted | superseded
- 日期：YYYY-MM-DD
- 关联：<supersedes ADR-XX / 被 ADR-YY 替代>

**背景与问题**
<约束与不决策的后果>

**候选方案**
- A：<方案与代价>
- B：<方案与代价>

**决策**
<选定方案与理由>

**影响与后果**
<范围、兼容性、复跑与回滚影响>
```
