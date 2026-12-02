# 概要设计说明书（HLD）

> 状态说明：本文件是目标设计（未实现）。当前实现进度以 [PLAN.md](../PLAN.md) 为准。

| 项 | 内容 |
|---|---|
| 文档编号 | AGP-HLD-001 |
| 版本 | v4.5 |
| 状态 | 评审稿 |
| 日期 | 2026-12-02 |
| 上游 | [SRS.md](./SRS.md) |
| 下游 | [LLD.md](./LLD.md)、[TEST.md](./TEST.md)、[PLAN.md](../PLAN.md) |

> v4.5：新增 ADR-25，明确表结构参考 Agno、运行时不依赖 Agno。
> v4.4：补 ADR 元数据规则与行状态机引用。
> v4.3：补行级重试与作业级 retry_of 的架构位置；作业状态机不新增 RETRYING。
> v4.2：补前端架构（§4.4）；模块树收敛到 LLD §1；工程规范与能力归属各留唯一真源。
> v4.1：补 embedding/索引/重排选型、标准可观测与 CI、kernel/adapters 模块与 ADR-24；修正网关路由口径。
> v4.0：按中小公司岗位口径重排重心。主线为可运行闭环、真实评测与效果迭代、生产化成本控制；新增效果迭代子系统（§6.7）、文档 RAG 旁路与 MCP 只读工具服务（§6.8），Agent 工具集扩至 5 个基础工具 + 1 个可选语义工具；治理扩展降为附录 A。本文只描述架构、模块划分、契约与 ADR，不按优先级组织。
> v3.0：按脚手架 `SKILL.md` 与仓库工程规范重构；优先级、阶段与排期见 [PLAN](../PLAN.md)。
> 本文不重复需求细节；需求见 SRS，实现契约见 LLD。

---

## 1. 架构原则与边界

### 1.1 八个“可”

| 原则 | 架构落点 |
|---|---|
| 可运行 | 真实数据可导入、可跑通、可私有化部署；一条命令可启动 |
| 可演示 | 5 分钟自证路径：样例入口、预置三档作业、证据可见、可重跑、失败态可见 |
| 可复现 | trace 唯一真源；replay 零外部调用；数据/索引/评测可按版本重建 |
| 可度量 | 真实 token、成本、P95、轨迹指标；与供应商 usage 对账 |
| 可失败 | 网关超时/重试/熔断；降级码；失败注入可验证 |
| 可迭代 | badcase 归因、改动登记、同集回归、前后对比；迭代报告绑定版本 |
| 可治理 | 核心版本 pin、基础权限、审计追加、回滚；扩展治理见 SRS 附录 A |
| 可合规 | 只用公开数据；最小外发；可解释、可追溯、可删除 |

**工程规范**：本项目不另立质量等级，统一遵循仓库 `SKILL.md` §3 后端、§4 前端、§11 测试与 `CONTRIBUTING.md`。所有已实现功能必须符合；检查清单见 [TEST §3](./TEST.md)；设计预留项不得以半成品出现。

### 1.2 脚手架边界

- 工程约定以仓库根 `SKILL.md` 为准；底座负责：认证、会话、RBAC、菜单、文件、SSE、审计、AI 模型配置；
- 本项目负责：`module_verify` 插件、Agent 运行时、规则内核、RAG 适配、数据真实性/评测、效果迭代闭环、基础改判与审计；
- 禁止修改底座核心路由、认证、菜单、调度与 `modules/ai` 共享代码；
- 需要底座能力时，通过既有接口或只读适配器调用，不反向依赖；
- 插件由 `app/core/discover.py` 自动发现并挂载到 `/verify`；不修改 `app/api/v1/routers.py`，这与仓库当前插件机制一致；
- Docker/Compose、镜像、Nginx、`deploy.sh` 在功能开发完成后统一落地（见根目录 `AGENTS.md`），开发期不修改部署配置；
- 不做客户现场/驻场/POC/交付 SOP；只保证系统可运行、可复现、数据真实。

### 1.3 单 Agent 边界

