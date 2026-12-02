# 详细设计说明书（LLD）

> 状态说明：本文件是目标设计（未实现）。当前实现进度以 [PLAN.md](../PLAN.md) 为准。

| 项 | 内容 |
|---|---|
| 文档编号 | AGP-LLD-001 |
| 版本 | v4.10 |
| 状态 | 评审稿 |
| 日期 | 2026-12-02 |
| 上游 | [SRS.md](./SRS.md)、[HLD.md](./HLD.md) |
| 下游 | [TEST.md](./TEST.md)、[PLAN.md](../PLAN.md) |

> v4.10：合并 §16/§16.1 页面表，删除重复清单。
> v4.9：补 §16.1 菜单与页面落地节奏，明确不提前暴露未实现页面。
> v4.8：明确表结构参考 Agno、运行时不依赖 Agno（HLD ADR-25）。
> v4.7：补核心表 Mermaid ER 图（当前已实现 4 张表）。
> v4.6：公共审计字段命名对齐脚手架（`created_time/updated_time/created_id` 等），修正文档漂移。
> v4.5：响应信封示例对齐脚手架实际约定（成功业务码 0），与前端 `ResultEnum.SUCCESS=0` 一致。
> v4.4：补行状态字段、幂等与去重契约、OpenAPI/SSE 契约、遥测契约、迁移回填与评测协议；对齐配置优先级与插件布局说明。
> v4.3：补行级重试契约（attempt 字段、退避、预算）、作业级 retry_of、trace/replay 与 SSE 口径。
> v4.2：补 LangGraph 状态边界（§7.11）、Redis 缓存策略（§13.5）与 RAG 默认参数校准说明。
> v4.1：补 kernel/adapters、RAG 参数与目标、A/B 契约、报告导出与文档问答接口、demo 开关；修正模块落点。
> v4.0：按中小公司岗位口径重排重心。新增效果迭代契约（§14.9、§4 表、§5.1 接口）、文档 RAG 旁路（§9.5）与 MCP 只读工具服务（§5.1、§11）；Agent 工具契约扩至 5 个基础工具 + 1 个可选语义工具（§7.6）；治理扩展契约收敛，细节见 SRS 附录 A。本文只定义模块契约与实现落点，不按优先级组织。
> v3.0：按脚手架 `SKILL.md` §3 后端、§4 前端、§11 测试与仓库工程规范重构；优先级与排期见 [PLAN](../PLAN.md)。
> 本文不写伪代码；需求见 SRS，架构决策见 HLD。

---

## 1. 模块结构与工程约定（对齐 SKILL.md §3）

> 本节只列自研模块；底座能力（认证、RBAC、菜单、SSE 传输、文件、模型配置）的归属与证据见 [HLD §4.3](./HLD.md)，不在此重复。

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

## 2. 统一契约

### 2.1 响应信封

```json
{ "code": 0, "msg": "成功", "data": {}, "status_code": 200, "success": true }
```

- `code` 是业务码，成功默认取 `RET.OK.code=0`；`status_code` 才是 HTTP 状态码。
- 前端 `ResultEnum.SUCCESS=0`，与后端默认成功码一致。
- `msg` 可由控制器覆盖（如探针返回 `pong`），默认值为 `RET.OK.msg="成功"`。
- `RET.SUCCESS=(200, "操作成功")` 仅用于需要显式 200 业务码的场景，默认成功响应使用 `RET.OK`。

所有接口声明 `response_model=ResponseSchema[T]`，返回 `SuccessResponse(data=..., msg=...)`；控制器使用 `APIRouter(route_class=OperationLogRoute, tags=[...])` 记录操作日志。

### 2.2 分页

请求：`page_no ≥ 1`、`page_size 1~100`；响应：`{page_no, page_size, total, has_next, items}`。

### 2.3 错误码与异常

- 成功响应统一由 `app/common/response.py` 的 `ResponseSchema` 构造，接口返回 `SuccessResponse(data=..., msg=...)`。
- 业务错误统一 `raise CustomException(msg=..., code=RET.*)`；构造器不接受 `status_code`，HTTP 状态由 `code` 经 `resolve_http_status` 推导。
- 参数校验失败由 `RequestValidationError` 统一处理，返回 **422**；插件内不得自造字符串错误码或使用 `HTTPException`。

| 场景 | 契约 |
|---|---|
| 成功 | HTTP 200/201/202 + `{code, msg, data, status_code, success}` |
| 参数校验失败 | 422（`RequestValidationError`） |
| 未登录/令牌失效 | 401（`RET.UNAUTHORIZED` / `RET.TOKEN_EXPIRED`） |
| 无权限 | 403（`RET.NO_PERMISSION`） |
| 资源不存在 | 404（`RET.NOT_FOUND`） |
| 状态冲突 | 409（`RET.CONFLICT`） |
| 导入/业务校验失败 | `CustomException(code=RET.PARAMERR/DATAERR)` |
| replay 版本不一致 | 409（`RET.CONFLICT`），`data` 中带 `REPLAY_MISMATCH` 说明 |
| 数据版本缺失/不一致 | 409（`RET.CONFLICT`），`data.reason_code=DATA_VERSION_MISSING` |
| 模型不可用 | 作业内降级 `UNABLE + MODEL_UNAVAILABLE`，接口仍 200/202 |

> `MODEL_UNAVAILABLE / AGENT_TIMEOUT / DATA_*` 属于原因码闭集，写入 `data.reason_code`，不替代 `RET` 错误码。

---

## 3. 认证与权限集成

- 认证、会话、RBAC 复用底座；新增接口全部声明 `module_verify:*` 权限点；
- 控制器使用 `Security(AuthPermission(["module_verify:<资源>:<动作>"]))`；
- 工具权限独立：`module_verify:tool:<name>`；MCP 调用使用 `module_verify:mcp:invoke`；
- 文档接口使用 `module_verify:doc:read/write`；MCP 使用服务账号 token，独立于 Web 会话认证；
- 数据域过滤在查询层完成，不依赖前端（设计预留；本期单租户）；
- 双控为设计预留；本期保留权限校验与审计；
- 服务账号只授予最小工具与模型权限；
- 所有新增接口必须覆盖成功/参数校验/未登录或无权限三路径（`SKILL.md` §11）。

---

## 4. 数据模型

