# 概要设计说明书（HLD）

| 项 | 内容 |
|---|---|
| 文档编号 | AGP-HLD-001 |
| 版本 | v1.2 |
| 状态 | 初稿（待评审） |
| 日期 | 2026-12-01 |
| 上游 | [SRS.md](./SRS.md) |
| 下游 | [LLD.md](./LLD.md)、[TEST.md](./TEST.md) |

> v1.1：名单核验的架构与执行模型由原项目计划文档迁入（§2 技术选型、§3.3 回滚、§5.7 工作流、§6.1 表分组、ADR-09/10、R-07）。
> v1.2：底座既有流程、表分组、安全与非功能细节改为引用底座仓库；本文只保留系统上下文、插件机制与 verify 架构。

---

## 1. 架构总览

### 1.1 系统上下文

```mermaid
flowchart LR
    U[浏览器 / 小程序] -->|HTTPS| N[Nginx]
    N -->|静态资源| W[前端 SPA\nVue3 + Vite]
    N -->|/api/v1 /verify /static| B[FastAPI 后端]
    B --> DB[(MySQL / PostgreSQL / SQLite)]
    B --> R[(Redis)]
    B -->|OpenAI 兼容 HTTP| LLM[外部大模型服务]
    B -->|可选| OBJ[对象存储 / SFTP]
    B -.APScheduler.-> B
```

### 1.2 逻辑分层