- 一行一次图执行，不做 Agent 间协作与角色编排；
- 工具集固定为 5 个只读基础工具（`search_entity / lookup_lei / verify_registration / lookup_alias / lookup_jurisdiction`）+ 1 个可选语义工具（`semantic_search_entity`，默认关闭）；
- 规划是“受控计划产物”，不是自由 Planner；
- 模型只做 Act（选工具）与 Observe（读结构化结果），判定由规则内核负责；
- 记忆与 RAG 只产候选，最高进 `MULTI`；
- 与底座 AI 子系统边界：`modules/ai` 的 agno 会话能力保持不变，LangGraph 作为独立编排依赖与 agno 共存，不替换也不改写既有会话/知识库代码；
- 表结构设计可参考 Agno 的 `traces/spans/evals/knowledge` 拆分，但 verify 不使用 `agno_*` 表、不依赖 Agno 的 session/workflow 抽象（ADR-25）；
- 本项目是批量受控 Agent，不做会话多轮；问一问为单次只读，不保存跨轮上下文；
- 不使用底座工作流编排引擎承载 Agent 环（该引擎为无环 DAG），Agent 环由 LangGraph 实现；
- Multi-Agent、开放式 ReAct 不做；MCP 只做只读工具出口，不承载 Agent 环、不做写入、不参与判定。

### 1.4 数据边界

- 能力定位是“权威主数据对齐”，名单核验是首个落地场景；内核、评测与迭代闭环与场景解耦；
- 首期数据源：GLEIF 公开数据 + 人工确认别名；
- 参考数据访问抽象为 `ReferenceDataAdapter`，主链路不依赖具体来源；首期不接第二实时数据源，但换源不改判定逻辑；
- 数据必须带来源、版本、快照、校验和、记录数、负责人、许可与真值来源；
- 主链路与评测使用真实模型/嵌入；mock 仅限单测；
- 文档 RAG 使用真实文档集，独立开关、默认关闭；只用于只读问答，不参与判定；
- 数据/索引/评测必须可按版本复跑。

---

## 2. 系统上下文

```text
浏览器（作业列表 / 详情 / trace / 改判 / 导出 / 问答 / 评测报告 / 迭代工作台）
        │ HTTPS + SSE
Nginx（TLS、静态资源、反向代理）
        │
FastAPI 底座（认证 / RBAC / 菜单 / 文件 / SSE / 审计）
        │
module_verify 插件（作业、Agent 运行时、规则内核、RAG、数据真实性、评测、效果迭代）
        │
PostgreSQL 16 + pgvector（业务表 / trace / 别名 / 向量索引 / 数据清单 / 评测报告）
        │
外部：OpenAI 兼容模型服务、GLEIF 参考数据快照、真实文档集、MCP 客户端
```

**边界说明**：

- 不接第二实时数据源；GLEIF 与人工别名是首期唯一来源，但通过适配器接入；
- 不自建 BPM；外部审批只做适配器设计预留；
- 不做容灾与多活；单机/单集群可回滚是本期目标；
- 不做 Multi-Agent、开放式 ReAct、客户现场交付。

---

## 3. 技术选型

| 领域 | 选型 | 理由 |
|---|---|---|
| Web 框架 | FastAPI 0.138 | 异步、OpenAPI、依赖注入 |
| ORM/迁移 | SQLAlchemy 2.0 async + Alembic | 事务与迁移可追溯 |
| 数据库 | PostgreSQL 16 | 业务库已定位 PG，便于 pgvector |
| 向量 | pgvector（默认 HNSW，可配 IVFFlat） | 不引入第二套数据库；事务内可治理 |
| 嵌入 | `text-embedding-3-small`（1536 维，默认）；私有化可换 `bge-m3`（1024 维） | 多语言、成本可控；模型与维度随索引版本固定 |
| 重排 | 首期 RRF 融合 + 规则重排；独立 rerank 模型为可选增强 | 少一个外部服务；rerank 需单独评测 |
| 缓存/会话 | Redis 7 | 会话、锁、SSE 辅助 |
| Agent 编排 | LangGraph | 单 Agent 状态机、可审计节点；相比 Dify/扣子更适合自建受控环与 trace/replay |
| 模型协议 | 原生 Function Calling 优先，JSON Schema 兜底 | 兼容 OpenAI 兼容端点 |
| 前端 | Vue3 + TS + Vite + Element Plus + Pinia | 与脚手架一致 |
| 部署 | Docker Compose + Nginx | 私有化、可回滚；开发期冻结 |
| 评测 | 离线评测 + 轨迹/消融/失败注入 | 数据真实可用、可复现 |

**依赖与方言约束**：