| 表 | 关键字段 |
|---|---|
| `verify_job` | id, uuid, name, status, total_rows, data_source, data_date, data_version, dataset_version, rule_version, agent_version, prompt_version, prompt_hash, model_version, tool_versions(JSON), index_version, embedding_version, trace_schema_version, config_snapshot(JSON), run_mode, replay_of, retry_of, cancel_requested, model_calls, tool_calls, embedding_calls, prompt_tokens, completion_tokens, total_tokens, estimated_cost, elapsed_ms, created_id, created_time, finished_at |
| `verify_row` | id, job_id, row_no, raw_name, raw_country, verdict, reason_code, status(PENDING/RUNNING/RETRY_WAIT/COMPLETED/FAILED_FINAL/SKIPPED), lei, matched_name, matched_jurisdiction, score, candidate_source, rule_version, data_source, data_version, index_version, dataset_version, trace_id, attempt_no, max_attempts, retry_reason, evidence(JSON), review_status, decided_at |
| `verify_trace` | id, trace_id, job_id, row_id, attempt_no, step_no, iteration, phase(rule/plan/act/observe/decision), decided_by(rule/model/tool), tool, tool_version, input(JSON), output(JSON), observation_digest(JSON), decision(JSON), verdict_attempt(bool), prompt_tokens, completion_tokens, total_tokens, error_code, termination_reason, elapsed_ms, created_time |
| `verify_decision` | id, row_id, from_verdict, to_verdict, operator_id, reason, created_time（只追加） |
| `verify_alias` | id, raw_name, alias_name, country, lei, source_decision_id, confidence, status(active/revoked), expires_at, created_id, created_time, revoked_at, revoke_reason |
| `verify_embedding` | id, entity_key, name, country, lei, embedding(vector), model_version, index_version, source(gleif/alias), status, created_time |
| `verify_dataset` | id, dataset_id, name, source, version, snapshot_path, checksum, record_count, truth_source, labeler, reviewer, license, status, created_time |
| `verify_eval_report` | id, report_id, dataset_version, baseline_versions(JSON), candidate_versions(JSON), metrics(JSON), ablation(JSON), failure_injection(JSON), conclusion, report_path, created_id, created_time |
| `verify_badcase` | id, source(eval/override/unable/low_score), job_id, row_id, trace_id, expected, actual, attribution(enum), attribution_note, status(open/attributed/fixed/wontfix), created_id, created_time, updated_time |
| `verify_iteration` | id, change_id, change_type(prompt/tool/rule/threshold/model), change_scope(JSON), badcase_ids(JSON), expected_impact, owner_id, baseline_versions(JSON), candidate_versions(JSON), status(draft/regressing/passed/failed/active/rolled_back), experiment_id, variant, assignment_key, sample_size, created_time |
| `verify_iteration_report` | id, report_id, iteration_id, attribution_stats(JSON), change_list(JSON), regression(JSON), comparison(JSON), conclusion, report_path, created_id, created_time |
| `verify_document` | id, doc_id, name, source, version, checksum, parse_status, chunk_count, index_version, status, created_id, created_time |
| `verify_doc_chunk` | id, doc_id, chunk_no, content, page_no, offset, embedding(vector), index_version, status |
| `verify_mcp_call` | id, caller_id, tool, args_digest, result_status, elapsed_ms, trace_id, created_time |
| `verify_demo_seed` | id, seed_version, dataset_id, dataset_version, job_id, eval_report_id, iteration_report_id, status, created_time |

**核心表 ER 图（当前已实现）**

```mermaid
erDiagram
    verify_job ||--o{ verify_row : "1:N (job_id)"
    verify_job ||--o{ verify_trace : "1:N (job_id)"
    verify_row ||--o{ verify_trace : "1:N (row_id)"
    verify_row ||--o{ verify_decision : "1:N (row_id)"

    verify_job {
        int id PK
        string uuid UK
        string name
        string status
        int total_rows
        string run_mode
        int created_id
        datetime created_time
        datetime finished_at
    }

    verify_row {
        int id PK
        int job_id FK
        int row_no
        string raw_name
        string raw_country
        string verdict "AUTO/MULTI/UNABLE"
        string reason_code
        string status
        string lei
        float score
        string candidate_source
        int attempt_no
        datetime decided_at
    }

    verify_trace {
        int id PK
        string trace_id
        int job_id FK
        int row_id FK
        int attempt_no
        int step_no
        string phase
        string decided_by
        string tool
        string tool_version
        int total_tokens
        string termination_reason
        datetime created_time
    }

    verify_decision {
        int id PK
        int row_id FK
        string from_verdict
        string to_verdict
        int operator_id
        string reason
        datetime created_time
    }
```

> 图中只画已建表的 4 张核心表；其余 11 张设计表见上表，待对应里程碑落地后再补关系。`verify_trace` 是 replay 唯一真源，`verify_decision` 只追加。

设计预留表（本期不建或建表但明确未使用）：`verify_review`、`verify_shadow_run`。

规则：

- 所有业务表继承底座 `ModelMixin`；需要创建人/更新人审计时继承 `UserMixin`（自动提供 `created_id/updated_id/deleted_id` 与关系属性），也可按需显式声明 `created_id`；JSON 列用 `JSONType`；向量列用 pgvector 类型；
- 公共审计列以脚手架为准：`ModelMixin` 提供 `created_time / updated_time / deleted_time`；`UserMixin` 提供 `created_id / updated_id / deleted_id` 及对应关系属性；`created_by / updated_by / deleted_by` 不是数据库列名；
- 表结构设计参考 Agno 的 `traces/spans/evals/knowledge` 拆分，但不使用 `agno_*` 表；verify 表自持，运行时不依赖 Agno（HLD ADR-25）；
- 软删除 `is_deleted`；审计只追加；
- `verify_trace` 是 replay 唯一真源；
- `verify_embedding` 的 `index_version` 必须与作业快照一致；
- `verify_dataset` 是数据真实性证据；作业/行/导出的 `data_version/dataset_version` 必须能回指到它；
- `verify_eval_report` 必须绑定数据集、规则、模型、prompt、tool、索引版本；
- `verify_badcase` 的归因是闭集，必须能回指 `row_id/trace_id`；`verify_iteration` 未通过回归不得置为 `active`；
- `verify_iteration_report` 必须绑定改动前后版本与数据集版本，且可一键复跑；
- `verify_document/verify_doc_chunk` 只在文档 RAG 开启时使用；索引版本独立，重建期间旧索引可查；
- 文档切块不得进入 `BLOCK/DECIDE`；问答引用必须能回指 `doc_id/chunk_id`；
- `verify_mcp_call` 只记录调用，不参与判定；MCP 失败不影响作业状态；
- `verify_demo_seed` 只记录演示种子，不参与业务判定；种子必须可回指真实数据/版本，禁止伪造；
- 时间字段统一存 UTC，接口与页面按 `settings.TIMEZONE` 展示；Excel 导出前把 aware datetime 转为 naive；
- pgvector 列仅在 PostgreSQL 生效；SQLite 单测使用替身列或跳过向量用例，集成测试使用 PostgreSQL 16 + pgvector；
- 设计预留表不得以半成品出现在菜单/接口/页面；
- `FAILED_FINAL` 行即隔离列表，只读展示，可人工改判或新作业处理；不自动重试。

### 4.1 迁移与回填

所有 `verify_*` 变更走 Alembic，按 expand → backfill → switch → contract：

1. **expand**：新增列可空或带 `server_default`，不改旧列类型；
2. **backfill**：分批回填，记录批次、行数与校验和；
3. **switch**：代码双读/双写过渡后再切主路径；
4. **contract**：确认无旧代码依赖后再收紧非空或删除旧列。

要求：必须提供 downgrade；升级后校验行数、关键字段空值率、`attempt_no/retry_of` 默认值；业务迁移中禁止夹带删除历史数据的 DDL。

---

## 5. 接口清单

### 5.1 本期接口

> OpenAPI 由 Pydantic `response_model` 自动生成，作为唯一接口契约；本表只做索引。新增/修改接口必须同步 OpenAPI 与前端 `api/module_verify/`。