| 层 | 职责 | 代表位置 |
|---|---|---|
| 接入层 | TLS、反向代理、静态资源、路径转发 | `docker/nginx`、`deploy.sh` |
| 应用层 | 中间件、路由、依赖注入、控制器、统一响应 | [app/__init__.py](file:///d:/WorkSpace/agent-platform/backend/app/__init__.py)、`app/api/v1` |
| 领域服务层 | 业务编排、校验、事务边界 | `app/modules/*/service.py`、`app/plugin/*/crud.py` 等 |
| 数据访问层 | CRUD、分页、软删除、关系预加载、Alembic | `app/core/base_crud.py`、`*/crud.py`、`app/alembic` |
| 基础设施层 | 数据库/Redis 连接、调度器、缓存、加密、日志 | `app/core`、`app/utils` |
| 表现层 | 菜单驱动路由、权限指令、状态管理、组件 | `frontend/web/src` |

依赖方向：**表现层 → 应用层 → 服务层 → 数据访问层 → 基础设施**；反向只允许事件/回调（调度器、SSE 广播）。

### 1.3 设计原则

1. 单一事实来源：路由表、权限点、菜单数据、数据库迁移各只有一处定义。
2. 约定优于配置：命名、目录、响应信封、分页、错误码全局统一。
3. 启动即校验：插件导入失败、路由冲突、迁移缺失在启动期暴露。
4. 可撤销的安全状态：会话存 Redis，权限每请求重算，踢下线立即生效。
5. 插件化扩展：垂直业务（名单核验）以插件接入，与底座享零共享业务代码。

---

## 2. 技术选型

| 领域 | 选型 | 理由 |
|---|---|---|
| Web 框架 | FastAPI 0.138 | 异步、OpenAPI 原生、依赖注入 |
| ORM | SQLAlchemy 2.0（async） | 三方言兼容、类型化模型 |
| 迁移 | Alembic 1.18 | 模型变更可追溯 |
| 缓存/会话 | Redis 7 | 会话撤销、分布式锁、缓存、调度 jobstore |
| 调度 | APScheduler 3.11 | 内置任务处理器 + Redis 共享存储 |
| AI 编排（底座） | Agno 2.5.8（Agent/Team） | 会话持久化、工具注入、流式输出 |
| AI 编排（verify） | LangGraph（M4 落地） | 有界 tool-calling 环与状态机 |
| 知识库问答（verify） | 底座 Agno 知识库（只读） | 规则条款与 trace 摘要入 kb，解释问答不参与判定 |
| 前端 | Vue3 + TypeScript + Vite 7 + Element Plus + Pinia + Tailwind | 与脚手架规范一致 |
| 依赖管理 | 后端 uv；前端 pnpm | 锁文件可复现 |
| 部署 | Docker Compose + Nginx | 单机可复现交付 |

---

## 3. 部署拓扑

### 3.1 生产（Docker Compose）

```mermaid
flowchart TB
    subgraph Host
        NG[nginx:1.25-alpine] -->|/| FE[web dist]
        NG -->|/api/v1| BE[backend]
        BE --> DB[(mysql:8.0)]
        BE --> RD[(redis:7-alpine)]
    end
    BE -->|-外部| LLM[LLM 服务]
```

- 服务：`mysql`、`redis`、`backend`、`nginx`（[docker-compose.yaml](file:///d:/WorkSpace/agent-platform/docker/docker-compose.yaml#L9-L190)）。
- 后端镜像基于 `docker/backend/Dockerfile`，注入数据库、Redis、JWT/加密、CORS、调度安全等环境变量。
- 前端构建产物挂载到 Nginx；`/api/v1`、`/verify`、`/static` 反向代理到后端。
- 健康检查：容器级 + `/api/v1/monitor/health/check`。

### 3.2 开发

- 后端：`uv run main.py run --env=dev`，端口 8001，热重载。
- 前端：`pnpm dev`，端口 5180，base `/web`，`/api/v1` 代理到 `127.0.0.1:8001`。
- 数据库/Redis：本机实例；`.env.dev` 配置连接。

### 3.3 回滚

- 镜像按 tag 回退；Alembic 迁移必须提供 `downgrade`；审计数据只追加不回滚；凭证只走 `.env`（gitignore）。

---

## 4. 模块划分

### 4.1 后端

| 模块 | 职责 | 关键文件 |
|---|---|---|
| `system` | 认证、用户、角色、菜单、部门、岗位、字典、参数、公告、工单、版本、日志 | `app/modules/system/*` |
| `monitor` | 在线会话、缓存/Redis 浏览器、服务器资源、健康检查 | `app/modules/monitor/*` |
| `task` | 定时任务节点、调度器控制、执行日志、画布编排 | `app/modules/task/*` |
| `ai` | 会话、对话（HTTP/WS）、模型配置、只读工具 | `app/modules/ai/chat/*` |
| `common` | 文件上传/下载 | `app/modules/common/file` |
| `generator` | 数据表导入、模板生成、数据库同步 | `app/modules/generator/gencode` |
| `plugin/module_verify` | 名单核验（自动挂载 `/verify`） | `app/plugin/module_verify/*` |

### 4.2 前端

| 区域 | 职责 |
|---|---|
| `router/` | 静态路由 + 后端菜单生成动态路由、守卫、刷新 |
| `store/modules/` | user（token/权限快照）、setting（用户偏好/aiEnabled）、menu、app |
| `api/` | 按域封装请求与类型 |
| `layouts/` | 壳层布局、侧栏、多页签、全局 AI 悬浮助手 |
| `views/` | 页面：dashboard、system、monitor、task、ai、generator、verify、fastlink、exception |
| `components/` | 通用表格/表单/图表/业务组件 |
| `directives/permission` | `v-hasPerm` 按钮级权限 |

---

## 5. 关键流程设计

> 底座既有流程（登录鉴权、菜单路由、定时任务与调度选主、AI 流式对话、画布编排）见底座仓库，本文不展开；以下只保留与 verify 集成相关的流程。

### 5.6 插件自动发现

```mermaid
flowchart TB
    A[启动] --> B[扫描 app/plugin/module_*/**/controller.py]
    B --> C[按 module_x → /x 建容器路由]
    C --> D[导入 controller 并挂载顶层 APIRouter]
    D --> E[全局路由冲突检测]
    E -->|冲突/导入失败| F[中止启动]
    E -->|通过| G[服务可用]
```

### 5.7 名单核验工作流（verify）

**分层与数据流**

```text
Vue3 管理端（作业列表 / 详情时间线 / trace 抽屉 / 改判 / 导出 / 问一问）
        │ HTTP + SSE
FastAPI 路由层（RBAC 鉴权 · 操作审计 · 统一响应）
        │
作业执行器（service 层 · BackgroundTasks 后台任务）
  行队列（并发 4）→ 每行走一次 LangGraph 图
  BLOCK → DECIDE →（候选不足）EXPAND⟲ ≤1 轮 → DECIDE → EMIT
        │
工具层（verify 自带 agent/tools.py）：search_entity · lookup_lei · verify_registration
        │
存储：verify_job / verify_row / verify_trace / verify_decision（后置 verify_alias / verify_event）
```

**执行模型**

| 项 | 取值 | 说明 |
|---|---|---|
| run 语义 | 202 + job_id，后台执行 | 不阻塞 HTTP，进度走 SSE/轮询 |
| 执行载体 | `BackgroundTasks` + `asyncio.Semaphore(row_concurrency)` | 不使用底座 APScheduler（定时语义，不适配行队列） |
| 行级并发 | `row_concurrency = 4`（可配） | 100 行 ≤60s 的前提 |
| 事务边界 | 每行独立事务 | 单行失败不连累批次（NFR-03） |
| 幂等 | `row_id + run_mode` 跳过已完成行 | 防重复计费，支持续跑 |
| 背压 | 有界队列（并发 × 2） | 防全量读入内存 |

**图定义**：LangGraph `StateGraph`，节点 `BLOCK / DECIDE / EXPAND / EMIT`；条件边 `DECIDE→EXPAND`（候选不足）、`EXPAND→BLOCK`（有新候选）、`DECIDE→EMIT`（候选充足）；跨阶段状态仅 `rows / stage / needs_expand / counters / budget / replay`。

**边界**：verify 不 import agno，agno 只服务 chat 与会话；知识库问答走底座 kb，只读不参与判定（ADR-09/10）。详细设计见 [LLD §10.3](./LLD.md)。

---

## 6. 数据架构

底座 25 张业务表与 Agno 会话表由平台维护，见底座仓库。本项目新增 4 张 `verify_*` 表（`job / row / trace / decision`），继承底座 `ModelMixin`（`id / uuid / is_deleted / created_time`），JSON 列统一用 `JSONType`（PostgreSQL 映射 JSONB）。表结构见 [LLD §10.3.2](./LLD.md)。

---

## 7. 安全架构

认证、会话、授权、数据保护、CORS、审计与输入边界由底座统一实现，见底座仓库。本项目只关注两条：① 凭证只走环境变量，对外只发 `{公司名, 国家}`（NFR-07）；② verify 权限点独立为 `module_verify:*`，viewer 只读、直调改判接口 403（FR-10）。

---

## 8. 扩展方式（插件）

1. 建 `app/plugin/module_x/controller.py`，顶层 `APIRouter` 实例；`module_x` 自动映射 `/x`。
2. 可选 `plugin.toml` 填元数据；模型文件自动被收集。
3. 自带迁移与菜单迁移；权限点 `module_x:*`。
4. 约束：不得反向依赖其他插件；启动期路由冲突会导致失败。

底座内新增模块与内置任务处理器的做法见底座仓库。

---

## 9. 非功能设计

平台层（性能、可用性、可观测、兼容、维护）由底座保障，见底座仓库。本项目补充 verify 的 NFR-01~14：可复算（仅 replay）、降级不阻断、100 行 ≤60s、replay 零模型、问答只读隔离，见 [SRS §4.5](./SRS.md)。

---

## 10. 架构决策记录（ADR 摘要）

| ADR | 决策 | 取舍 |
|---|---|---|
| ADR-01 | 统一响应信封 + 业务码 | 前端处理一致，牺牲部分 REST 纯粹性 |
| ADR-02 | JWT + Redis 会话（非纯无状态） | 获得即时撤销与在线治理，增加 Redis 依赖 |
| ADR-03 | 权限每请求 DB 重算 | 授权即时生效，增加一次查询；已用会话快照兜底 |
| ADR-04 | 菜单驱动动态路由 | 运营可配菜单，路由契约需与 `component_path` 保持同步 |
| ADR-05 | 插件自动发现 + 启动期冲突检测 | 扩展零侵入，插件错误会阻断启动（有意为之） |
| ADR-06 | 调度器 Redis 锁选主 | 支持多 worker，需 Redis 可用 |
| ADR-07 | Agno 复用主库方言存会话 | 部署简单，会话表与业务表同库 |
| ADR-08 | verify 与 chat 双引擎零共享 | 边界清晰，存在少量编排能力重复 |
| ADR-09 | 知识库问答只读、不参与判定 | 保住 replay 可复算；问答走底座 kb，verify 仍不 import agno |
| ADR-10 | fresh / replay 双模式 | `fresh` 可审计但不保证复算；`replay` 不调模型、字段级一致 |

---

## 11. 风险与演进

| 风险 | 描述 | 建议 |
|---|---|---|
| R-01 | AI `chat:update` 权限含模型配置写操作，可自定义端点 | 拆 `module_ai:model:manage`；`base_url` 白名单 |
| R-02 | AI 无配额/限流/内容审核 | 增加每日配额、并发限制、敏感词审核 |
| R-03 | AI 附件未接入 | 明确需求后接通或隐藏入口 |
| R-04 | verify 后端接口未实现（仅探针） | 按 SRS §3.8 与 [PLAN §4](../PLAN.md) 排期 M3~M6 |
| R-07 | 知识库问答答非所问、被质疑为摆设 | 回答必须引用条款或行字段，无引用即未命中；问答只读隔离（NFR-14） |
| R-05 | 对象存储 SDK 未声明依赖 | 以 extra 或插件依赖声明，避免环境漂移 |
| R-06 | 文档基线（250 接口）与当前 191 条不一致 | 以本文档实测数为准，更新 COVERAGE-PLAN |

---

## 12. 演进路线

1. **M1 安全收敛**：权限拆分、base_url 白名单、AI 配额、对话审计。
2. **M2 能力补齐**：附件解析、内容审核、模型故障降级可视化。
3. **M3 业务落地**：verify 作业/行结果/SSE/改判/导出全链路。
4. **M4 工程化**：覆盖率回归、文档与接口契约自动化校验。