- 新增依赖按仓库规范登记：通用依赖写 `backend/requirements/base.txt`，数据库驱动写 `backend/requirements/db/*.txt`，并同步 `backend/pyproject.toml` 与 `uv.lock`；LangGraph、pgvector 属于本期新增依赖。
- PostgreSQL 16 + pgvector 是本期验收库；SQLite/MySQL 仅保留脚手架兼容与单元测试用途，向量列在非 PostgreSQL 方言下不可用，相关用例需跳过或使用替身。

---

## 4. 逻辑架构

```text
┌──────────────────────────── 控制面 ────────────────────────────┐
│ 治理与版本：核心版本 pin / 回滚 / 审计追加 / 配置               │
│ Agent 资产：轻量 Agent Spec / Prompt 版本 / Tool 版本           │
│ 网关：Model Gateway（路由/超时/熔断/配额/成本）                  │
│       Tool Gateway（白名单/schema/超时/幂等/裁剪）               │
│ 数据真实性：数据清单 / 快照 / 校验和 / 真值 / 标注               │
│ 评测：离线评测 / 轨迹 / 消融 / 失败注入 / 红队                   │
│ 效果迭代：badcase / 归因 / 改动登记 / 回归 / 前后对比           │
│ MCP：只读工具服务端（tools/list、tools/call）/ 鉴权 / 限流       │
└─────────────────────────────────────────────────────────────────┘
┌──────────────────────────── 数据面 ────────────────────────────┐
│ 作业执行器：行队列 / 并发 / 幂等 / 取消 / 续跑                   │
│ Agent 运行时：BLOCK → DECIDE → (PLAN) → EXPAND → DECIDE → EMIT  │
│ 规则内核：三档判定 / 候选来源分级 / 阈值                        │
│ RAG：实体入库 / 索引 / 混合检索 / 引用                          │
│ 文档 RAG 旁路：解析 / 切块 / 索引 / 只读问答（默认关）           │
│ 记忆：工作 / 情节（alias）/ 语义（embedding）                    │
│ 存储：PostgreSQL + pgvector / Redis / SSE                        │
└─────────────────────────────────────────────────────────────────┘
┌──────────────────────────── 人机面 ────────────────────────────┐
│ 基础改判/回滚 / 审计；复核队列/双控/外部审批为设计预留             │
└─────────────────────────────────────────────────────────────────┘
```

### 4.1 模块划分（对齐 SKILL.md §3）

> 文件级模块树与工程约定以 [LLD §1](./LLD.md) 为唯一真源，本文不重复维护，避免双份漂移。

- 自研落点：`backend/app/plugin/module_verify/**`、`frontend/web/src/{api,views}/module_verify/**`、`alembic/` 中的 `verify_*` 迁移；
- 顶层模块：`controller/service/crud/model/schema`（标准五件套）、`executor/stream/config/dataset/iteration/qa/review/shadow/mcp_server/demo`（能力模块）、`kernel/`（判定内核）、`adapters/`（参考数据）、`eval/`（评测）、`agent/`（运行时）；
- 路由由 `app/core/discover.py` 自动挂载到 `/verify`；响应/异常/权限/前端复用约定见 LLD §1 与 `SKILL.md`。

### 4.2 分层职责

| 层 | 职责 | 不允许 |
|---|---|---|
| 接入层 | 鉴权、限流、参数校验、统一响应 | 写业务逻辑 |
| 作业层 | 状态机、队列、事务、幂等、取消、重试/退避 | 直接调模型 SDK |
| Agent 层 | 计划、工具选择、观察、终止 | 产出 verdict |
| 规则层 | 三档判定、候选来源分级 | 调外部服务 |
| 检索层 | 入库、索引、检索、引用 | 修改判定 |
| 数据层 | 数据清单、快照、真值、质量 | 无来源数据进主链路 |
| 迭代层 | badcase 采集、归因、改动登记、回归触发、对比报告 | 直接改判定规则或写死评测样本 |
| 旁路层 | 文档 RAG 只读问答、MCP 只读工具出口 | 参与判定、写入业务数据、成为主链路依赖 |
| 网关层 | 模型/工具统一入口、预算、熔断 | 绕过审计 |
| 人机层 | 改判、回滚、审计 | 自建 BPM |

### 4.3 能力归属矩阵（自研 / 底座）

> 底座负责认证、RBAC、菜单、文件、SSE、审计与模型配置；本项目只新增 `module_verify` 插件与对应前端。底座能力是集成面，不作为自研能力证明。
>
> 能力归属以本表为唯一矩阵；本期范围清单见 [SRS §8.1](./SRS.md)，本节不重复。