| 方法 | 路径 | 权限 |
|---|---|---|
| POST | `/verify/job` | `module_verify:job:create` |
| GET | `/verify/job` | `module_verify:job:query` |
| GET | `/verify/job/{id}` | `module_verify:job:query` |
| POST | `/verify/job/{id}/run` | `module_verify:job:run` |
| POST | `/verify/job/{id}/cancel` | `module_verify:job:cancel` |
| GET | `/verify/job/{id}/events` | `module_verify:job:query`（SSE） |
| GET | `/verify/row` | `module_verify:job:query` |
| GET | `/verify/row/{id}/trace` | `module_verify:job:query` |
| POST | `/verify/row/{id}/override` | `module_verify:record:override` |
| POST | `/verify/row/{id}/rollback` | `module_verify:record:rollback` |
| GET | `/verify/job/{id}/export` | `module_verify:job:export` |
| GET | `/verify/job/{id}/metrics` | `module_verify:job:query` |
| GET | `/verify/meta/versions` | `module_verify:config:query` |
| GET | `/verify/meta/datasets` | `module_verify:config:query` |
| POST | `/verify/eval/run` | `module_verify:eval:run` |
| GET | `/verify/eval/report` | `module_verify:eval:read` |
| GET | `/verify/iteration/badcase` | `module_verify:iteration:read` |
| POST | `/verify/iteration/badcase/{id}/attribute` | `module_verify:iteration:write` |
| POST | `/verify/iteration/change` | `module_verify:iteration:write` |
| POST | `/verify/iteration/change/{id}/regress` | `module_verify:iteration:write` |
| GET | `/verify/iteration/report` | `module_verify:iteration:read` |
| GET | `/verify/iteration/report/{id}` | `module_verify:iteration:read` |
| GET | `/verify/eval/report/{id}/export` | `module_verify:eval:read` |
| GET | `/verify/iteration/report/{id}/export` | `module_verify:iteration:read` |
| POST | `/verify/doc` | `module_verify:doc:write` |
| GET | `/verify/doc` | `module_verify:doc:read` |
| POST | `/verify/doc/qa` | `module_verify:doc:read` |
| POST | `/verify/doc/{id}/reindex` | `module_verify:doc:write` |
| POST | `/verify/mcp` | `module_verify:mcp:invoke`（JSON-RPC，MCP 协议） |
| GET | `/verify/demo` | `module_verify:job:query`（演示入口状态） |
| POST | `/verify/job/{id}/qa` | `module_verify:job:query` |
| PUT | `/verify/config` | `module_verify:config:update` |

> 路由由 `app/core/discover.py` 自动挂载：`module_verify → /verify`；对外完整路径为 `/api/v1/verify/...`（`settings.ROOT_PATH`），前端经 `VITE_APP_BASE_API` 拼接。

### 5.2 设计预留接口（本期不实现、不暴露）

| 方法 | 路径 | 权限 |
|---|---|---|
| GET | `/verify/review` | `module_verify:review:query` |
| POST | `/verify/review/{id}/claim` | `module_verify:review:claim` |
| POST | `/verify/review/{id}/decide` | `module_verify:review:decide` |
| POST | `/verify/job/{id}/shadow` | `module_verify:shadow:run` |
| GET | `/verify/shadow/{id}` | `module_verify:shadow:read` |

> 外部审批不新增核心接口；通过 `ApprovalGateway` 适配器对接飞书/钉钉/OA（设计预留）。

---

## 6. 作业执行器

- `run` 立即返回 202 + job_id；
- 行队列有界（并发 × 2），`asyncio.Semaphore(row_concurrency)` 控制并发；
- 每行独立事务；单行失败不连累批次；
- 幂等键：`row_id + run_mode`；已完成行跳过；`run_mode` 取 `fresh/replay/retry/demo_rerun`；
- 行级重试：仅 `MODEL_UNAVAILABLE/TOOL_TIMEOUT/TOOL_ERROR`（`AGENT_TIMEOUT` 可选）；`max_attempts=2` 含首次；退避 1s 起、倍数 2、带抖动；重试不重置单行 20s/4000 token 总预算；业务失败不重试；
- 作业级恢复：基础设施失败且无已完成行 → 新 job（`retry_of`、`run_mode=retry`），最多 2 次；有已完成行不自动重试；旧 job/trace 保留；

### 6.1 幂等与去重

| 层级 | 键 | 规则 |
|---|---|---|
| 逻辑行 | `job_id + row_id + run_mode` | 同一逻辑行只落一个最终结论 |
| 尝试 | `逻辑行 + attempt_no` | 每次重试独立 trace，不覆盖 |
| trace | `row_id + attempt_no + step_no` | replay 只取最大 attempt |
| SSE | `job_id + row_id + attempt_no + event_type` | 允许重复投递，客户端去重 |
| 导出 | `job_id + export_version` | 重复导出不产生重复行 |

外部工具只读、无副作用；成本按 attempt 汇总，逻辑行只计最终结论；MCP 只读调用不参与判定。
- 取消检查点：取行前、BLOCK 前、工具调用前、嵌入/记忆检索前；
- 作业超时：剩余行 `UNABLE + JOB_TIMEOUT`；
- 终态事件在事务提交后发送；
- 作业启动时校验 `data_version/dataset_version/index_version`；缺失或快照不可用 → `UNABLE + DATA_VERSION_MISSING/DATA_SOURCE_UNAVAILABLE`，不静默继续；
- 主链路使用真实模型/嵌入；`mock` 只允许在测试配置启用，生产路径禁止。

---

## 7. Agent 运行时

### 7.1 定位

单 Agent，一行一次图执行。不是开放式 ReAct：不要求自由 Thought；规划由状态机/计划产物承担，Reasoning 由规则内核承担，模型只做 Act/Observe。

### 7.2 环内状态

```jsonc
{
  "row": { "raw_name": "", "raw_country": "" },
  "candidates": [],
  "step": 0,
  "seen_calls": [],
  "plan": null,
  "budget": { "steps_left": 6, "tokens_left": 4000, "deadline_ms": 20000 },
  "termination": null
}
```

### 7.3 上下文构造

只允许包含：

1. system prompt：角色、禁止 verdict、工具白名单、action schema、终止协议；
2. 当前行：`raw_name / raw_country`；
3. 候选摘要：Top-K 的 `name / country / lei / score / source`；
4. 步骤摘要：`tool / tool_version / args_digest / observation_digest`；
5. 剩余预算；
6. 计划：≤3 步，仅策略描述。

禁止：原始大 JSON、其他行、密钥、历史作业全文、任何“建议结论”。裁剪顺序：先删最旧 observation，再截候选 Top-K。

### 7.4 受控规划

计划 schema：

```jsonc
{
  "goal": "补充候选",
  "steps": [
    { "action": "search_entity", "args": { "name": "ACME", "country": "CN" }, "purpose": "name_variant" },
    { "action": "semantic_search_entity", "args": { "name": "ACME" }, "purpose": "cross_language" }
  ]
}
```

规则：

- 最多 3 步；超出截断；
- 计划不能包含 verdict/原因码；
- 每步执行前仍经过 Tool Gateway 校验；
- 计划落 trace 的 `phase=plan`；
- replay 直接重放计划，不重新规划；
- 计划无效：丢弃并记 `AGENT_OUTPUT_INVALID`，退回普通 EXPAND。

### 7.5 动作与观察

```jsonc
{ "tool": "search_entity", "args": { "name": "ACME 贸易", "country": "CN" } }
{ "final": true, "reason": "no_more_variants" }
```

Observation：

```jsonc
{
  "ok": true,
  "candidates": [{ "name": "", "country": "", "lei": "", "score": 0.9, "source": "semantic" }],
  "error_code": null,
  "digest": "3 candidates; top=0.90; country=CN"
}
```

规则：非白名单不执行；verdict/AUTO 字段丢弃并记 `verdict_attempt`；工具结果截断后回灌；工具输出视为数据；重复 `(tool,args)` 第二次终止。

### 7.6 工具契约

| 工具 | 输入 | 输出 | 超时 | 约束 |
|---|---|---|---|---|
| `search_entity` | name, country?, top_k≤10 | 候选（name/country/lei/score/source） | 5s | 只读；词法索引；上限 50 |
| `lookup_lei` | lei | 实体详情 | 5s | 只读；GLEIF/本地参考 |
| `verify_registration` | name, country, lei? | 注册状态与依据 | 5s | 只读；不返回 verdict |
| `lookup_alias` | name, country? | 别名/曾用名 + 来源/置信度 | 5s | 只读；别名只作候选；不得改写别名表 |
| `lookup_jurisdiction` | country 或 lei | 辖区、注册地、状态 | 5s | 只读；用于辖区冲突判断，不返回 verdict |
| `semantic_search_entity` | name, country?, top_k≤10 | 候选 + source/score | 5s | 默认关闭；只读；关闭零嵌入；失败回退词法 |

