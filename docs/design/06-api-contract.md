# 06 接口与统一契约

> 来源：HLD §6.8；LLD §2、§3、§5、§18。
> 上位：[architecture.md](../architecture.md)｜相关：[01-domain-model.md](./01-domain-model.md)、[02-job-lifecycle.md](./02-job-lifecycle.md)｜索引：[README.md](./README.md)

---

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

---

## 2. 统一契约

### 2.1 响应信封

```json
{ "code": 0, "msg": "成功", "data": {}, "status_code": 200, "success": true }
```

- `code` 是业务码，成功默认取 `RET.OK.code=0`；`status_code` 才是 HTTP 状态码。
- 前端 `ResultEnum.SUCCESS=0`，与后端默认成功码一致。
- `msg` 可由控制器覆盖（如探针返回 `探针正常`），默认值为 `RET.OK.msg="成功"`。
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

---

## 5. 接口清单

### 5.1 本期接口

> **接口唯一真源**：OpenAPI 由 Pydantic `response_model` 在 `create_app()` 时自动生成，运行时地址为 `settings.ROOT_PATH + /openapi.json`（默认 `/api/v1/openapi.json`）；本表只做索引，不手写 YAML。
>
> - 新增/修改接口先改 `schema.py` 与 `response_model`，再同步本表与前端 `api/module_verify/`；
> - 需要评审或归档时导出快照到临时目录（勿提交仓库）：
>
> ```powershell
> cd backend
> $env:ENVIRONMENT = "dev"
> uv run --no-sync python -c "import json; from app import create_app; print(json.dumps(create_app().openapi(), ensure_ascii=False, indent=2))" > "$env:TEMP\openapi.json"
> ```
>
> 验收判据：导出结果包含本次涉及的 `/verify/...` 路径与 `ResponseSchema` 信封；未实现的接口在实现后才出现。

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