| 能力 | 归属 | 本项目自研 | 脚手架提供 | 证据 |
|---|---|---|---|---|
| 认证 / 会话 / RBAC / 菜单 | 底座 + 自研 | 权限点、角色绑定、菜单幂等迁移 | 登录、会话、RBAC 内核、菜单渲染 | SRS §3；Alembic 迁移 |
| 数据库 / 迁移 / CRUD | 底座框架 + 自研 | `verify_*` 表、迁移、业务 CRUD | 连接池、会话、`ModelMixin`、迁移框架 | LLD §4；`alembic/` |
| 文件上传 / 导出 | 组合 | 解析容错、行级错误、CSV BOM、导出字段 | 上传组件、文件存储 | FR-BIZ-01/06 |
| SSE | 组合 | 事件契约、顺序、断流恢复 | SSE 传输与连接管理 | LLD §15 |
| AI 模型配置 | 底座 + 自研 | Model Gateway、预算、熔断、成本归因 | 模型配置、密钥管理 | LLD §10 |
| 规则内核 | **自研** | 归一化、匹配、三档判定、阈值、原因码 | 无 | `kernel/` |
| 参考数据适配 | **自研** | GLEIF/CSV/别名统一接口、换源不改主链路 | 无 | `adapters/` |
| Agent 运行时 | **自研** | 状态机、工具选择、终止矩阵、上下文裁剪、trace/replay | 无 | `agent/`；LLD §7 |
| 工具网关 / 工具集 | **自研** | 5+1 工具、schema、幂等、审计 | 无 | LLD §11 |
| 评测 / 迭代闭环 | **自研** | 数据集、消融、失败注入、badcase、归因、回归、对比 | 无 | `eval/`、`iteration.py` |
| 文档 RAG 旁路 | **自研** | 解析、切块、索引、引用、默认关闭 | pgvector 存储 | LLD §9.5 |
| MCP | **自研适配** | 只读 server、鉴权、限流、审计 | 无 | `mcp_server.py` |
| 前端页面 | 组合 | 页面、交互、SSE 生命周期、演示入口 | `FaTable`/`useTable`/`useCrudDialog` | LLD §16 |
| 部署 | 底座 + 自研 | 迁移脚本、演示种子与入口 | Docker/Nginx/Compose、健康检查（开发期冻结） | HLD §5；PLAN M9 |

**自研文件清单**：

```text
backend/app/plugin/module_verify/**
frontend/web/src/views/module_verify/**
frontend/web/src/api/module_verify/**
Alembic migrations（verify_* 表 / 菜单 / 权限）
```

边界约束：不修改 `app/core`、`app/api/v1/routers.py`、`modules/ai`；底座能力只作为集成面。

### 4.4 前端架构（管理端）

| 层 | 落点 | 职责 |
|---|---|---|
| 页面 | `views/module_verify/**` | 作业、详情、Trace、问答、评测、迭代、文档、演示入口 |
| 组合式 | `useTable / useCrudDialog / useImportExport` | 列表分页、弹窗表单、导入导出；不复制页面逻辑 |
| 状态 | Pinia 按域拆分（用户/权限/字典/主题） | 只放跨页共享状态；页面态与 SSE 连接留在页面组件 |
| 路由 | 底座菜单下发 + `route_name` | 守卫校验 token 与权限点；`v-hasPerm` 只控显隐，不替代后端鉴权 |
| 接口 | `api/module_verify/**` | 统一信封、错误码、SSE 地址；不直连模型或数据库 |
| 构建 | Vite + TS + Element Plus | `pnpm ts:check/lint/test/build`；i18n 中英双份；token 单一来源 |

约束：

- 不修改底座布局、路由注册与权限内核；新增页面只进 `views/module_verify`；
- SSE 页面实现 `onActivated/onDeactivated`，切页断开、回来按需恢复；
- 表格/表单/弹窗优先复用底座组件，不另起一套交互；
- 演示入口与 P2 预留页由开关控制，关闭时不渲染。

---

## 5. 部署拓扑

```text
Host
├── nginx
│   ├── /            → 前端 dist
│   └── /api/v1      → backend
├── backend          → PostgreSQL / Redis / 模型服务
├── pgvector/pgvector:pg16 或已装 vector 扩展的 PG 16
└── redis:7
```

要求：