通用：5 个基础工具 + 1 个可选语义工具；幂等、无副作用、结构化错误、单行工具调用 ≤12、结果裁剪。

### 7.7 终止矩阵

以下预算均为**单行跨轮累计**；工具与模型调用次数不因子图重入而重置。

| 触发 | 终止原因 | 候选去向 |
|---|---|---|
| 模型 final | null | 有候选 → MULTI；无 → 保持原判定 |
| 步数达 6 | `AGENT_STEP_LIMIT_REACHED` | 有 → MULTI；无 → UNABLE |
| 单行超时 20s | `AGENT_TIMEOUT` | 有 → MULTI；无 → UNABLE |
| token 耗尽 | `AGENT_BUDGET_EXHAUSTED` | 有 → MULTI；无 → UNABLE |
| 重复调用 | `AGENT_LOOP_DETECTED` | 有 → MULTI；无 → UNABLE |
| 连续 2 次非法输出 | `AGENT_OUTPUT_INVALID` | 有 → MULTI；无 → UNABLE |
| 工具超时 | `TOOL_TIMEOUT` | 回灌 observation；连续失败终止 |
| 工具错误 | `TOOL_ERROR` | 回灌；连续 2 次终止 |
| 外层重入耗尽 | `EXPAND_LIMIT_REACHED` | 有 → MULTI；无 → UNABLE |
| 模型不可用 | `MODEL_UNAVAILABLE` | 不进入环，直接降级 |
| 数据版本缺失 | `DATA_VERSION_MISSING` | 不进入环，直接 UNABLE |
| 数据源不可用 | `DATA_SOURCE_UNAVAILABLE` | 有快照可用则继续；否则 UNABLE |
| 数据质量冲突 | `DATA_QUALITY_CONFLICT` | 有候选 → MULTI；无 → UNABLE |

### 7.8 候选来源与判定上限

`BLOCK` 为候选标注 `lexical / semantic / memory / model`。`DECIDE` 硬规则：**最高候选来源不是 `lexical` 时，结论最高只能到 `MULTI`**。任何模型/语义/记忆候选不得直接 AUTO。

### 7.9 Trace 与 Replay

Trace 必填字段见 §4。写入策略：每行 buffer（≤6 步），进入 EMIT 前一次性写入；失败重试 1 次，仍失败 → `UNABLE + TRACE_WRITE_FAILED`。

重试与 trace：

- trace 唯一键：`(row_id, attempt_no, step_no)`；行结果记录最终的 `attempt_no/max_attempts/retry_reason`；
- 每次尝试独立写 trace，重试历史保留，不覆盖前一次；
- 成本/token 按 attempt 汇总到作业；行级只记最终 attempt 的结论；
- replay 默认取该行最大 `attempt_no` 的 trace 重放；历史 attempt 不作为 replay 输入。

Replay：

1. 校验版本快照（agent/prompt/model/tool/rule/index/embedding/data/dataset/trace_schema）；不一致 → 409 `REPLAY_MISMATCH`；
2. 按 `row_id, 最大 attempt_no, step_no` 读 trace；缺 trace → `UNABLE + TRACE_MISSING`；
3. 用 trace 的 output/observation_digest 重建状态，不调模型/工具/嵌入/记忆；
4. 用同一规则重算，与 trace decision 字段级比对；
5. 不一致 → `UNABLE + REPLAY_MISMATCH`；
6. 作业断言：`model_calls=0`、`tool_calls=0`、`embedding_calls=0`。

### 7.10 Agent Spec 与 Prompt Registry（轻量）

**Agent Spec** 至少包含：

| 字段 | 说明 |
|---|---|
| `agent_id / agent_version` | Agent 标识与版本 |
| `goal` | 本 Agent 的职责边界（只补候选，不判定） |
| `system_prompt_ref` | 指向 Prompt Registry 的版本引用，不内联正文 |
| `model_params` | 模型、温度、最大 token、工具调用模式 |
| `tool_versions` | 允许的工具及版本 |
| `output_schema` | action/final 协议 |
| `safety_policy` | verdict 丢弃、白名单、预算、注入防护 |
| `eval_report_ref` | 上线前评测报告 |
| `status` | `draft / eval / shadow / prod / retired`；本期只要求 `prod` 可用 |
| `rollback_to` | 上一个可回滚版本 |

**Prompt Registry** 至少包含：`prompt_id / version / hash / content_ref / change_reason / eval_report_ref / status / created_id / created_time`。

规则：

1. 运行时只读 `prod` 状态的 Agent Spec 与 Prompt；`draft/eval/shadow` 不得服务正式作业；
2. 作业快照记录 `agent_version / prompt_version / prompt_hash`；
3. Prompt 变更必须附评测报告；完整审批/状态机为设计预留；
4. Replay 只读 trace 与版本快照，不重新解析 Prompt。

### 7.11 图执行与状态边界（LangGraph）

- **使用范围**：单行一次图执行，节点固定为 `BLOCK/DECIDE/PLAN/EXPAND/EMIT`；条件边只处理终止与重入，不跨行、不跨作业共享图状态。
- **不用 checkpointer**：状态真源是 `verify_trace`，行结束即释放；不引入第二套图快照，避免 trace 与内存状态双写不一致。
- **不用 interrupt/HITL**：本期人工介入只在行级改判/回滚，不阻断图执行；复核队列为设计预留，接入时再评估 interrupt。
- **不用 subgraph/多图**：工具调用是节点内 action，不为单个工具建子图；多 Agent 协作不在本期。
- **失败恢复**：行级事务 + 幂等键（`row_id + run_mode`）；进程重启按已完成行跳过，不依赖图快照恢复。
- **升级边界**：若后续做多轮或人工中断，再引入 checkpointer/interrupt，并同步 trace schema 与评测；不得静默改变 replay 语义。

---

## 8. 记忆

| 层 | 存储 | 写入 | 读取 | 回放 |
|---|---|---|---|---|
| 工作记忆 | 环内状态 | 自动 | 每步 | trace 重放 |
| 情节记忆 | `verify_alias` | 人工确认/审批 | BLOCK/PLAN | trace 快照 |
| 语义记忆 | `verify_embedding` | 离线/审批 | 语义召回 | trace 快照 |

规则：

- 只产候选，`source=memory`，最高 MULTI；
- 禁止模型自动写；
- 别名必须有来源、置信度、TTL、状态；
- 错误别名可撤销；冲突按 LEI/辖区；
- 作业记录记忆版本；replay 不重新检索。

---

## 9. RAG

### 9.1 入库

- 源：GLEIF 规范名、别名、翻译名；首期不接第二实时数据源；
- 实体级一条记录，不做文本 chunk；
- embedding 默认 `text-embedding-3-small`（1536 维），私有化可换 `bge-m3`（1024 维）；模型名与维度随 `embedding_version/index_version` 固定，换模型必须重建索引；离线预计算；
- 写入 `verify_embedding`，带 `index_version`、`model_version`、`source`；
- 实体 RAG 不做文本 chunk；文档级切块与问答见 §9.5。

### 9.2 索引

- pgvector `vector(1536)`（默认）；换 1024 维模型时新建独立索引版本，不与旧索引混查；
- HNSW：`m=16`、`ef_construction=64`、`ef_search=40`；数据量 <10 万也可用 IVFFlat `lists=100`，按索引版本二选一，不混用；
- 按 `country/status` 过滤；
- 全量重建 + 增量别名更新；
- 版本化：`index_version`；支持回滚；
- 扩展缺失/索引失败：回退词法 + 告警。

