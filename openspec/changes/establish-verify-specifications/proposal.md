# Proposal

## Why

当前工程同时维护 `docs/requirements.md`、OpenSpec 规格、测试覆盖和追溯表，需求编号与章节引用分散，容易形成平行真源。为严格采用 OpenSpec 原生体系，需要把产品需求迁入 proposal 与 capability specs，并重建工程文档索引和引用关系。

## What Changes

- 将现有产品需求迁移为 `establish-verify-specifications` 的 proposal 与九个 capability delta specs。
- 删除 `docs/requirements.md`，不再维护 OpenSpec 体系之外的需求正文。
- 按能力域重新组织需求顺序，移除旧 `FR-*`、`NFR-*` 编号；追溯改按 capability、Requirement 与 Scenario 定位。
- 重构 `docs/README.md`、`docs/PLAN.md`、`docs/engineering/` 下工程手册以及根 README、CONTRIBUTING、PR 模板，使文档只承担索引、路线、流程、测试、追溯和运行职责。
- 建立 `docs/external/` 外部参考目录，将范围裁决与项目外部参考资料拆分迁移，只通过目录索引访问；工程规格与工程文档不复制外部参考内容。
- 更新 `openspec/config.yaml` 的项目上下文，移除对 `docs/requirements.md` 的依赖。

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
- `controlled-agent`: 困难样本受控增强、工具边界、结构化输出、预算终止、降级、人工改判与模型主备。
- `trace-and-replay`: Trace 关联、关键步骤、判定追溯、静态回放与信息最小化。
- `evaluation-and-iteration`: 指标口径、同集对照、失败注入、版本化报告、badcase 归因与回归。
- `delivery-evidence`: 范围冻结、完成定义、演示样例、复跑说明和边界表达。
- `demo-web`: 脚手架演示网站、单条输入、作业状态、结果与 Trace 展示、页面五态和结论变更可见性。
- `demo-operations`: 现有链路上线、演示账号、健康检查、成本控制、备份回滚、公网暴露面和作业幂等。
- `document-qa`: 默认关闭的只读文档问答旁路、固定语料、引用、拒答、预算和评估。

### Modified Capabilities

无。当前 `openspec/specs/` 为空，本变更首次建立能力规格。

## Impact

- 影响文档与规格：`openspec/changes/establish-verify-specifications/`、`openspec/config.yaml`、`docs/`、根 README、CONTRIBUTING、PR 模板。
- 不影响业务代码、API、数据库、依赖、CI、Docker 或部署脚本。
- 旧需求编号不再作为当前契约标识；历史归档保留原编号，仅用于溯源。
- 授权级别：L2 文档体系重建。用户已当次明确要求按 OpenSpec 重构全部相关文档。
