# Design

## Context

动机与范围见 [proposal.md](./proposal.md)。原独立需求正文已迁移，原文档任务已完成；九份业务目标仍位于本变更，主规格尚未同步。本轮按用户确认修正原生流程说明、加入红线，保留契约一致性与能力映射修订，不把原迁移验收作为业务实现的验收。

前次范围为文档迁移与修订，以下 Decisions 1—6、原迁移步骤保留其历史依据。本次用户已确认主核验闭环重写及执行，当前实施方案见 Decisions 7，替代历史段落中的“仅文档、禁止业务实施”限制。OpenSpec 原生结构不变，文档问答仍为本轮不实施的选做目标。

## Goals / Non-Goals

**Goals:**

- 让活动变更成为本次产品需求的唯一增量载体，主规格在归档后承载当前行为。
- 按 capability 重组需求顺序，移除旧编号，使用 Requirement 与 Scenario 作为契约定位方式。
- 让工程文档只承担索引、路线、流程、测试、追溯与运行职责，不再复制需求正文。
- 将范围裁决与项目外部参考资料迁移到 `docs/external/`，工程文档只保留目录索引入口，不复制外部参考内容。
- 提供可执行、可验证、可回滚的文档迁移任务。

**Non-Goals:**

- 不修改非核验业务、脚手架核心、认证/RBAC实现、AI模块、调度、依赖、CI、Docker或部署脚本；不清数据库、快照或旧迁移。
- 不从代码现状反推并批准需求，不声明功能已完成。
- 不新增自定义 OpenSpec schema、目录层级或平行任务体系。
- 不读取、引用、修改、删除或移动 `docs/interview/`。

## Decisions

### 1. 使用九个 flat capability 路径

采用 `reference-data`、`entity-verification`、`controlled-agent`、`trace-and-replay`、`evaluation-and-iteration`、`delivery-evidence`、`demo-web`、`demo-operations`、`document-qa` 九个平级 capability，与 proposal 保持一致。`document-qa` 是 v5.3 批准的默认关闭选做切片，不改变主闭环完成定义；其余产品非目标在 proposal 与 `delivery-evidence` 中冻结。

替代方案是按旧 `FR` 分组建立多个目录。该方案会延续旧编号与平行分类，且部分需求跨多个组，因此不采用。

### 2. 移除旧需求编号，以能力与语义名称定位

当前契约不再使用 `FR-*` / `NFR-*` 编号。每个 capability 内部按业务链路重新排序，追溯与测试覆盖使用 `capability → Requirement → Scenario` 定位。

替代方案是保留编号并重新连续编号。该方案仍把编号作为跨文档主键，容易在需求增删后再次错位，也不符合 OpenSpec 以语义需求为契约的原生方式，因此不采用。

### 3. 沿用官方流程与原生产物职责