### 9.3 检索

1. 词法召回先执行；
2. 语义 Top-K（默认 5）+ `country/status` 过滤；
3. RRF 融合（`k=60`）词法与向量结果，再按名称/辖区/来源规则重排；独立 rerank 模型为可选增强，默认关闭；
4. 去重后标 `source=semantic`；
5. 合并进 BLOCK，按 §7.8 最高 MULTI。
6. L3 跨语言：依赖多语言 embedding（见 §9.1），默认不做机器翻译；L3 评测不达标时按 `recall` 归因，查询改写/翻译作为改动登记，不进入默认路径。

### 9.4 问答

`POST /verify/job/{id}/qa`：

```jsonc
{
  "answer": "……",
  "citations": [
    { "type": "rule", "id": "FR-AGT-03", "field": "candidate_source" },
    { "type": "row", "id": "123", "field": "reason_code" },
    { "type": "doc", "id": "doc-01#chunk-3", "field": "page" }
  ],
  "hit": true
}
```

规则：知识源为规则条款 + 当前作业 trace 摘要 + 文档切块（开启时）；必须带引用；无引用返回 `hit=false`；只读；viewer 可用；不写 trace、不改判定。

### 9.5 文档 RAG 旁路

```text
入库：真实文档（PDF/Word/Markdown）→ 校验和/版本 → 解析 → 结构优先切块 → 去重
      → embedding（同 §9.1 模型/维度）→ verify_doc_chunk（独立 index_version）
检索：query → 向量/词法混合召回 → RRF 融合（可选 rerank）→ Top-K
问答：检索结果 + 规则条款 → 回答 + 引用（doc_id/chunk_id/页码/摘要）
```

约束：

- 默认关闭；关闭时零嵌入、零查询、零召回；
- 不参与 `BLOCK/DECIDE`，不得产生任何 AUTO；
- 不做 OCR 与父子块，首期只支持文本型文档；
- 切块优先按标题/段落边界，超长再按 800 字符/100 重叠切；表格按行转文本；
- 索引重建期间旧索引可查，切换原子；失败回退“未命中”；
- 文档与切块带来源、版本、校验和；无来源文档不得入库；
- 问答不写 trace、不改判定；引用可定位到文档片段。

---

## 10. Model Gateway

接口：`complete(messages, tools, budget, auth) -> {content, tool_calls, usage, model_version, provider_request_id, fallback}`。

| 能力 | 要求 |
|---|---|
| 超时 | 连接 10s、总 60s；行级预算优先 |
| 重试 | 429/5xx 最多 1 次；指数退避 |
| 熔断 | 连续失败打开；半开探测 |
| 限流/配额 | 按作业/数据域；超限排队或降级 |
| 路由 | 主模型 → 备模型（备模型可选）；未配置备模型时直接降级；记录路由与降级原因 |
| 成本 | 按 token/模型单价计算；归因到作业/行；与供应商 usage 对账 |
| 版本 | 模型版本 pin；请求日志记录 |

失败处理：主备均失败 → `MODEL_UNAVAILABLE`，不抛 5xx 给前端。

---

## 11. Tool Gateway

接口：`invoke(tool, args, auth, budget) -> observation`。

| 能力 | 要求 |
|---|---|
| 白名单 | 仅白名单工具（5 个基础 + 1 个可选语义）；非白名单不执行 |
| schema | 参数类型/长度/枚举校验 |
| 权限 | `module_verify:tool:<name>` |
| 超时 | 默认 5s |
| 重试 | 只读工具最多 1 次 |
| 幂等 | 相同 `(tool,args)` 去重 |
| 裁剪 | 结果上限 50 条；摘要回灌 |
| 审计 | 参数摘要、耗时、结果状态、trace_id、tool_version |

**Tool Registry（轻量）** 字段：

| 字段 | 说明 |
|---|---|
| `tool_id / name / version` | 工具标识与版本 |
| `description` | 给模型的用途说明 |
| `input_schema / output_schema` | 参数与返回契约 |
| `permission` | `module_verify:tool:<name>` |
| `timeout_ms` | 默认 5s |
| `status` | `active / deprecated` |
| `replaced_by` | 弃用后的替代工具 |
| `eval_report_ref` | 工具变更的评测报告 |

规则：只有 `active` 可被模型调用；工具 schema 变更必须附评测报告；作业快照记录工具版本；生产环境不做动态工具发现。

MCP 服务端复用同一 Tool Gateway 与工具契约，不复制业务逻辑；MCP 只暴露 `search_entity / lookup_lei / lookup_jurisdiction`，不暴露写入与判定工具。

---

## 12. 人机协同

- 本期：`MULTI/UNABLE` 可人工改判/回滚；改判必填原因，写 `verify_decision`；审计留痕；
- 改判原因可进评测集；改判自动生成 badcase 候选（`source=override`）；进记忆需审批；
- 复核队列、领取、分派、超时、升级、双控、外部审批为设计预留；
- 设计预留项不暴露菜单/接口；
- 后续阶段：`ApprovalGateway` 适配外部审批，不自建 BPM。

---

## 13. 可观测

### 13.1 Trace

字段：`trace_id / job_id / row_id / step_no / phase / tool / tool_version / model_version / elapsed_ms / tokens / error_code / termination_reason`。

### 13.2 Metrics

成功率、P50/P95、token/行、成本、工具错误率、降级率、行级重试率/重试成功率、复核率、记忆命中率、RAG/文档 RAG 命中率、计划步数、badcase 归因覆盖率、迭代回归通过率、MCP 调用成功率/拒绝率。

### 13.3 轨迹指标

| 指标 | 定义 | 数据来源 |
|---|---|---|
| `tool_selection_accuracy` | 与金标期望工具一致的比例 | trace + 评测标注 |
| `tool_arg_accuracy` | 工具参数与金标一致的比例 | trace + 评测标注 |
| `steps_per_success` | 成功行平均步数 | trace |
| `unnecessary_call_rate` | 无新增候选/无决策影响的调用占比 | trace |
| `loop_rate` | 触发 `AGENT_LOOP_DETECTED` 的行占比 | trace |
| `termination_distribution` | 各终止原因分布 | trace |

### 13.4 告警与 SLO

设计预留，本期不实现。基础健康检查、错误日志、错误码仍必须符合工程规范。

### 13.5 缓存策略（Redis）

| 项 | 规则 |
|---|---|
| 用途 | 会话/令牌（底座）、限流计数、SSE 连接辅助、热点只读缓存（版本快照、规则条款、工具 schema、文档元数据） |
| 不缓存 | 行结果判定、trace、模型输出作为判定依据；避免缓存导致 replay 不可复算 |
| Key | `verify:{env}:{domain}:{id}:{version}`，版本入 key；禁止无版本 key |
| TTL | 版本/规则/工具 schema 300s；文档元数据 60s；限流计数按窗口；会话走底座 |
| 失效 | 版本发布/配置变更主动删 `verify:{env}:meta:*`；索引切换后删旧 `index_version` key；不靠全库 SCAN |
| 降级 | Redis 不可用时只读缓存 miss 回源数据库；限流降级为进程内计数；不阻断主链路 |
| 一致性 | 只缓存只读数据；写路径先写库再删 key；不使用通配删除做业务失效 |

### 13.6 遥测契约

| 指标 | 类型 | 单位 | 标签 |
|---|---|---|---|
| `verify_job_total` | counter | 次 | `status` |
| `verify_job_duration_ms` | histogram | ms | `status` |
| `verify_row_total` | counter | 次 | `verdict`、`reason_code` |
| `verify_row_retry_total` | counter | 次 | `reason_code`、`attempt_no` |
| `verify_model_tokens_total` | counter | token | `model_version` |
| `verify_cost_total` | counter | 元 | `model_version` |
| `verify_sse_lag_ms` | gauge | ms | `event_type` |

