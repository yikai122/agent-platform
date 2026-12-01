# 详细设计说明书（LLD）

| 项 | 内容 |
|---|---|
| 文档编号 | AGP-LLD-001 |
| 版本 | v1.2 |
| 状态 | 初稿（待评审） |
| 日期 | 2026-12-01 |
| 上游 | [SRS.md](./SRS.md)、[HLD.md](./HLD.md) |
| 下游 | [TEST.md](./TEST.md) |

> 本文件中的路径均相对仓库根 `d:\WorkSpace\agent-platform`。接口清单为 2026-12-01 对 `backend/app/**/controller.py` 的静态提取结果（共 191 条，含 1 条 WebSocket）。

> v1.1：名单核验的设计部分由原项目计划文档迁入（§7.1 表清单、§8.6 设计态接口、§10.3 详细设计）。§8 的 191 条仍为实测口径，设计接口单列于 §8.6，实现后总数为 201。
> v1.2：底座 190 条接口、25 张表、AI 模块与配置细节改为引用底座仓库；本文只保留 verify 的表、接口与插件详细设计。

---

## 1. 目录结构

```text
backend/
├─ main.py                     # CLI 入口（typer）：run/迁移等；uvicorn factory 启动
├─ app/
│  ├─ __init__.py              # create_app：中间件、异常、路由、静态资源、lifespan
│  ├─ api/v1/routers.py        # 域前缀 → controller 清单（唯一路由事实来源）
│  ├─ common/                  # response/enums/constant 等通用契约
│  ├─ config/                  # setting（pydantic-settings）、路径、DB URL 构造
│  ├─ core/                    # database/redis/dependencies/permission/base_crud/
│  │                           # base_model/base_schema/router_class/discover/
│  │                           # ap_scheduler/sse_manager/security 等
│  ├─ modules/                 # system / monitor / task / ai / common / generator
│  ├─ plugin/                  # module_verify（自动挂载 /verify）
│  ├─ scripts/initialize.py    # 建表、迁移、种子数据、缓存预热
│  ├─ utils/                   # crypto / password / ai_factory / lazy_sdk 等
│  └─ alembic/                 # 迁移脚本
├─ sql/                        # 种子数据（菜单/字典/参数/用户等 JSON）
├─ tests/                      # pytest（单元 + 集成 + 真实依赖）
└─ requirements/               # 生产 pip 清单（base + db/*）
frontend/web/
├─ src/
│  ├─ api/                     # 按域封装接口与类型
│  ├─ router/                  # 静态路由、菜单生成、守卫、刷新
│  ├─ store/modules/           # user/setting/menu/app 等 Pinia
│  ├─ layouts/                 # 壳层、侧栏、多页签、AI 悬浮助手
│  ├─ views/                   # 页面（dashboard/system/monitor/task/ai/generator/verify…）
│  ├─ components/              # 通用组件（表格/表单/图表/业务）
│  ├─ directives/permission/   # v-hasPerm
│  ├─ hooks/、types/、utils/    # 组合式函数、类型、请求封装
│  └─ styles/                  # Tailwind + 主题变量
└─ vite.config.ts、.env*       # 构建与代理配置
docker/                        # Dockerfile、compose、nginx 配置
docs/                          # 需求/设计/规范文档
```

---

## 2. 请求生命周期

```text
HTTP 请求
 → Nginx（TLS/静态/转发）
 → 中间件链（CORS、TrustedHost、请求 ID、异常处理）
 → APIRouter 匹配（内置 domains + 插件动态路由）
 → Security 依赖：get_current_user → token 校验 → Redis 会话 → 权限重算
 → AuthPermission：比对权限点（超管 * / *:*:* 直接放行）
 → Controller：参数校验（Pydantic）→ 调 Service
 → Service：业务校验、事务边界、调用 CRUD/外部服务
 → CRUD：SQLAlchemy 查询/写入（软删除、分页、预加载）
 → 统一响应：SuccessResponse / ErrorResponse
 → 操作日志（OperationLogRoute，写操作落库）
```

异常统一由全局处理器转换为 `ErrorResponse`；业务异常抛 `CustomException(msg, code)`。

---

## 3. 统一契约

### 3.1 响应信封

```json
{
  "code": 200,
  "msg": "操作成功",
  "data": {},
  "status_code": 200,
  "success": true
}
```