采用 [官方 Quickstart](https://openspec.dev/docs/quickstart) 的 Explore → Propose → Review → Apply → Archive；使用项目已确认版本的内置 schema、模板与 CLI 说明，不改造官方流程、文档格式或目录结构。强制红线只维护在 [AGENTS §5](../../../AGENTS.md#5-红线)，工程手册说明原生用法而不另立流程。

proposal、specs、design、tasks 应描述同一变更范围。当前文档迁移与契约修订不等于业务实施；九份目标尚无配套业务实施验收，不能据此进入业务 Apply 或 Archive。后续须先按官方 Review 审阅并修订现有计划，不以增设流程、伪造任务完成或设置 `skip_specs` 掩盖范围不一致。

本轮仅删除此前新增的附加流程说明、配套任务与引用，保留规格文件及有效契约修订，不移动或新增文件，不修改元数据，不同步主规格或归档。

不采用自定义生命周期、平行需求库或提前同步目标行为。原生格式校验用于检查结构，不能替代同一变更范围的语义审阅与实际实现验证。

### 4. 工程文档按单一职责重构

- `docs/README.md`：总索引、真源边界、唯一外部参考入口。
- `docs/PLAN.md`：阶段顺序与出口，不复制需求正文。
- `docs/engineering/WORKFLOW.md`：原生 OpenSpec 流程与授权边界。
- `docs/engineering/TESTING.md`：唯一验收命令入口与测试类型。
- `docs/engineering/TRACEABILITY.md`：能力、需求、测试与证据映射方法。
- `docs/engineering/RUNBOOK.md`：运行、排障、备份与回滚步骤。
- 根 README、CONTRIBUTING、PR 模板：项目入口、贡献要求与交付清单。

替代方案是继续维护详细需求、设计与任务章节。该方案会复制 OpenSpec 内容并产生多个真源，因此不采用。

### 5. 外部参考目录化

`docs/external/` 是非规范性外部参考目录：`scope-baseline.md` 只维护知识点档位与取舍方法，`job-map.md` 集中维护项目外部参考资料。`docs/external/README.md` 是唯一目录索引；`AGENTS.md` 只保留一个指向该索引的全局入口。工程规格与工程文档不复制外部参考内容，也不把外部参考作为审批、验收或完成判定依据。

替代方案是继续保留根目录范围基线并在工程文档中零散提及外部参考。该方案会混合产品契约与外部材料，因此不采用。

### 6. 能力采纳与契约定位

参考来源统一从 [外部参考索引](../../../docs/external/README.md) 进入。本表记录本轮批准的采纳与范围处理，不复制参考正文，也不将参考中的“必做”自动提升为验收要求；具体行为只以对应 spec 为准。

| 能力方向 | 本轮处理 | 契约定位 |
|---|---|---|
| 公开数据、分层与真值 | 保留既有目标，不调整数据来源或评测真值 | `reference-data` 的数据边界、质量检查、样本分层与真值要求 |
| 实体匹配与确定性规则 | 保留既有目标，不修改阈值或判定口径 | `entity-verification` 的归一化、候选、三档判定与 AUTO 门槛 |
| 后端与 Web 交付 | 保留复用脚手架、单条输入和同链路边界 | `demo-web` 的复用脚手架演示站点、Web 不承载判定逻辑 |
| Function calling | 采纳；不能用任意 JSON 文本冒充工具协议 | `controlled-agent` → Function calling 动作协议 |
| 工具结果与上下文 | 采纳；分别约束单次 Observation 与累计输入窗口 | `controlled-agent` → 工具结果规范化与截断；上下文窗口管理 |
| Agent 安全与可靠性 | 保留白名单、预算、降级、主备及人工记录边界 | `controlled-agent` 的现有相关 Requirement |
| 可观测性与静态回放 | 修正为零外部调用、业务状态不变，差异报告独立保存 | `trace-and-replay` → 静态回放 |
| 评测、Prompt 回归与迭代 | 保留版本化对照、双模型、badcase 与无效迭代；不改统计口径 | `trace-and-replay` → 关键步骤记录；`evaluation-and-iteration` 的版本化报告与回归要求 |
| RAG 检索 | 问答启用后采纳，仍为选做切片；不选择具体库或新增部署面 | `document-qa` → 混合检索；元数据过滤；索引可复现 |
| RAG 回答与评估 | 保留引用、拒答、单轮预算及旁路隔离 | `document-qa` 的现有相关 Requirement |
| 发布、安全与证据 | 保留最小演示范围与真实性约束 | `demo-operations`、`delivery-evidence` |
| 其他外部参考项 | 本轮不自动转为新承诺；选做需触发证据和独立批准，只讲不做不生成代码任务 | 后续对应 proposal 记录采纳、调整或不采纳及理由 |

本轮不选择模型服务、SDK、检索库、融合算法或数值预算；这些实现决策须在业务实施前按原生流程明确到对应 design。验收场景在规格中定义，测试方法与证据分别链接 TESTING、TRACEABILITY，不再增加能力清单文件。

### 7. 已批准的主核验闭环重写

**授权与范围**：用户确认删除旧业务代码、不留兼容层，已提供模型配置并要求执行。覆盖主闭环与代码级成本/限流；部署和文档问答不纳入本次实施。原第1—6组文档验收记录保留，不能用于本轮代码验收。

**参考与分层**：来源经外部参考索引进入。Agno v2.5.8（Apache-2.0）采纳runs资源和提交/轮询分离；OpenAI Agents SDK v0.6.5（MIT）采纳严格工具Schema、调用关联及有界循环。使用已有openai SDK，不引入Agent框架，不复制通用会话或多媒体。业务按controller/service/crud/model/schema，保留自动发现、AuthPermission、OperationLogRoute、统一响应及分页；新接口HTTP200与OpenAPI一致。

**接口**：`POST /verify/runs`接受name/country/lei或sample_id二选一的严格JSON；`GET /runs`、`GET /runs/{run_id}`查询；子资源trace、replay、reviews和retry分别承载轨迹、只读回放、追加改判和失败后显式重试；samples、evaluations只读。旧/job、/row及CSV/XLSX上传下线。所有自定义作业按创建者隔离；未登录401、无权限403、越权对象404。前端不能提交模型、工具、规则或任意URL参数。

**执行器**：插件APIRouter lifespan管理进程内异步循环，以数据库持久queued记录和原子领取实现执行。禁止使用响应BackgroundTasks（脚手架操作日志会覆盖response.background）。只领取已提交记录，owner token防迟到写，心跳20秒/租约60秒；启动和周期扫描过期任务标failed/EXECUTOR_CRASH，不自动重跑，不做step checkpointer。GET无业务写入。

**幂等与预算**：用户+规范输入+数据/规则/模型/Prompt/Agent/工具版本+有效运行模式构成指纹；运行中合并，完成复用，失败允许显式新尝试。数据库唯一索引防并发重复（`uq_verify_job_dedupe_key`、`uq_verify_job_active_owner`）。模型尝试最多4次、工具2次、总时限30秒、累计6000 token、单次输出512 token；每用户每分钟5次新提交及1个活动作业。SDK自动重试关闭，主备与有限429/5xx/超时重试统一计量。请求限流与费用预算分离；调用前预留、调用后记账，未知用量保持null，不释放为零费用。价格与单次/每日费用上限须配置，缺失时基线继续、模型不执行。

**数据与内核**：GLEIF是参考证据而非人工真值；快照质量报告检查必需字段、重复、LEI格式及来源状态，冲突不静默覆盖，不发布坏版本。内核保持标准库纯函数，只有唯一候选、LEI明确、辖区一致、字段完整、来源可用且阈值/分差满足才AUTO。初始0.92/0.75/0.03与候选上限50是待校准配置，不冒充验证依据。结果均记录主要原因码；模型候选必须快照查证。增强失败保持基线，不以档位升高直接判断质量提升。

**模型与工具**：复用脚手架OPENAI_*环境配置；插件可配置备用模型与预算，不读取回显密钥、不写真实配置。固定主备，无配置时零外调并标记原因。只读search_entities/get_entity白名单，每轮最多一个真实Function call；伪调用、多动作、非法参数不执行。Observation包含call_id、success/empty/error、证据、摘要和truncated；窗口裁剪保留安全约束、基线、必要观察和调用配对，无法满足预算即终止。结构化模型输出只作为建议。

**Trace与Replay**：保存可重算的候选证据、输入、规则配置/版本、模型建议、调用用量及摘要；不保存CoT、原始Prompt、密钥或完整工具响应。Replay仅基于保存证据与匹配规则，零外部调用和业务写入；不完整资料明确不可回放，不进入执行队列。人工改判只追加，系统原判不变。

**评测与CLI**：CLI通过`python -m app.plugin.module_verify.cli`与Web共用服务；本地批量评测不转为Web上传。分层与留出集按实体分组隔离，真值有审核状态与证据，合成单列。precision=AUTO正确/有真值AUTO，recall=AUTO正确/有真值且可匹配样本；覆盖率/复核率以全部输入为分母，缺真值/失败/未知费用单列。报告保存双模型、消融、badcase前后及退化。无审核真值不发布真实效果数字。

**Web**：重写现有核验API与VerifyList页，同模块新增首页/详情/评测所需组件；复用Fa表格、弹窗、状态、错误处理及设计令牌，zh/en词条和权限一致。2秒轮询只用于活动页未终态作业；deactivated/unmounted中止，activated恢复，终态停止。不做SSE。

**存储与回滚**：沿用既有verify表，增量加入契约版本、输入/结果证据、幂等、租约及未知用量表示；新增评测/预算/调用账本所需表。旧记录保留，新页面默认只展示新契约。只追加Alembic迁移及核验菜单权限，隔离库验证升降级。并发唯一性以唯一索引实现而非命名唯一约束：SQLite下Alembic batch无法按名移除命名唯一约束，会使降级路径失败；唯一索引在SQLite/MySQL/PostgreSQL语义等价且可按名创建与删除。该迁移仅在隔离库验证升降级；修改已提交迁移文件属L2，需当次确认。代码回滚只恢复本轮diff，真实数据库降级另行确认。

**验证**：每一实现组包含对应测试和文档；严格Schema、RBAC、并发领取/幂等、崩溃、单动作、预算、截断/窗口、主备、Replay零调用/写入及指标分母均需覆盖。旧上传及宽松AUTO测试按新spec替换，保留有效断言。类型、构建、浏览器五态及窄屏、独立审查单独留证；不从离线测试推断真实API或部署通过。

## Risks / Trade-offs

- [旧引用失效] → 删除 `docs/requirements.md` 前先搜索全部引用，按文档职责改为活动变更、capability 或主规格链接。
- [需求迁移遗漏] → 按九个 capability 逐项核对旧需求分组，并用 OpenSpec strict validate 检查结构。
- [编号移除影响历史理解] → 历史归档保留原编号；当前 TRACEABILITY 改为语义定位，并在迁移说明中记录映射原则。
- [文档范围膨胀] → 工程手册只写流程与方法，详细行为统一引用 OpenSpec，不再复制需求正文。
- [外部参考内容泄漏到工程真源] → 外部参考资料集中到 `docs/external/`；只把经本轮批准的可观察行为写入规格，不复制求职表达。
- [项目说明偏离官方] → 只引用当前版本的官方流程和原生产物要求，不新增阶段、任务体系或目录；删除失效流程引用后复查链接。
- [完成状态误读] → 原 20 项只证明文档迁移；当前修订与独立审查单独留证，不以 planning complete 或旧证据宣称业务实现、范围审阅或归档已完成。
- [运行兼容性] → 本轮不改运行中的代码、接口、数据与依赖；业务实施前须单独确认新增契约对实现的影响。
- [迁移降级不可用] → 并发唯一性改用唯一索引实现，避免依赖 SQLite 对命名唯一约束的反射；隔离库必须验证升级、降级与旧数据保留。

## Migration Plan

1. 在活动变更中完成 proposal、九个 delta specs、design 与 tasks。
2. 执行 `openspec validate establish-verify-specifications --strict --no-interactive`。
3. 重构 `openspec/config.yaml` 与工程文档，移除对 `docs/requirements.md` 的依赖。
4. 全仓搜索旧文件名与旧编号，修复当前文档引用；历史归档不改写。
5. 删除 `docs/requirements.md` 与 `docs/SCOPE-BASELINE.md`，建立 `docs/external/` 目录并迁移外部参考。
6. 重新执行 OpenSpec 校验、Markdown 链接检查与 `git diff --check`，记录实际命令和退出码。
7. 如迁移引入不可接受的问题，可通过 Git 恢复本次文档改动；不回滚或删除用户既有工作区变更。
8. 原迁移已完成，本轮保留 Replay 与能力映射修订，加入原生红线并删除附加流程，更新关联工程入口；验证方法见 TESTING §3.1。
9. 本轮不创建变更、不移动规格、不修改元数据、不执行 sync/archive；保留原迁移证据，重新验证修订后的文档，不宣称业务计划已可实施。

## Open Questions

主核验重写方案已由用户明确批准执行。备用模型、费用配置和人工审核真值可后配，不阻塞实现；缺失时相应真实验收必须标未覆盖。部署、文档问答与独立审查未完成前，不将整个变更标完成或归档。