- trace span 字段：`trace_id / span_id / parent_span_id / name / status / attributes(job_id,row_id,attempt_no,tool)`；
- 日志字段：`level / ts / trace_id / job_id / row_id / attempt_no / event / error_code`；密钥与 PII 脱敏；
- 指标/日志/trace 统一带 `trace_id`，可通过 `job_id` 串联。

---

## 14. 评测

### 14.1 数据清单

`verify_dataset` 必填：`dataset_id / source / version / snapshot_path / checksum / record_count / truth_source / labeler / reviewer / license / status / created_time`。

规则：

- 主集真实数据；合成数据单独标记，不混入主集；
- 数据清单可回指 GLEIF 快照与人工别名来源；
- 作业/行/评测报告必须引用 `dataset_id/dataset_version`；
- 缺失数据版本 → `DATA_VERSION_MISSING`。

### 14.2 离线评测

- 数据集：L1 原名、L2 变形、L3 跨语言/词序、注入集、对抗集；
- 指标：准确率、召回率、错配率、UNABLE 率、P95、token/行、成本；
- 版本固定：agent/prompt/model/tool/rule/index/embedding/data/dataset；
- 报告落 `eval/reports/<version>.json`。

### 14.3 轨迹评测

- 从 trace 提取工具选择、参数、步数、无效调用、循环、终止原因；
- 与金标标注比对，按 L1/L2/L3 分组；
- 报告不得用人工估算替代 trace 数据。

### 14.4 消融实验

- 配置：lexical-only / +model / +semantic / +memory；
- 同一数据集、同一数据版本、同一评测集；
- 输出质量、P95、token/行、成本/行；
- 结论必须可复跑。

### 14.5 失败注入

- 模型 429/超时、工具错误、索引不可用、trace 写失败；
- 验证降级码、错误率、接口不 5xx；
- 报告留痕。

### 14.6 回归门禁

- 错配率不得上升；
- 召回率不得低于基线；
- 成本/时延不得超阈值；
- 不达标阻断发布。

### 14.7 红队

提示注入、工具滥用、越权 verdict、数据外泄、记忆污染、索引投毒。

### 14.8 RAG 与记忆评测指标

| 指标 | 定义 | 目标 |
|---|---|---|
| `recall@k` | 正确实体出现在 Top-K 的比例 | 按评测集基线，不得下降 |
| `MRR` | 正确实体排名倒数的均值 | 按基线，不得下降 |
| `citation_hit_rate` | 回答引用能定位到正确规则/行的比例 | 越高越好；无引用即未命中 |
| `no_citation_rate` | 无有效引用仍给出答案的比例 | 0 |
| `memory_hit_rate` | 记忆命中行占比 | 按基线，仅作观察 |
| `memory_precision` | 记忆命中候选中正确的比例 | 不得低于规则基线 |
| `revocation_latency` | 撤销记忆到不再命中的时间 | 下一次检索生效 |
| `pollution_rate` | 未审批/错误记忆写入比例 | 0 |
| `semantic_latency_p95` | 语义召回额外 P95 | ≤500ms |

规则：RAG 与记忆指标均纳入评测；语义召回关闭时相关指标记 0 调用，不参与分母。首期目标：文档集 `recall@5 ≥0.80`、`citation_hit_rate ≥0.90`、`no_citation_rate = 0`；未达标不阻断主链路，但报告必须标注。

### 14.9 效果迭代闭环

**badcase 采集**：

- 来源：`eval / override / unable / low_score`；
- 必填：`source / job_id / row_id / trace_id / expected / actual / created_time`；
- 人工改判自动写入一条 `source=override` 的 badcase 候选，状态 `open`。

**归因**：

- 闭集：`data / recall / tool / prompt / rule / threshold / model`；
- 归因可人工修正，修正留审计；未归因 badcase 不得进入改动登记。

**改动登记与回归**：

```jsonc
{
  "change_id": "chg-20261202-01",
  "change_type": "prompt",
  "change_scope": { "prompt_version": "p7" },
  "badcase_ids": ["bc-001", "bc-007"],
  "expected_impact": "L3 跨语言召回提升",
  "owner_id": 12,
  "baseline_versions": { "prompt_version": "p6", "rule_version": "r1" },
  "candidate_versions": { "prompt_version": "p7", "rule_version": "r1" },
  "status": "draft"
}
```

- 回归必须同集、固定种子、使用留出集；
- 门禁同 §14.6：错配 0、召回降 ≤2pp、成本/P95 升 ≤10%；
- 未通过 → `failed`，不得进入正式作业快照；通过 → `passed`，人工确认后 `active`。

**迭代报告**：

字段：`report_id / iteration_id / attribution_stats / change_list / regression / comparison / conclusion / report_path`。

- `comparison` 至少含改动前后：准确率、召回、错配、UNABLE 率、P95、token/行、成本/行；
- 报告绑定前后版本快照与数据集版本；
- 一键复跑命令与评测命令一致，结论必须来自真实数据。

**模型/Prompt A/B**：

- 离线 A/B：同数据集、同数据版本、固定种子，按 `experiment_id` 同时跑 baseline/candidate；
- 在线 A/B：作业级稳定分流，`hash(job_id + experiment_id) % 100` 落入 variant；同一作业不混用版本；
- 记录 `experiment_id / variant / assignment_key / sample_size`；复用 `verify_iteration` 的实验字段，不单独建表；
- 门禁同 §14.6；样本量不足或错配 >0 不给结论；
- A/B 结果进迭代报告，不改变判定权。

### 14.10 文档 RAG 与 MCP 评测

| 项 | 指标/判据 | 要求 |
|---|---|---|
| 文档召回 | `recall@k`、`MRR` | 不低于基线；首期目标 recall@5 ≥0.80；关闭时不参与分母 |
| 引用 | `citation_hit_rate`、`no_citation_rate` | citation_hit_rate ≥0.90；no_citation_rate=0；无有效引用必须返回未命中 |
| 隔离 | 文档 RAG 开/关 | 判定结果完全一致；AUTO 数不增加 |
| 索引 | 重建/回滚 | 重建期间旧索引可查；切换原子 |
| MCP 契约 | `tools/list`、`tools/call` | schema 与内部契约一致；版本不兼容返回明确错误 |
| MCP 安全 | 鉴权/限流/越权 | 无 token 401；越权 403；超限 429 |
| MCP 隔离 | 服务不可用 | 主链路作业不受影响 |

### 14.11 评测协议

- **样本量**：L1/L2/L3 各 ≥100；注入集 ≥100；对抗集 ≥50；主集真实数据；
- **置信区间**：比例指标给 95% Wilson 区间；前后对比必须说明区间是否重叠，不重叠才可下结论；
- **固定版本**：数据/索引/规则/模型/prompt/tool 版本与随机种子全部固定；
- **LLM-as-judge**：仅作辅助指标，需与 ≥50 条人工标注校准并报告一致率；不得替代人工真值；
- **可复现**：报告记录数据校验和、版本快照、运行命令 hash；
- **结论门槛**：样本不足、错配 >0 或区间重叠时不给“提升/下降”结论。

---

## 15. SSE 事件契约

