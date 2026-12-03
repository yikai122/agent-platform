# 00 架构与工程约定

> 来源：HLD §1-§5（§4.2 / §4.4 另见 02 / 07）、§8、§11；LLD §1、§19、§20-§21。
> 上位：[architecture.md](../architecture.md)｜相关：[design/README.md](./README.md)、[decisions/README.md](../decisions/README.md)｜索引：[README.md](./README.md)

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
| 可治理 | 核心版本 pin、基础权限、审计追加、回滚；扩展治理见 requirements 附录 A |
| 可合规 | 只用公开数据；最小外发；可解释、可追溯、可删除 |

**工程规范**：本项目不另立质量等级，统一遵循仓库 `SKILL.md` §3 后端、§4 前端、§11 测试与 `CONTRIBUTING.md`。所有已实现功能必须符合；检查清单见 [TESTING §3](../engineering/TESTING.md)；设计预留项不得以半成品出现。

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

> 文件级模块树与工程约定见本文 §7（原 LLD §1），不重复维护，避免双份漂移。

- 自研落点：`backend/app/plugin/module_verify/**`、`frontend/web/src/{api,views}/module_verify/**`、`alembic/` 中的 `verify_*` 迁移；
- 顶层模块：`controller/service/crud/model/schema`（标准五件套）、`executor/stream/config/dataset/iteration/qa/review/shadow/mcp_server/demo`（能力模块）、`kernel/`（判定内核）、`adapters/`（参考数据）、`eval/`（评测）、`agent/`（运行时）；
- 路由由 `app/core/discover.py` 自动挂载到 `/verify`；响应/异常/权限/前端复用约定见本文 §7 与 `SKILL.md`。

---

### 4.2 能力归属矩阵（自研 / 底座）

> 底座负责认证、RBAC、菜单、文件、SSE、审计与模型配置；本项目只新增 `module_verify` 插件与对应前端。底座能力是集成面，不作为自研能力证明。
>
> 能力归属以本表为唯一矩阵；本期范围清单见 [requirements §8.1](../requirements.md)，本节不重复。

| 能力 | 归属 | 本项目自研 | 脚手架提供 | 证据 |
|---|---|---|---|---|
| 认证 / 会话 / RBAC / 菜单 | 底座 + 自研 | 权限点、角色绑定、菜单幂等迁移 | 登录、会话、RBAC 内核、菜单渲染 | requirements §3；Alembic 迁移 |
| 数据库 / 迁移 / CRUD | 底座框架 + 自研 | `verify_*` 表、迁移、业务 CRUD | 连接池、会话、`ModelMixin`、迁移框架 | 01-domain-model；`alembic/` |
| 文件上传 / 导出 | 组合 | 解析容错、行级错误、CSV BOM、导出字段 | 上传组件、文件存储 | FR-BIZ-01/06 |
| SSE | 组合 | 事件契约、顺序、断流恢复 | SSE 传输与连接管理 | 02-job-lifecycle |
| AI 模型配置 | 底座 + 自研 | Model Gateway、预算、熔断、成本归因 | 模型配置、密钥管理 | 03-agent-runtime |
| 规则内核 | **自研** | 归一化、匹配、三档判定、阈值、原因码 | 无 | `kernel/` |
| 参考数据适配 | **自研** | GLEIF/CSV/别名统一接口、换源不改主链路 | 无 | `adapters/` |
| Agent 运行时 | **自研** | 状态机、工具选择、终止矩阵、上下文裁剪、trace/replay | 无 | `agent/`；03-agent-runtime |
| 工具网关 / 工具集 | **自研** | 5+1 工具、schema、幂等、审计 | 无 | 03-agent-runtime |
| 评测 / 迭代闭环 | **自研** | 数据集、消融、失败注入、badcase、归因、回归、对比 | 无 | `eval/`、`iteration.py` |
| 文档 RAG 旁路 | **自研** | 解析、切块、索引、引用、默认关闭 | pgvector 存储 | 04-rag-memory |
| MCP | **自研适配** | 只读 server、鉴权、限流、审计 | 无 | `mcp_server.py` |
| 前端页面 | 组合 | 页面、交互、SSE 生命周期、演示入口 | `FaTable`/`useTable`/`useCrudDialog` | 07-frontend |
| 部署 | 底座 + 自研 | 迁移脚本、演示种子与入口 | Docker/Nginx/Compose、健康检查（开发期冻结） | 00-architecture；PLAN M7 |

**自研文件清单**：

```text
backend/app/plugin/module_verify/**
frontend/web/src/views/module_verify/**
frontend/web/src/api/module_verify/**
Alembic migrations（verify_* 表 / 菜单 / 权限）
```

