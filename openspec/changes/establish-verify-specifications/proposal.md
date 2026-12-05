# Proposal

## Why

本变更最初用于迁移规格与工程文档。用户现已确认主核验闭环重写方案，并明确“旧代码删了就行”及“我已经配置好api。执行吧”；本轮依据现有规格重写核验前后端，解决旧批量同步实现与单条异步、受控 Agent 目标不一致的问题。原文档证据不代表业务验收。

## What Changes

- 将现有产品需求迁移为 `establish-verify-specifications` 的 proposal 与九个 capability delta specs。
- 删除 `docs/requirements.md`，不再维护 OpenSpec 体系之外的需求正文。
- 按能力域重新组织需求顺序，移除旧 `FR-*`、`NFR-*` 编号；追溯改按 capability、Requirement 与 Scenario 定位。
- 重构 `docs/README.md`、`docs/PLAN.md`、`docs/engineering/` 下工程手册以及根 README、CONTRIBUTING、PR 模板，使文档只承担索引、路线、流程、测试、追溯和运行职责。
- 建立 `docs/external/` 外部参考目录，将范围裁决与项目外部参考资料拆分迁移，只通过目录索引访问；工程规格与工程文档不复制外部参考内容。
- 更新 `openspec/config.yaml` 的项目上下文，移除对 `docs/requirements.md` 的依赖。
- 本轮保留现有目录与文档职责，在 AGENTS 中加入已确认的 OpenSpec 原生约束；撤除此前新增的自定义流程、任务与引用，说明官方 Explore → Propose → Review → Apply → Archive 的用法。
- 保持原生 OpenSpec 结构、schema、模板和元数据；允许新增实现及测试所需业务文件，不新增平行文档体系，不执行同步与归档。
- **BREAKING**：移除旧 `/verify/job`、`/verify/row` 和 CSV/XLSX 上传业务，以 `/verify/runs` 单条 JSON 异步契约重建，不提供旧接口兼容层。
- 实现参考数据质量、确定性核验、受控 Agent、Trace/Replay、人工改判、评测和 Web；包含代码级幂等、限流、预算。文档问答、移动端、部署仍不在本轮实施范围。
- 将静态回放的零外部调用与业务只读边界写入规格；补齐 Function calling、工具结果规范化与截断、上下文裁剪，以及问答启用后的混合检索与元数据过滤契约。

## Product Non-Goals

- 不实现生产级完整 Agent、通用企业助手或商业交付。
- 不实现 Multi-Agent、开放式自由 ReAct、复杂长期规划、MCP 或长期记忆。
- 不实现多租户、SSO、完整审批流、双控、数据域隔离、高可用、容灾、灰度发布、线上 A/B 或完整 SLO。
- 不实现复杂管理后台、工作流引擎、权限平台、CSV 批量上传、公开匿名执行或多租户自助服务。
- 不实现上传式或通用文档知识库、多格式解析、多轮问答、查询改写或生成式微调。
- 除下列经批准的 `document-qa` 选做切片外，不扩展通用文档 RAG。

## Scope Change Note

v5.2 曾将文档 RAG 列为不做项；v5.3 经用户明确批准新增默认关闭、可独立裁剪的 `document-qa` 旁路。本变更迁移的是 v5.3 的已批准范围：该旁路不改变主闭环完成定义，也不表示已经实现。

## Capabilities

### New Capabilities

- `reference-data`: GLEIF 公开数据、质量检查、样本分层、真值依据与版本固定。
- `entity-verification`: 名称归一化、候选召回与排序、三档判定、AUTO 证据门槛和基线结果。
- `controlled-agent`: 困难样本受控增强、Function calling、工具边界、观察规范化与截断、上下文裁剪、结构化输出、预算终止、降级、人工改判与模型主备。
- `trace-and-replay`: Trace 关联、关键步骤、判定追溯、零外部调用且不改写业务状态的静态回放与信息最小化。
- `evaluation-and-iteration`: 指标口径、同集对照、失败注入、版本化报告、badcase 归因与回归。
- `delivery-evidence`: 范围冻结、完成定义、演示样例、复跑说明和边界表达。
- `demo-web`: 脚手架演示网站、单条输入、作业状态、结果与 Trace 展示、页面五态和结论变更可见性。
- `demo-operations`: 现有链路上线、演示账号、健康检查、成本控制、备份回滚、公网暴露面和作业幂等。
- `document-qa`: 默认关闭的只读文档问答旁路、固定语料、混合检索、元数据过滤、引用、拒答、预算和评估。

### Modified Capabilities

无。主规格尚未同步；九个 capability 仍是本变更目标。本轮实施范围与待授权部分见 design 和 tasks，只有真实完成并验证的任务才勾选，未实施目标不因代码交付自动同步。

## Impact

- 影响文档与规格：`openspec/changes/establish-verify-specifications/`、`openspec/config.yaml`、`docs/`、根 README、CONTRIBUTING、PR 模板。
- 业务影响：`backend/app/plugin/module_verify/`、核验相关测试、追加 Alembic 迁移、核验菜单权限、`frontend/web` 核验页面/API/词条，以及配置示例。历史业务数据与快照保留，仅增量迁移。
- 禁止修改脚手架核心、认证/RBAC实现、AI模块、调度、依赖、CI、Docker和部署脚本；无提交、推送、真实环境迁移或部署授权。
- 旧需求编号不再作为当前契约标识；历史归档保留原编号，仅用于溯源。
- 授权级别：L2。用户已确认主闭环重写方案及执行，包含接口、规则、模型增量、评测口径与核验菜单权限。真实模型使用受控环境配置，不保存密钥；备用模型及真实真值缺失不阻塞代码，但相应真实验收保持未完成。
- 需求来源：本轮文档评估与用户确认；能力参考经 [外部参考索引](../../../docs/external/README.md) 进入，采纳映射见 design。外部材料本身不作为审批、验收或已实现证据。
- 兼容性与回滚：旧业务接口破坏性下线；脚手架响应、认证保持兼容。数据库仅追加迁移、不清历史记录。回滚仅恢复本轮代码diff，新增数据保留；真实数据库降级需另行备份与确认。