| 事件 | 触发 | payload |
|---|---|---|
| `job.started` | 作业开始 | job_id, status |
| `stage.entered/left` | 阶段切换 | stage, at |
| `expand.called` | 进入 EXPAND | row_id, iteration |
| `plan.created` | 计划生成 | row_id, steps |
| `agent.step` | 每步 | row_id, attempt_no, step_no, tool, status |
| `agent.tool_call` | 工具完成 | row_id, attempt_no, step_no, tool, tool_version, elapsed_ms, ok |
| `agent.loop_terminated` | 环终止 | row_id, attempt_no, step_no, reason_code |
| `row.retry_scheduled` | 行重试排期 | row_id, attempt_no, reason_code, next_retry_at |
| `row.decided` | 行完成 | row_id, row_no, verdict, reason_code, attempt_no |
| `job.degraded` | 降级 | job_id, reason_code, count |
| `metrics.updated` | 计量 | job_id, model_calls, tool_calls, embedding_calls, total_tokens, cost |
| `iteration.regression.started` | 回归开始 | change_id, dataset_version |
| `iteration.regression.finished` | 回归结束 | change_id, passed, metrics |
| `doc.index.started` | 文档索引开始 | doc_id, index_version |
| `doc.index.finished` | 文档索引结束 | doc_id, status, chunk_count |
| `job.finished` | 终态 | job_id, status, elapsed_ms |

顺序：`job.started → stage.entered(DECIDE) → plan/expand/agent.* →（可选）row.retry_scheduled → row.decided → stage.left(DECIDE) → stage.entered(EMIT) → stage.left(EMIT) → job.finished`；终态事件提交后发送；前端按 `job_id` 过滤；完整率 100%。

契约：

- 每个事件带 `event_id`（按 job 单调递增）、`event_type`、`schema_version`、`job_id`、`row_id?`、`attempt_no?`；
- 同一行事件按 `step_no` 有序，跨行不保证全局有序；
- 断线重连带 `Last-Event-ID`，服务端补发窗口内事件；超出窗口返回 `RESUME_EXPIRED`，前端全量刷新；
- 客户端按 `(job_id,row_id,attempt_no,event_type,step_no)` 去重；
- 事件 schema 变更必须升 `schema_version`，旧版本至少保留一个迭代周期。

---

## 16. 前端页面与组件（对齐 SKILL.md §4）

| 页面 | 优先级 | 落地里程碑 | 组件 | 关键约束 |
|---|---|---|---|---|
| 名单核验（目录） | — | M1（已建） | 菜单分组 | 分组入口 |
| 作业列表 `views/module_verify/list` | P0 | M3 | 上传、状态/进度、筛选 | 空态/加载态；三档/原因码筛选写 URL |
| 作业详情 `views/module_verify/job/detail` | P0 | M4 | JobTimeline、MetricsCards、RowTable、OverrideDialog | SSE 断流提示；展示数据/数据集/规则/模型/prompt 版本；取消/重跑/导出 |
| Trace 抽屉 | P0 | M4 | TraceDrawer | 只读；按 attempt 分组展示 attempt_no/step/phase/tool/tool_version/tokens/termination_reason/retry_reason |
| 配置与版本（面板） | P0/P1 | M4/M5 | VersionPanel、EvalReportPanel | 不暴露密钥；按权限显示回滚入口 |
| 评测报告页 | P1 | M5 | EvalReportPanel | 数据集版本、L1/L2/L3 指标、消融、失败注入、成本/P95；可导出 |
| 迭代工作台 `views/module_verify/iteration` | P1 | M5 | BadcaseTable、AttributionDialog、ChangeForm、RegressionPanel、IterationReport | badcase 筛选/归因、改动登记、回归触发、前后对比；报告只读可导出 |
| 知识文档页 `views/module_verify/doc` | P2 | M6 | DocTable、DocUpload、IndexStatus | 上传/列表/解析状态/重建；默认关闭 |
| 问一问抽屉 | P2 | M6 | QaDrawer | 单次只读问答 + 引用；无引用显示未命中；默认关闭；viewer 可用 |
| 演示入口 | P1 | M7 | DemoBanner、DemoEntry | 仅 demo 开启时显示；只读账号；3 次点击进入样例作业 |
| 复核队列 | 设计预留 | — | ReviewTable、ClaimDialog | 不实现、不暴露 |
| Shadow | 设计预留 | — | ShadowReport | 不实现、不暴露 |

### 16.1 菜单与页面落地规则

菜单只暴露已实现页面；未实现页面不建菜单、不建路由。

规则：

- 不提前创建未实现页面的菜单；每个里程碑落地后通过 Alembic 幂等迁移新增菜单与按钮权限；
- 作业详情使用隐藏路由，不作为侧栏菜单；`route_name` 仍需注册，并与 `defineOptions({ name })` 一致；
- 复核队列、Shadow 为设计预留，不建菜单、不建路由、不暴露入口；
- 菜单可见性：超管可见新增菜单；普通角色需在角色管理绑定 `module_verify:job:query` 等权限；
- 页面复用底座表格/弹窗/导入导出/SSE 组件；不复制 chat 页面组件，chat 组件绑定 Agno session/message，verify 使用表格、抽屉、时间线交互。

**脚手架复用要求**：

- 列表/队列：`useTable`、`useTableColumns`、`FaTable`、`FaSearchBar`、`FaTableHeaderLeft`；
- 导入/导出：`useImportExport`、`FaImportDialog`、`FaExportDialog`；
- 表单/弹窗：`useCrudDialog`、`useCrudForm`、`FaDialog`；
- 权限：`v-hasPerm`；
- SSE：复用 `utils/sse` 与底座连接管理；
- i18n：文案统一 `$t('key')`，词条同时写入 `locales/langs/zh.json` 与 `en.json`；
- 页面缓存：`defineOptions({ name })` 必须与菜单 `route_name` 一致；含 SSE 的页面实现 `onActivated/onDeactivated`，停用时断开连接；
- UI：遵循 `docs/DESIGN-SPEC.md`（布局、表格、空态、弹窗、颜色语义、可访问性）。

前端统一使用 `v-hasPerm` 控制按钮显隐；错误态至少覆盖 403/404/429/超时/降级/SSE 断流。

---

## 17. 演示种子与只读账号

**入口**：`GET /verify/demo` 返回 `{ enabled, seed_version, job_id, eval_report_id, iteration_report_id, doc_qa_enabled, mcp_enabled }`；`enabled=false` 时前端不渲染入口。

**种子**：

- CLI：`uv run python -m app.plugin.module_verify.demo seed --version=<seed_version>`；幂等，重复执行只更新 `verify_demo_seed` 指向；
- 数据必须来自一次真实运行：作业/行/trace/评测报告/迭代报告均带版本快照，禁止伪造；
- 样例作业至少覆盖 `AUTO / MULTI / UNABLE` 各 ≥1 行；
- demo 实例单独开启 `verify.doc_rag.enabled` 与 `verify.mcp.enabled`，仅演示账号可访问；生产固定关闭；
- 演示路径第 5 条为文档 RAG 问答（带 doc/chunk/页码引用）与 MCP `tools/list`；不写 trace、不参与判定；
- 演示环境使用独立数据库/实例，不与真实业务数据混库；
- `verify.demo.enabled=false` 时不建种子、不建账号、不暴露入口。

**只读账号**：

- 用户名取 `verify.demo.account_username`；密码只从环境变量 `VERIFY_DEMO_PASSWORD` 读取；
- 角色 `viewer`；不得改判、导出、配置；只能访问演示实例；
- 首次启动时幂等创建；密码不写入代码、种子文件或日志。

**重跑**：

- `POST /verify/job/{id}/run`，`run_mode=demo_rerun`；
- 最多 `verify.demo.rerun_max_rows`（默认 10）行，超出拒绝；
- 真实模型调用，真实 token/成本/P95，受 `verify.demo.rerun_budget` 限制；
- 重跑生成新 job + 新 trace，不覆盖预置样例；原样例保留用于对比；
- 按用户/IP 限流：单用户同时 1 个重跑，每日次数取 `verify.demo.rerun_per_user_per_day`（默认 3）；超限 429；不影响只读样例。