边界约束：不修改 `app/core`、`app/api/v1/routers.py`、`modules/ai`；底座能力只作为集成面。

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
- CI 流水线：ruff/pytest → 前端 `type-check/test/build:prod` → PostgreSQL 16 + pgvector 集成测试 → 镜像扫描/SBOM；流水线配置随部署产物在功能开发完成后落地；
- 支持一条命令本地/私有化启动；不要求客户现场部署；
- 不做多活/容灾；备份恢复作为运维基础能力；
- Docker/Compose 配置在功能开发完成后统一落地，开发期不修改。

---

---

## 6. 风险与演进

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

**演进**：后续可做复核队列、数据域、双控、变更审批、SLO、Shadow、外部审批、SSO、多租户、Multi-Agent；MCP 与文档 RAG 已进入本期旁路范围。治理扩展统一见 requirements 附录 A。不引入客户现场交付、容灾。

---

## 7. 模块结构与工程约定（对齐 SKILL.md §3）

> 本节只列自研模块；底座能力（认证、RBAC、菜单、SSE 传输、文件、模型配置）的归属与证据见本文 §4.2（原 HLD §4.3），不在此重复。

```text
backend/app/plugin/module_verify/
├── __init__.py
├── plugin.toml          # name/title/version/description
├── controller.py        # /verify 路由；OperationLogRoute
├── schema.py            # Pydantic 请求/响应
├── model.py             # verify_* ORM
├── crud.py              # 数据访问；CRUDBase
├── service.py           # 作业/行/导出/改判
├── executor.py          # 行队列、并发、幂等、取消、续跑
├── stream.py            # SSE 发布
├── config.py            # 配置读取与快照
├── dataset.py           # 数据清单/快照/真值/版本
├── iteration.py         # badcase/归因/改动登记/回归/对比
├── qa.py                # 只读知识问答适配器
├── review.py            # 基础改判；复核队列设计预留
├── shadow.py            # Shadow 设计预留
├── mcp_server.py        # MCP 只读工具服务端
├── demo.py              # 演示种子/只读账号/重跑限制
├── kernel/
│   ├── normalize.py     # 名称归一化
│   ├── match.py         # 词法匹配与打分
│   ├── decide.py        # 三档判定与阈值
│   └── reasons.py       # 原因码闭集
├── adapters/
│   └── reference_data.py # GLEIF/CSV/别名适配器
├── eval/
│   ├── run_eval.py
│   ├── build_dataset.py
│   ├── trajectory.py
│   ├── ablation.py
│   ├── failure_injection.py
│   ├── iteration_report.py
│   ├── rag_eval.py
│   └── report.py
└── agent/
    ├── graph.py         # LangGraph 状态机
    ├── nodes.py         # BLOCK/DECIDE/PLAN/EXPAND/EMIT
    ├── planner.py       # 受控计划
    ├── tools.py         # 工具契约
    ├── memory.py        # 工作/情节/语义记忆
    ├── rag.py           # 实体入库/检索/引用
    ├── doc_rag.py       # 文档解析/切块/检索/引用（旁路）
    ├── gateway.py       # 模型/工具网关适配
    ├── trace.py         # trace 写入
    └── replay.py        # replay
```

| 文件 | 职责 | 约束 |
|---|---|---|
| `plugin.toml` | 插件元数据 | name/title/version/description；不写敏感信息 |
| `controller.py` | 路由与参数绑定 | `APIRouter(route_class=OperationLogRoute)`；不写业务逻辑 |
| `schema.py` | 请求/响应模型 | Pydantic；分页/筛选/枚举明确 |
| `model.py` | ORM 模型 | 继承 `ModelMixin`；JSON 用 `JSONType`；向量列 pgvector |
| `crud.py` | 数据访问 | 复用 `CRUDBase`；不自行建连接池 |
| `service.py` | 业务编排 | 事务边界清晰；异常用 `CustomException` |
| `executor.py` | 作业执行 | 行级事务、幂等、取消检查点 |
| `stream.py` | SSE 发布 | 终态事件提交后发送 |
| `config.py` | 配置快照 | 读取 `setting.py` + 插件配置 |
| `dataset.py` | 数据清单 | 来源/版本/快照/校验和/真值/标注 |
| `iteration.py` | 效果迭代 | badcase 采集/归因/改动登记/回归触发；不改判定 |
| `mcp_server.py` | MCP 服务端 | 只读工具、token 鉴权、限流；不承载 Agent 环 |
| `demo.py` | 演示种子与账号 | 幂等种子、只读账号、重跑限行、失败态开关；不伪造数据 |
| `kernel/` | 规则内核 | 归一化、匹配、三档判定、原因码；不调外部服务，判定只在此层 |
| `adapters/` | 参考数据适配 | GLEIF/CSV/别名统一接口；主链路不依赖具体来源，换源不改判定 |
| `agent/doc_rag.py` | 文档 RAG 旁路 | 解析/切块/检索/引用；默认关闭，不改判定 |
| `agent/` | Agent 运行时 | 模型只产候选；判定在 `kernel/` |
| `eval/` | 评测 | 轨迹、消融、失败注入、迭代报告、RAG 评测 |