- 业务库统一 PostgreSQL 16，安装 `CREATE EXTENSION vector`；
- 不再维护 MySQL 部署口径；脚手架模板中的 MySQL 配置仅作历史兼容，不作为本期验收；
- 迁移走 Alembic，必须提供 downgrade；
- 镜像按 tag 回滚；配置走环境变量/密钥管理；
- 健康检查：容器级 + `/api/v1/monitor/health/check`；
- CI 流水线：ruff/pytest → 前端 `ts:check/lint/build` → PostgreSQL 16 + pgvector 集成测试 → 镜像扫描/SBOM；流水线配置随部署产物在功能开发完成后落地；
- 支持一条命令本地/私有化启动；不要求客户现场部署；
- 不做多活/容灾；备份恢复作为运维基础能力；
- Docker/Compose 配置在功能开发完成后统一落地，开发期不修改。

---

## 6. 关键流程

### 6.1 作业生命周期

```text
上传 → 建 Job → PENDING → RUNNING
  → 行队列（并发可配）
  → 每行：BLOCK → DECIDE →（候选不足）PLAN? → EXPAND → DECIDE → EMIT
  → DONE / FAILED / CANCELLED
```

- `run` 立即返回 202，后台执行；
- 每行独立事务；单行失败不连累批次；
- 取消为协作式：取行、BLOCK、工具调用、嵌入/记忆检索前检查；
- 重跑默认 `replay`；版本变化必须 `fresh`；
- 作业启动时校验数据版本/数据集版本；缺失或过期按 `DATA_VERSION_MISSING`/`DATA_SOURCE_UNAVAILABLE` 降级并留痕；
- 行级重试只对可重试原因码，在单行 20s/4000 token 总预算内执行，不重置预算；行状态机见 SRS §4.0.3；
- 作业级基础设施失败且无已完成行时，创建 `retry_of` 新 job（最多 2 次）；有已完成行走人工重跑/续跑。

### 6.2 Agent 运行时

```text
BLOCK：归一化 + 词法召回 + 记忆/RAG 候选合并
DECIDE：规则判定；候选来源非 lexical 时最高 MULTI
PLAN：模型输出 ≤3 步计划，只描述策略，不含判定
EXPAND：逐步执行工具；每步校验白名单/预算/重复调用
DECIDE：重算
EMIT：写行结果 + trace + SSE
```

终止：final、步数、超时、token、重复调用、非法输出、工具错误、模型不可用、作业超时。

### 6.3 数据与评测流程

```text
离线：GLEIF 快照 → 数据清单（来源/版本/校验和/记录数/负责人）
      → 归一化 → 词法索引 →（可选）embedding 索引
      → 真值/标注/复核 → 固定评测集（L1/L2/L3/注入/对抗）
在线：作业引用数据清单与索引版本 → 逐行判定 → trace
评测：同数据同版本 → baseline / +model / +semantic / +memory
      → 端到端指标 + 轨迹指标 + 消融 + 失败注入
      → 版本化评测报告
```

- 主集真实数据；合成数据单独标记；
- 评测报告绑定数据版本、索引版本、规则/模型/prompt/tool 版本；
- 同版本必须可复跑；
- 迭代：badcase → 归因 → 改动 → 回归 → 对比，见 §6.7。

### 6.4 RAG 召回与问答

```text
离线：GLEIF/别名 → 实体级记录 → embedding → pgvector 索引（带版本）
在线：semantic_search_entity（默认关）→ 过滤/rerank/去重 → 候选（source=semantic）
问答：规则条款 + 当前作业 trace 摘要 → 检索 → 回答 + 结构化引用
```

- 语义召回只产候选，最高 MULTI；
- 关闭时零嵌入/零查询；
- 索引不可用回退词法；
- 问答只读，不写 trace、不改判定；
- 文档 RAG 为独立旁路：真实文档集 → 解析/切块/去重 → 独立索引版本 → 只读问答与引用；
- 文档 RAG 默认关闭，关闭时零嵌入/零查询；不得参与 `BLOCK/DECIDE`，不得导致任何 AUTO；
- 文档索引重建期间旧索引可查，切换原子；失败回退为“未命中”。

### 6.5 记忆

```text
工作记忆：单行步骤摘要/预算（内存）
情节记忆：verify_alias（人工确认，带来源/TTL/撤销）
语义记忆：verify_embedding（别名/实体向量）
```

- 记忆只产候选（`source=memory`），最高 MULTI；
- 禁止模型自动写；错误记忆可撤销；
- 作业记录记忆版本；replay 用 trace 快照，不重新检索。

### 6.6 人机协同