- 实现：[response.py](file:///d:/WorkSpace/agent-platform/backend/app/common/response.py#L38-L122)
- HTTP 状态由 `RET.code → status` 映射；业务码与 HTTP 码同时返回，前端以 `code/success` 判断。

### 3.2 分页

请求（Query）：`page_no≥1`、`page_size 1~100`、`order_by`（JSON 数组字符串，如 `[{"id":"asc"}]`）。
响应：`{page_no, page_size, total, has_next, items}`（[base_schema.py](file:///d:/WorkSpace/agent-platform/backend/app/core/base_schema.py#L125-L160)）。

### 3.3 错误码

集中定义于 `app/common/enums.py` 的 `RET`（如 `OK/ERROR/UNAUTHORIZED/FORBIDDEN/...`），业务异常统一 `CustomException`。

---

## 4. 认证与会话实现

| 项 | 实现 |
|---|---|
| Token | JWT HS256；payload `sub=session_id`、`is_refresh`、`exp`、`jti` |
| 有效期 | access/refresh 默认 12h；滑动续期；绝对上限 7 天 |
| 存储 | Redis：`USER_SESSION.key:{session_id}`、`ACCESS_TOKEN.key:{session_id}`、`REFRESH_TOKEN.key:{session_id}` |
| 校验 | 解析 token → 查 session → 校验状态/密码指纹 → 重算权限 → 同步会话快照 |
| 撤销 | 登出/强退/停用/改密时删除三类 key |
| WebSocket | 优先读取 `Sec-WebSocket-Protocol`（`access_token.<jwt>`），`?token=` 兜底；失败关闭码 4001/4003 |
| 白名单 | `WHITE_API_LIST_PATH`（登录、刷新、验证码、参数、健康检查等） |

关键代码：[dependencies.py](file:///d:/WorkSpace/agent-platform/backend/app/core/dependencies.py#L93-L242)、[security.py](file:///d:/WorkSpace/agent-platform/backend/app/core/security.py)。

密码：`PwdUtil` 使用 PBKDF2-SHA256（60 万轮）加盐；种子密码形如 `$pbkdf2-sha256$600000$<salt>$<hash>`。

---

## 5. 权限实现

1. `collect_role_permissions(user)` 汇总用户所有启用且未删除角色的菜单 `permission` 字段，返回 `(permissions, menu_ids)`。
2. 超管：`AuthPermission` 对 `*`、`*:*:*` 直接放行；AI 工具的额外门禁单独判断 `is_superuser`。
3. 广播：权限字符串随会话快照写回 Redis，在线列表/前端刷新读取一致。
4. 前端：`v-hasPerm` 通过 `useAuth().hasAuth()` 判断，无权限直接移除 DOM；菜单树决定路由。

权限命名：`module_<域>:<子模块>:<动作>`；插件使用 `module_<插件名>:<子模块>:<动作>`（如 `module_verify:job:query`）。

---

## 6. 路由与插件机制

### 6.1 内置路由

- 域前缀与 controller 清单集中在 [routers.py](file:///d:/WorkSpace/agent-platform/backend/app/api/v1/routers.py#L29-L65)：`/system`、`/monitor`、`/task`、`/ai`、`/generator`、`/common`。
- controller 内部再定义细分前缀（如 `ChatRouter prefix="/chat"`），最终路径 `/api/v1/ai/chat/...`。

### 6.2 插件路由

- 目录：`app/plugin/module_<name>/controller.py`，顶层 `APIRouter` 实例。
- 映射：`module_<name>` → `/<name>`；`module_verify` → `/verify`。
- 扫描：[discover.py](file:///d:/WorkSpace/agent-platform/backend/app/core/discover.py#L38-L109) 遍历 `module_*/**/controller.py`，导入失败或路由冲突 **中止启动**。
- 元数据：`plugin.toml`（name/title/version/description），不参与运行时依赖。

---

## 7. 数据访问规范

- 基类：[base_model.py](file:///d:/WorkSpace/agent-platform/backend/app/core/base_model.py#L49-L184)
  - `ModelMixin`：`id/uuid/is_deleted/created_time/updated_time/deleted_time` + 两个复合索引。
  - `UserMixin`：`created_id/updated_id/deleted_id` 与关联对象。
  - `JSONType`：PostgreSQL JSONB，SQLite/MySQL 自动降级 JSON。
- CRUD：`app/core/base_crud.py` 统一处理条件操作符、排序、预加载（`created_by/updated_by`）、分页、软删除。
- 数据范围：`data_scope` 1 仅本人 / 2 本部门 / 3 本部门及以下 / 4 全部 / 5 自定义（当前自定义部门关联已废弃）。
- 迁移：模型变更必须生成 Alembic 版本；dev 启动自动 `upgrade head`（[initialize.py](file:///d:/WorkSpace/agent-platform/backend/app/scripts/initialize.py)）。

### 7.1 表清单

底座表（用户/角色/菜单/字典/参数/任务/编排等 25 张）与 Agno 会话表由平台维护，见底座仓库。

本项目新增：

| 表 | 说明 |
|---|---|
| `verify_job` | 名单核验作业 |
| `verify_row` | 行结果（三档 + 依据字段） |
| `verify_trace` | 单行 trace，replay 唯一真源 |
| `verify_decision` | 改判留痕（只追加） |

后置：`verify_alias`（别名记忆）、`verify_event`（审计可选）。

---

## 8. 接口清单（verify 设计态）

> 底座既有 190 条接口（`system` / `monitor` / `task` / `ai` / `generator` / `common`）属于平台能力，不在本文展开，见底座仓库。本节只列本项目新增的 verify 接口。

当前代码仅实现 `GET /verify/ping`（权限 `module_verify:job:query`）；其余为设计态，实现后本项目接口总数为 11 条，底座整体由 191 变为 201。

### 8.6 名单核验插件（设计态，未实现）

以下为设计接口，尚未落地；实现后接口总数由 191 变为 201。当前代码仅实现 `GET /verify/ping`（已计入 §8.5）。

| 方法 | 路径 | 权限 |
|---|---|---|
| POST | `/verify/job` | `module_verify:job:create` |
| GET | `/verify/job/{id}` | `module_verify:job:query` |
| POST | `/verify/job/{id}/run` | `module_verify:job:run` |
| POST | `/verify/job/{id}/cancel` | `module_verify:job:cancel` |
| GET | `/verify/job/{id}/events` | `module_verify:job:query`（SSE） |
| GET | `/verify/row/{id}/trace` | `module_verify:job:query` |
| GET | `/verify/job/{id}/metrics` | `module_verify:job:query` |
| GET | `/verify/record` | `module_verify:job:query` |
| POST | `/verify/record/{id}/override` | `module_verify:record:override` |
| POST | `/verify/record/{id}/rollback` | `module_verify:record:override` |
| GET | `/verify/job/{id}/export` | `module_verify:job:export` |

> 知识库问答不新增 verify 接口：走底座 `modules/ai/chat` 既有会话与知识库能力，verify 仍不 import agno。

SSE 事件：`job.started` / `job.cancel_requested` / `stage.entered` / `stage.left` / `expand.called` / `agent.step` / `agent.tool_call` / `agent.loop_terminated` / `row.decided` / `job.degraded` / `job.finished` / `metrics.updated`。

**错误码**：400 `PARAM_INVALID`、403 `PERMISSION_DENIED`、404 `NOT_FOUND`、409 `JOB_STATE_CONFLICT`、409 `REPLAY_MISMATCH`、422 `IMPORT_FAILED`、500 `INTERNAL`。模型端点不可用不抛 HTTP 错误：作业内降级为 `UNABLE + MODEL_UNAVAILABLE`，接口仍 200。

---

## 9. 底座 AI 模块（边界说明）

chat 会话、模型配置、WebSocket 流式与只读工具由底座 `modules/ai/chat` + Agno 2.5.8 提供，本项目不改动；仅复用其知识库能力做 verify 解释问答（只读，不参与判定）。verify 与 chat 零共享代码（ADR-08），详细实现见底座仓库。

---

## 10. 任务调度与工作流

### 10.1 底座任务与画布（不复用）

定时任务（APScheduler + Redis jobstore + 选主）与画布编排（`task_orchestration` DAG，显式禁环）由底座提供。本项目**不复用**其执行引擎：verify 需要工具调用环与逐步 trace，DAG 引擎不支持。两者关系仅停留在"外围定时任务可触发核验"层面。

### 10.3 名单核验插件（verify）

#### 10.3.1 现状（M1/M2）

| 项 | 状态 |
|---|---|
| 路由 | 仅 `GET /verify/ping`（M1 探针），权限 `module_verify:job:query` |
| 模型 | `verify_job` 已建（状态机、总行数、规则版本、run_mode、replay_of、cancel_requested、model_calls、elapsed_ms） |
| Agent | `agent/graph.py`、`tools.py`、`trace.py`、`replay.py` 目前为占位文件（M4 待实现） |
| 迁移 | `2026_12_01_1700_verify_job_table.py`、`2026_12_01_1600_verify_plugin_menu.py` |
| 前端 | `api/module_verify` 仅类型/常量；页面 `views/module_verify/list`、`job/detail` 为壳 |

#### 10.3.2 数据模型（设计）

| 表 | 关键字段 |
|---|---|
| `verify_job` | id, name, status, total_rows, data_date, rule_version, created_by, created_at, finished_at, model_calls, elapsed_ms, run_mode(fresh/replay), replay_of, cancel_requested |
| `verify_row` | id, job_id, row_no, raw_name, raw_country, verdict, reason_code, lei, matched_name, matched_jurisdiction, score, evidence(JSON), decided_at |
| `verify_decision` | id, row_id, from_verdict, to_verdict, operator_id, reason, created_at（只追加） |
| `verify_trace` | id, row_id, step_no, iteration, decided_by(rule/model), tool, input(JSON), output(JSON), decision(JSON), verdict_attempt(bool), elapsed_ms, created_at |
| `verify_alias`（后置） | id, raw_name, alias_name, lei, source(decision_id), created_at |
| `verify_event`（后置） | id, job_id, seq, event, payload(JSON), created_at |

> `verify_trace` 是 replay 唯一真源：`decided_by='model'` 的行按 `step_no` 顺序重放即可还原环内决策；`decision` 保存模型原始返回（含被拦截的调用），`verdict_attempt` 标记越权尝试。

#### 10.3.3 接口、SSE 与运行模式

接口清单见 §8.6。SSE 复用 [`SSEConnectionManager`](file:///d:/WorkSpace/agent-platform/backend/app/core/sse_manager.py)：它按“用户/全体”路由、无 `job_id` 维度，因此作业事件用 `broadcast` 推送、前端按 `job_id` 过滤；`verify_event` 表仅作审计，不做推流真源。

运行模式：`POST /verify/job/{id}/run` 接受 `{"mode": "fresh" | "replay"}`，立即 202。首次必须 `fresh`（指定 `replay` → 409 `REPLAY_MISMATCH`）；重跑缺省 `replay`，可显式 `fresh`；`data_date`/`rule_version` 变化时必须 `fresh`。

#### 10.3.4 EXPAND 有界 tool-calling 环

模型每步只允许返回两种结构之一，其余丢弃并计违规：

```jsonc
{ "tool": "search_entity", "args": { "name": "ACME 贸易", "country": "CN" } }   // 调工具
{ "final": true, "reason": "no_more_variants" }                                  // 主动结束
```

| 约束 | 取值 | 越界行为 |
|---|---|---|
| 工具白名单 | `search_entity` / `lookup_lei` / `verify_registration` | 非白名单**不执行**，记 `rejected_call`，继续下一步 |
| 最大步数 | `max_agent_steps = 6` | 终止；有候选进 `MULTI`，无候选 `UNABLE` |
| 单行超时 | `agent_row_timeout_ms = 20000` | 终止 + `AGENT_TIMEOUT` |
| 单行 token 预算 | `agent_row_token_budget = 4000` | 终止 + `AGENT_BUDGET_EXHAUSTED` |
| 重复调用 | 同一 `(tool, args)` 第 2 次 | 终止 + `AGENT_LOOP_DETECTED` |
| 输出校验 | 不合协议 | 丢弃 + `AGENT_OUTPUT_INVALID`，连续 2 次终止 |
| 越权判定 | 返回含 `verdict` / `AUTO` | 字段丢弃，记 `verdict_attempt`，判定仍由 `DECIDE` 规则给 |

结果去向：环内产出的候选**一律只进 `MULTI`**，绝不进 `AUTO`；环内不写结论字段。

#### 10.3.5 外层重入与超时

| 参数 | 取值 | 语义 |
|---|---|---|
| `max_expand_rounds` | 1（可配到 2） | 首期最多 2 次 `DECIDE` |
| `max_agent_steps` | 6 | 每轮环内步数 |
| `max_tool_calls_per_row` | 12 | 单行工具调用总上限（跨轮累计） |
| `agent_row_timeout_ms` | 20000 | 单行总超时（跨轮累计，不重置） |
| `tool_timeout_ms` | 5000 | 单次工具调用超时 |
| `job_timeout_ms` | 30 min | 作业级超时，剩余行 `UNABLE + JOB_TIMEOUT` |

达 `max_expand_rounds` 仍有候选但分数不足 → `MULTI`；完全无候选 → `UNABLE + EXPAND_LIMIT_REACHED`。

#### 10.3.6 取消协议（协作式）

1. `cancel` 写 `verify_job.cancel_requested = true` 并推 `job.cancel_requested`；
2. 执行器在三个检查点读标志：取新行前、每轮 `BLOCK` 前、每次工具调用前；
3. 命中即停止取行，当前行标 `CANCELLED`，已产生的 trace 保留；
4. 在途模型调用不强杀，等待返回后丢弃结果、不再发起后续调用；
5. 落定后 `RUNNING → CANCELLED`，推 `job.finished(reason=cancelled)`。

不在环中间抛异常的原因：图状态需干净退出才能保证 `verify_trace` 完整，否则 replay 错位。

#### 10.3.7 trace 写入策略

每行一个 buffer（≤6 步），行进入 `EMIT` 前一次性写入（行独立事务）；写入失败重试 1 次，仍失败 → 该行 `UNABLE + TRACE_WRITE_FAILED`，不静默丢；按 `(row_id, step_no)` 排序，`step_no` 由编排层单调递增。

#### 10.3.8 插件目录与改动边界

```text
backend/app/plugin/module_verify/
├── __init__.py
├── controller.py
├── schema.py
├── crud.py
├── service.py
├── executor.py   # 行队列、并发度、取消检查点
├── stream.py     # SSE 广播封装（复用 core/sse_manager.py）
├── model.py
├── config.yaml   # 预算/阈值配置（FR-12，P2）
├── eval/         # rag_compare.py 对照脚本（离线，不进主链路）
└── agent/        # graph.py / nodes.py / expand.py / tools.py / replay.py / trace.py
```

不改动：`app/modules/ai/**`、`app/modules/ai/tools/registry.py`、`app/config/setting.py`、数据库连接。前端新增 `views/module_verify/**`、`api/module_verify/**`，接口封装对齐菜单 `component_path`。

---

## 11. 前端实现要点

底座已提供路由、鉴权、按钮权限（`v-hasPerm`）、请求封装与 Pinia，本项目只新增 verify 页面：

| 能力 | verify 约定 |
|---|---|
| 页面 | `views/module_verify/list`、`job/detail`；组件 `components/{JobTimeline,TraceDrawer,OverrideDialog}.vue` |
| 接口 | `api/module_verify/{job,stream}.ts`，与菜单 `component_path` 对齐 |
| 权限 | 改判/导出按钮用 `v-hasPerm`，viewer 不渲染 |
| 实时 | SSE 复用底座连接管理，前端按 `job_id` 过滤；断流显示重试 |
| 筛选 | 条件写入 URL query，便于分享 |

---

## 12. 配置项

底座配置（服务、安全、会话、限流、加密、数据库、Redis、验证码、上传、CORS、AI 默认模型、时区）见 [setting.py](file:///d:/WorkSpace/agent-platform/backend/app/config/setting.py)。本项目新增的 verify 预算/阈值配置（FR-12，P2）走插件 `config.yaml`，不写入底座配置。

---

## 13. 编码与协作规范

1. **分层**：controller 只做参数绑定与响应封装；业务规则在 service；SQL 在 crud；禁止跨层调用。
2. **命名**：权限 `module_<域>:<子模块>:<动作>`；表 `sys_/task_/gen_/verify_` 前缀；模型类 `XxxModel`。
3. **错误**：业务异常统一 `CustomException`；不得吞异常；外部依赖失败要降级并记录日志。
4. **注释**：公共函数写清参数/返回/边界；复杂逻辑说明“为什么”。
5. **后端检查**：`uv run ruff check .`、`uv run ruff format .`（line-length 200，规则集 FAST/F/E/W/I/B/C4/UP）。
6. **前端检查**：`pnpm lint`、`pnpm build`。
7. **数据库**：模型改动必须伴随 Alembic 迁移；禁止手改生产表结构。
8. **提交**：约定式提交；PR 目标分支 `dev`；大改动先提 Issue（[CONTRIBUTING.md](file:///d:/WorkSpace/agent-platform/CONTRIBUTING.md)）。
9. **测试**：新增接口至少覆盖成功/参数校验/权限三条路径；修复缺陷补回归用例。