**工程约定**：

- 插件由 `app/core/discover.py` 自动发现并挂载到 `/verify`；不修改 `app/api/v1/routers.py`。这与仓库当前插件机制一致；`SKILL.md` §3 的“路由统一注册”在插件场景由 discover 承担。
- `module_verify` 为单功能插件，采用平铺布局（`plugin/module_verify/{controller,service,...}`）；`SKILL.md` §3 的 `module/feature` 示例适用于多级模块。
- 不修改底座路由、认证、RBAC、菜单、调度、`modules/ai`。
- 迁移走 Alembic；表前缀 `verify_`；权限点 `module_verify:*`。
- 菜单、按钮权限与角色绑定通过幂等 Alembic 迁移写入 `sys_menu`，不依赖只改种子 JSON。
- 新增依赖登记到 `backend/requirements/*`、`backend/pyproject.toml`、`uv.lock`。
- 开发期不修改 Docker/Compose；部署配置在功能开发完成后统一落地。
- 日志使用 loguru `{}` 占位符；异常统一 `CustomException`。

---

---

## 8. 测试与验证（对齐 SKILL.md §11）

- 新增接口至少覆盖成功/参数校验/未登录或无权限三路径；
- 用例设计覆盖等价类、边界值、输入域、正交组合、接口、UI 六类；
- 测试数据使用 `e2e_` 前缀，测试后清理；不写真实密码/密钥；
- 后端验证：`uv run pytest`、`uv run ruff check app/plugin/module_verify/`；
- 前端验证：`pnpm type-check`、`pnpm test`、`pnpm build:prod`；门禁命令以 [PLAN §4](../PLAN.md#4-质量门禁) 为准；
- 集成测试使用 PostgreSQL 16 + pgvector；SQLite 单测向量用例使用替身或跳过；
- 主链路与评测使用真实模型/嵌入；mock 仅限单测；
- 详细用例与覆盖矩阵见 [TESTING.md](../engineering/TESTING.md)。

---

## 9. 编码与提交规范

- 工程约定以仓库根 `SKILL.md` 为准（§3 后端、§4 前端、§11 测试、§12 时间契约）；
- 业务异常统一 `CustomException`；外部失败降级并记录；日志使用 loguru `{}` 占位符；
- 不修改底座路由、认证、RBAC、菜单、调度、`modules/ai`；
- 只新增 `backend/app/plugin/module_verify/**` 与必要的前端 `views/module_verify/**`、`api/module_verify/**`；
- 迁移走 Alembic；表前缀 `verify_`；权限点 `module_verify:*`；
- 菜单、按钮权限与角色绑定通过幂等 Alembic 迁移写入 `sys_menu`，不得只改 `backend/sql/*.json`；
- 新增依赖按仓库规范登记：通用依赖写 `backend/requirements/base.txt`，数据库驱动写 `backend/requirements/db/*.txt`，并同步 `backend/pyproject.toml` 与 `uv.lock`；
- Docker/Compose、镜像、Nginx、`deploy.sh` 在功能开发完成后统一落地，开发期不修改；
- 设计预留功能本期不实现、不暴露；不允许空实现、假接口、TODO、静默返回或假数据；
- 文档与实现变更必须同步 requirements/design/TESTING/PLAN，避免数据漂移。

---

## 10. 安全架构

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

---

---

## 11. 安全与威胁模型

| 威胁 | 对策 |
|---|---|
| 提示注入 | 工具/文档内容视为数据；裁剪；system prompt 明确忽略指令 |
| 越权判定 | 候选来源分级；verdict 丢弃；判定只由规则 |
| 工具滥用 | Tool Gateway 白名单/schema/超时/幂等/审计 |
| 数据外泄 | 最小外发；数据域过滤为设计预留 |
| 数据造假 | 数据清单/真值/版本/校验和；真实调用与用量对账 |
| 记忆污染 | 人工确认写入；TTL/撤销；只进 MULTI |
| 索引投毒 | 入库审批；版本/来源校验；重建 |
| 密钥泄露 | 环境变量；日志脱敏 |
| 供应链 | 依赖锁定/镜像扫描/SBOM |

---