```text
本期：MULTI/UNABLE → 人工改判/回滚 → 审计
设计预留：复核队列 → 领取 → 判定 → 双控/外部审批
```

- 本期只实现基础改判/回滚；
- 复核队列、SLA、双控、外部审批为设计预留，不暴露菜单/接口。

### 6.7 效果迭代闭环

```text
采集：评测失败 / 人工改判 / UNABLE 抽样 / 低分候选
  → badcase（来源、row/trace、期望/实际、状态）
归因：data / recall / tool / prompt / rule / threshold / model
  → 归因结果 + 人工复核
改动：prompt / 工具 / 规则 / 阈值 / 模型
  → 改动登记（关联 badcase、预期影响、责任人）
回归：同集 + 固定种子 + 留出集
  → 门禁（错配 0、召回降 ≤2pp、成本/P95 升 ≤10%）
对比：改动前后质量 / P95 / token/行 / 成本/行
  → 迭代报告（版本化，可一键复跑）
```

约束：

- 迭代只改候选质量与策略，不改判定权；判定仍由规则内核产出；
- 回归必须使用未参与调参的留出集，防止过拟合；
- 未通过门禁的改动不得标记生效，不进入正式作业快照；
- 迭代报告是发布前置证据，与评测报告同属可复现产物；
- 迭代闭环复用 trace 与评测数据，不引入新框架、不新增外部依赖。

### 6.8 MCP 只读工具服务

```text
外部 MCP 客户端 → 鉴权（服务账号 token）→ 限流
  → tools/list：返回 3 个只读工具 schema
  → tools/call：search_entity / lookup_lei / lookup_jurisdiction
  → Tool Gateway（白名单/schema/超时/幂等/审计）
  → 结果裁剪 → 返回；写 MCP 调用记录
```

约束：

- 只暴露只读工具，不暴露写入、判定、记忆写入；
- 不承载 Agent 环，不替代内部 `agent/tools.py`；
- MCP 不可用不影响主链路；调用结果只作候选或只读信息；
- 协议版本与工具 schema 版本化；不兼容请求返回明确错误；
- 每次调用记录调用方、参数摘要、结果状态、耗时。

---

### 6.9 Shadow（设计预留）

- 候选版本在后台跑同一批数据；
- 结果写 `verify_shadow_run`，不写正式 `verify_row/verify_trace`；
- 输出差异报告：结论差异、召回、时延、成本；
- 不影响线上结论；本期不实现。

## 7. 数据架构

| 表 | 关键内容 | 状态 |
|---|---|---|
| `verify_job` | 状态、总数、版本快照（含 data_version/dataset_version/prompt_version）、成本汇总、run_mode、replay_of/retry_of | 本期使用 |
| `verify_row` | 原始字段、三档结论、依据字段（含 data_source/data_version）、status、attempt_no、复核状态 | 本期使用 |
| `verify_trace` | attempt_no、步骤、工具、工具版本、观察摘要、决策、token、终止原因、耗时 | 本期使用 |
| `verify_decision` | 改判/回滚，只追加 | 本期使用 |
| `verify_alias` | 情节记忆：别名、来源、置信度、TTL、状态 | 本期使用 |
| `verify_embedding` | 语义记忆/RAG：实体、向量、模型版本、索引版本 | 本期使用 |
| `verify_document` | 文档 RAG：来源、版本、解析状态、校验和、索引版本 | 本期使用（默认关闭，demo 实例可开） |
| `verify_doc_chunk` | 文档切块：内容、页码/偏移、向量、索引版本 | 本期使用（默认关闭，demo 实例可开） |
| `verify_mcp_call` | MCP 调用：调用方、工具、参数摘要、状态、耗时 | 本期使用 |
| `verify_demo_seed` | 演示种子：版本、数据集、样例作业、评测/迭代报告引用 | 本期使用（默认关闭，demo 实例可开） |
| `verify_dataset` | 数据清单：来源、版本、快照、校验和、记录数、真值来源、标注人、许可 | 本期使用 |
| `verify_eval_report` | 评测报告：数据集版本、指标、消融、失败注入、结论 | 本期使用 |
| `verify_badcase` | badcase：来源、row/trace 引用、期望/实际、归因、状态 | 本期使用 |
| `verify_iteration` | 改动登记：范围、关联 badcase、预期影响、责任人、生效版本 | 本期使用 |
| `verify_iteration_report` | 迭代报告：归因分布、改动清单、回归结果、前后对比、结论 | 本期使用 |
| `verify_review` | 复核队列：状态、领取人、SLA、判定 | 设计预留 |
| `verify_shadow_run` | Shadow 运行与差异指标 | 设计预留 |