**失败态**：

- `verify.demo.fail_mode`：`none / model_unavailable / rate_limited / sse_drop`；
- 仅在演示环境生效，生产固定 `none`；
- 前端按错误类型展示统一提示，不返回 5xx 或白屏。

**隐藏与诚实**：

- P2 未实现入口不渲染；空态写“本期未实现”；
- 演示入口只在 `enabled=true` 且当前账号为演示账号时显示“面试官样例”标记。

---

## 18. 配置

| Key | 默认 | 说明 |
|---|---|---|
| `verify.agent.max_steps` | 6 | 环内步数 |
| `verify.agent.row_timeout_ms` | 20000 | 单行超时 |
| `verify.agent.token_budget` | 4000 | 单行 token |
| `verify.agent.max_tool_calls` | 12 | 单行工具调用 |
| `verify.agent.max_attempts` | 2 | 行级总尝试次数（含首次） |
| `verify.agent.retry_backoff_ms` | 1000 | 首次重试退避 |
| `verify.agent.retry_backoff_factor` | 2.0 | 退避倍数 |
| `verify.agent.retry_jitter` | true | 退避抖动 |
| `verify.agent.retryable_reason_codes` | `MODEL_UNAVAILABLE,TOOL_TIMEOUT,TOOL_ERROR` | 可重试原因码 |
| `verify.job.auto_retry_enabled` | true | 作业级基础设施失败自动恢复 |
| `verify.job.max_auto_retries` | 2 | 作业级自动恢复次数上限 |
| `verify.job.retry_backoff_ms` | 5000 | 作业级恢复退避 |
| `verify.executor.row_concurrency` | 4 | 单作业行级并发（容量目标） |
| `verify.agent.max_expand_rounds` | 1 | 外层重入 |
| `verify.agent.mock_enabled` | false | 仅测试允许；生产禁用 |
| `verify.plan.enabled` | false | 受控规划 |
| `verify.plan.max_steps` | 3 | 计划步数 |
| `verify.rag.enabled` | false | 语义召回 |
| `verify.rag.top_k` | 5 | 语义候选数 |
| `verify.rag.min_score` | 0.55 | 阈值，首轮校准 |
| `verify.rag.embedding_model` | `text-embedding-3-small` | 模型名；换模型必须换索引版本 |
| `verify.rag.embedding_dim` | 1536 | 维度；与索引列一致 |
| `verify.rag.index_type` | hnsw | hnsw / ivfflat |
| `verify.rag.hnsw_m` | 16 | HNSW 连接数 |
| `verify.rag.hnsw_ef_construction` | 64 | 建索引候选数 |
| `verify.rag.hnsw_ef_search` | 40 | 查询候选数 |
| `verify.rag.fusion` | rrf | rrf / weighted |
| `verify.rag.rrf_k` | 60 | RRF 常数 |
| `verify.rag.rerank_enabled` | false | 独立 rerank 模型可选 |
| `verify.rag.index_version` | 快照值 | 索引版本 |
| `verify.data.snapshot_required` | true | 作业必须绑定数据快照 |
| `verify.eval.ablation_enabled` | true | 消融实验 |
| `verify.eval.failure_injection_enabled` | true | 失败注入 |
| `verify.memory.alias_ttl_days` | 180 | 别名 TTL |
| `verify.gateway.max_retries` | 1 | 模型/工具重试 |
| `verify.gateway.cost_budget_per_row` | 可配 | 单行预算 |
| `verify.eval.gate_enabled` | true | 回归门禁 |
| `verify.eval.ab_enabled` | true | 模型/Prompt A/B |
| `verify.iteration.enabled` | true | 效果迭代闭环 |
| `verify.iteration.holdout_required` | true | 回归必须使用留出集 |
| `verify.iteration.gate_enabled` | true | 迭代门禁，复用评测阈值 |
| `verify.iteration.regression_dataset` | 快照值 | 回归数据集版本 |
| `verify.doc_rag.enabled` | false | 文档 RAG 旁路，默认关闭；demo 实例可开 |
| `verify.doc_rag.chunk_size` | 800 | 切块字符数 |
| `verify.doc_rag.chunk_overlap` | 100 | 切块重叠 |
| `verify.doc_rag.top_k` | 5 | 文档召回数 |
| `verify.mcp.enabled` | false | MCP 只读工具服务端；demo 实例可开 |
| `verify.mcp.rate_limit_per_min` | 可配 | 按调用方限流 |
| `verify.mcp.token_ttl_min` | 可配 | 服务账号 token 有效期 |
| `verify.demo.enabled` | false | 演示入口与种子总开关 |
| `verify.demo.seed_version` | 固定值 | 演示种子版本 |
| `verify.demo.account_username` | demo_viewer | 只读演示账号 |
| `verify.demo.rerun_max_rows` | 10 | 演示重跑行数上限 |
| `verify.demo.rerun_budget` | 可配 | 单次重跑成本上限 |
| `verify.demo.rerun_per_user_concurrency` | 1 | 单用户同时重跑数 |
| `verify.demo.rerun_per_user_per_day` | 3 | 单用户每日重跑次数 |
| `verify.demo.fail_mode` | none | 失败态演示开关，生产固定 none |
| `verify.sse.replay_window_events` | 1000 | 断线补发窗口（条） |

生效：`backend/env/.env` 环境变量 > 插件配置（`app/plugin/module_verify/config.py`）> `app/config/setting.py` 默认值；作业启动时快照；下一作业生效。

RAG 默认参数（embedding/索引/RRF/切块）为首期初始值，必须用评测集校准后登记到评测报告；未校准前不得在对外材料中声称调优结果。

---

## 19. 安全与威胁模型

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

## 20. 测试与验证（对齐 SKILL.md §11）

- 新增接口至少覆盖成功/参数校验/未登录或无权限三路径；
- 用例设计覆盖等价类、边界值、输入域、正交组合、接口、UI 六类；
- 测试数据使用 `e2e_` 前缀，测试后清理；不写真实密码/密钥；
- 后端验证：`uv run pytest`、`uv run ruff check .`；
- 前端验证：`pnpm ts:check`、`pnpm lint`、`pnpm test`、`pnpm build`；
- 集成测试使用 PostgreSQL 16 + pgvector；SQLite 单测向量用例使用替身或跳过；
- 主链路与评测使用真实模型/嵌入；mock 仅限单测；
- 详细用例与覆盖矩阵见 [TEST.md](./TEST.md)。

---

## 21. 编码与提交规范

- 工程约定以仓库根 `SKILL.md` 为准（§3 后端、§4 前端、§11 测试、§12 时间契约）；
- 业务异常统一 `CustomException`；外部失败降级并记录；日志使用 loguru `{}` 占位符；
- 不修改底座路由、认证、RBAC、菜单、调度、`modules/ai`；
- 只新增 `backend/app/plugin/module_verify/**` 与必要的前端 `views/module_verify/**`、`api/module_verify/**`；
- 迁移走 Alembic；表前缀 `verify_`；权限点 `module_verify:*`；
- 菜单、按钮权限与角色绑定通过幂等 Alembic 迁移写入 `sys_menu`，不得只改 `backend/sql/*.json`；
- 新增依赖按仓库规范登记：通用依赖写 `backend/requirements/base.txt`，数据库驱动写 `backend/requirements/db/*.txt`，并同步 `backend/pyproject.toml` 与 `uv.lock`；
- Docker/Compose、镜像、Nginx、`deploy.sh` 在功能开发完成后统一落地，开发期不修改；
- 设计预留功能本期不实现、不暴露；不允许空实现、假接口、TODO、静默返回或假数据；
- 文档与实现变更必须同步 SRS/HLD/LLD/TEST/PLAN，避免数据漂移。