数据规则：

- 所有业务表继承底座 `ModelMixin`；
- JSON 列统一 `JSONType`；pgvector 列单独适配；
- 软删除 `is_deleted`；审计只追加；
- 数据分级：公开/商业敏感/PII；外发只发必要字段与公开 LEI；
- 数据保留/删除策略可配；
- 数据清单、评测报告与迭代报告是“数据真实可用”的审计证据，不可无版本覆盖。

---

## 8. 安全架构

| 威胁 | 架构对策 |
|---|---|
| 提示注入 | 工具/文档内容视为数据；裁剪；system prompt 明确忽略指令 |
| 越权判定 | 候选来源分级；verdict 字段丢弃；判定只由规则 |
| 工具滥用 | Tool Gateway 白名单、schema、超时、幂等、审计 |
| 数据外泄 | 字段级最小外发；数据域过滤为设计预留 |
| 数据造假 | 数据清单、真值来源、标注人、版本快照；真实调用与用量对账 |
| 密钥泄露 | 环境变量/密钥管理；日志脱敏 |
| 供应链 | 依赖锁定、镜像扫描、SBOM |
| 审计缺失 | 全链路 trace + 审计只追加 + 版本快照 |
| MCP 越权/滥用 | 服务账号 token、只读白名单、按调用方限流、调用审计；不暴露写入/判定工具 |

---

## 9. 可观测与评测

| 能力 | 内容 |
|---|---|
| Trace | agent/model/tool/retrieval/decision/human 全链路 |
| Metrics | 成功率、P50/P95、token/行、成本、工具错误率、降级率、记忆/RAG 命中率、计划步数 |
| 轨迹指标 | 工具选择准确率、参数准确率、步数效率、无效调用率、循环率、终止原因分布 |
| 离线评测 | 真实分层集 + 注入集 + 对抗集 + RAG/记忆评测；固定版本与种子 |
| 消融 | lexical-only / +model / +semantic / +memory 同集对比 |
| 失败注入 | 模型 429/超时、工具错误、索引不可用、trace 写失败 |
| 回归门禁 | 错配 0；召回降 ≤2pp；成本/P95 升 ≤10%；不达标阻断发布 |
| 效果迭代 | badcase 归因分布、改动清单、回归结果、前后对比；留出集防过拟合 |
| 文档 RAG | recall@k、citation_hit_rate、no_citation_rate；关闭时零调用 |
| MCP | 调用成功率、拒绝率、限流触发、平均耗时 |
| 红队 | 注入、越权、数据外泄、工具滥用 |
| 告警/SLO | 设计预留，本期不实现 |
| Shadow | 设计预留，本期不实现 |

**标准栈映射**：指标经 OpenTelemetry SDK 导出到 Prometheus，trace 经 OTLP 导出到 Tempo/Jaeger，日志结构化进 Loki，Grafana 统一看板；告警/SLO 仍为设计预留，但指标导出协议首期落地。

---

## 10. 架构决策记录（ADR）

> ADR 元数据：`id / status(proposed|accepted|superseded) / date / supersedes`。本表为摘要；新增 ADR 必须补齐元数据，被替代时必须写 `supersedes`。

| ADR | 决策 | 取舍 |
|---|---|---|
| ADR-01 | 单 Agent，不做 Multi-Agent | 可复现、可预算、可审计；放弃角色分工的潜在收益 |
| ADR-02 | 模型只产候选，规则负责判定 | 保住错配红线；模型能力受限 |
| ADR-03 | 候选来源分级，非 lexical 最高 MULTI | 防止语义/记忆/模型误放行；增加人工量 |
| ADR-04 | RAG 只参与召回与只读解释 | 保住 replay 与合规；RAG 不做判定 |
| ADR-05 | PostgreSQL + pgvector | 少一套数据库、事务内治理；依赖 PG 与扩展 |
| ADR-06 | 语义召回默认关闭 | 默认零向量调用、可控成本；开启需评测 |
| ADR-07 | 规划只做计划产物 | 增加规划能力但不破坏 replay；自主性有限 |
| ADR-08 | 记忆只产候选，禁止模型自动写 | 防污染、可撤销；人工成本增加 |
| ADR-09 | HITL 只保留改判/回滚 | 复核队列/双控为设计预留；减少本期范围 |
| ADR-10 | 不做 Shadow 本期实现 | 保留设计预留；避免无灰度需求下的额外存储 |
| ADR-11 | 不做实时多数据源、容灾 | 首期只接 GLEIF，但数据访问走适配器，换源不改主链路 |
| ADR-12 | 插件/适配器接入，不改脚手架 | 升级安全；受底座能力边界约束 |
| ADR-13 | PostgreSQL + pgvector，放弃脚手架多数据库兼容 | 向量检索与事务统一；MySQL/SQLite 不作为本期验收 |
| ADR-14 | 全局配置走 `setting.py` + env，verify 业务阈值走插件配置 | 避免双配置中心；插件配置需支持快照与回滚 |
| ADR-15 | Agent 编排选 LangGraph，不选 Dify/扣子 | LangGraph 更适合自建受控环、trace/replay 与预算控制；Dify/扣子适合低代码快速搭建，但难以满足可复算与细粒度权限 |
| ADR-16 | 数据真实性与可复现作为一等架构约束 | 数据清单/快照/真值/版本/复跑进入主链路；增加数据准备成本，换取可验证结论 |
| ADR-17 | 设计文档不按优先级组织 | 优先级只属于 PLAN；SRS/HLD/LLD/TEST 按能力、模块、契约、测试规范组织 |
| ADR-18 | 不做客户现场/驻场交付 | 只保证系统可运行、可复现、数据真实；交付能力不在范围内 |
| ADR-19 | 效果迭代闭环作为主线，而非评测附属 | 增加 badcase/改动/回归三张表与回归成本；换取“效果为何变好”可解释、可复跑 |
| ADR-20 | 场景与内核解耦，定位为权威主数据对齐 | 名单核验作为首个实例；增加适配器抽象成本，换可迁移性 |
| ADR-21 | 工具集 5 基础 + 1 可选语义 | 新增辖区校验与别名查询，提升补全能力；白名单、预算与 trace 约束更严 |
| ADR-22 | 文档 RAG 只做只读问答旁路 | 满足私域知识问答场景；不参与判定，避免索引漂移破坏可复算 |
| ADR-23 | MCP 只做只读工具出口，不做主链路依赖 | 提升集成叙事与外部复用；不承载 Agent 环，避免协议故障影响作业 |
| ADR-24 | A/B 采用离线同集 + 作业级稳定分流 | 不引入实时流量网关；同一作业不混版本，结果可复算 |
| ADR-25 | 表结构参考 Agno，运行时不依赖 Agno | 借鉴 `traces/spans/evals/knowledge` 的表拆分与字段命名；verify 的状态、判定、RAG、评测、编排仍由自研模块与 LangGraph 承载；只借鉴概念，不拷贝代码 |

---

## 11. 风险与演进

| 风险 | 影响 | 对策 |
|---|---|---|
| GLEIF 数据过期/漂移 | 结论失真 | 数据清单、日期/版本、新鲜度检查；过期降级 |
| 评测集过拟合 | 指标虚高 | 固定种子、分层集、留出集；消融与失败注入 |
| 指标造假/估算冒充 | 验收失真 | 真实 usage 对账；保留原始记录；工程规范禁止伪造 |
| 语义召回误召回 | 错误候选进人工队列 | 默认关闭；阈值/rerank/去重；只进 MULTI |
| 记忆污染 | 错别名扩散 | 人工确认写入；TTL/撤销；只进 MULTI |
| 规划绕圈 | 预算/延迟失控 | 计划 ≤3 步；逐步校验；重复检测；硬预算 |
| 网关不可用 | 批次停滞 | 超时/熔断/降级；`MODEL_UNAVAILABLE` |
| pgvector 扩展缺失 | 语义能力不可用 | 启动检查；回退词法；告警 |
| 设计预留项半成品上线 | 质量与验收失真 | 设计预留即移出范围、隐藏入口、标注未实现；工程规范门禁 |
| 脚手架升级破坏插件 | 业务中断 | 插件边界；契约测试；版本锁定 |
| 文档与实现漂移 | 验收失真 | 统一编号与术语；变更同步；文档门禁 |

**演进**：后续可做复核队列、数据域、双控、变更审批、SLO、Shadow、外部审批、SSO、多租户、Multi-Agent；MCP 与文档 RAG 已进入本期旁路范围。治理扩展统一见 SRS 附录 A。不引入客户现场交付、容灾。
