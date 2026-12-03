# 实施计划（PLAN）

| 项 | 内容 |
|---|---|
| 文档编号 | AGP-PLAN-001 |
| 版本 | v6.5 |
| 状态 | 当前进度与里程碑 |
| 日期 | 2026-12-02 |
| 关联 | [requirements](./requirements.md)、[architecture](./architecture.md)、[design](./design/README.md)、[decisions](./decisions/README.md)、[TESTING](./engineering/TESTING.md) |

> v6.5：对齐验收命令，澄清 M5/M7 接口数量与崩溃恢复契约；里程碑状态不变。
> v6.4：补齐 `verify_job` 的版本/计量快照字段并应用迁移；M2 描述更新。
> v6.3：按用户要求卸载 `.venv` 中的 LangGraph 与孤儿依赖，保留 pgvector；依赖文件保持 HEAD。
> v6.2：按用户要求回退依赖文件改动；LangGraph/pgvector 仅保留在 `.venv`，项目依赖登记待确认。
> v6.1：记录 LangGraph/pgvector 依赖与远程 vector 扩展已就绪；里程碑状态不变。
> v6.0：按 P0/P1/P2 重构里程碑，补齐当前进度、L2 前置确认与回滚点。
> 本文只写范围、顺序、门禁与回滚；需求与契约见 requirements/design，用例见 TESTING。
> 本文件是优先级、里程碑与质量门禁的唯一真源，不新增第二份计划。

---

## 1. 优先级与范围

按 [design/06-api-contract.md](./design/06-api-contract.md) 的 32 个业务接口（不含 M1 探针）分三级交付：

| 级别 | 目标 | 后端接口 | 前端 | 数据表 |
|---|---|---|---:|---:|
| P0 核心闭环 | 导入 → 词法/Agent 判定 → trace → 改判/回滚 → 导出 | 12 | 2 页面 + 2 组件 | 5 |
| P1 评测与迭代 | 真实评测、badcase 归因、回归对比、配置与版本、演示 | 14 | 3 页面 + 1 组件 | 5 |
| P2 只读旁路 | 实体/文档 RAG、问一问、MCP 只读工具（默认关闭） | 6 | 1 页面 + 1 组件 | 5 |
| 合计 | 本期目标范围 | 32 | 6 页面 + 4 组件 | 15 |

设计预留（不实现、不暴露）：复核队列 3 个接口、Shadow 2 个接口、2 个页面、2 张表。

P0 接口（12）：`POST /job`、`GET /job`、`GET /job/{id}`、`POST /job/{id}/run`、`POST /job/{id}/cancel`、`GET /job/{id}/events`、`GET /row`、`GET /row/{id}/trace`、`POST /row/{id}/override`、`POST /row/{id}/rollback`、`GET /job/{id}/export`、`GET /job/{id}/metrics`。

P1 接口（14）：`GET /meta/versions`、`GET /meta/datasets`、`POST /eval/run`、`GET /eval/report`、`GET /eval/report/{id}/export`、`GET /iteration/badcase`、`POST /iteration/badcase/{id}/attribute`、`POST /iteration/change`、`POST /iteration/change/{id}/regress`、`GET /iteration/report`、`GET /iteration/report/{id}`、`GET /iteration/report/{id}/export`、`PUT /config`、`GET /demo`。

P2 接口（6）：`POST /doc`、`GET /doc`、`POST /doc/qa`、`POST /doc/{id}/reindex`、`POST /job/{id}/qa`、`POST /mcp`。

> 全量路径前缀均为 `/verify`，对外 `/api/v1/verify`；权限点见 requirements §3。

---

## 2. 当前进度

| 里程碑 | 状态 | 说明 |
|---|---|---|
| M1 基础接入 | 已完成 | 插件发现、`GET /verify/ping`、权限码、菜单迁移、前端占位页 |
| M2 核心数据模型 | 已完成（核心 4 表 + job 快照字段） | `verify_job/row/trace/decision` 4 张表 + 迁移；job 的版本与计量字段已补齐；`verify_dataset` 在 M3 补齐 |
| M3 词法基线与作业管理 | 未开始 | P0 |
| M4 Agent 运行时与判定闭环 | 未开始 | P0，需先确认 LangGraph 依赖（L2） |
| M5 评测与效果迭代 | 未开始 | P1 |
| M6 只读旁路 | 未开始 | P2，需先确认 pgvector（L2） |
| M7 演示自证与发布 | 未开始 | P1 |

> requirements/design/TESTING 是目标设计；进度只以本节为准。

---

## 3. 里程碑

### M1 基础接入（已完成）

- **交付**：插件骨架、探针接口、`module_verify:job:query`、菜单幂等迁移、前端占位页。
- **验收**：登录且有权限 200、无权限 403；空库与存量库迁移均可执行。

### M2 核心数据模型（已完成，最小字段集）

- **交付**：`verify_job/verify_row/verify_trace/verify_decision` 4 张表与 Alembic 迁移。
- **验收**：upgrade/downgrade 往返；`ruff check` 通过。

### M3 词法基线与作业管理（P0）

- **目标**：真实数据可导入，不依赖模型与向量即可产出 `AUTO/MULTI/UNABLE`。
- **交付**：
  - `schema.py/crud.py/service.py/config.py`；`adapters/reference_data.py`；`kernel/{normalize,match,decide,reasons}.py`；
  - 新增 `verify_dataset`；job 版本与计量快照字段已在 M2 完成；
  - 4 个接口：`POST /job`、`GET /job`、`GET /job/{id}`、`GET /row`；
  - 前端作业列表页（上传、状态、筛选、分页）。
- **验收**：100 行含脏数据跑通，坏行有原因码；三档结论与依据字段齐全；列表 1000 行 P95 ≤300ms（staging）；`ruff`、`pytest`、前端三命令通过；迁移可升降。
- **回滚**：回退插件文件；已建表保留；新增迁移用 `downgrade -1` 回退。

### M4 Agent 运行时与判定闭环（P0）

- **前置**：LangGraph 依赖确认（L2，见 §5）；未确认不开工。
- **目标**：单行受控环 + 工具网关 + trace/replay + SSE + 改判闭环。
- **交付**：
  - `agent/{graph,nodes,planner,tools,gateway,trace,replay}.py`；5 个只读基础工具；
  - 8 个接口：`run/cancel/events`、`row/{id}/trace`、`override/rollback`、`export/metrics`；
  - 前端作业详情页、Trace 抽屉、改判/回滚弹窗。
- **验收**：终止矩阵与预算生效；注入集 ≥100 条错配 0；replay 零模型/工具/嵌入调用；SSE 顺序与完整率 100%；行级重试与幂等键正确；token/成本为真实值。
- **回滚**：回退 `agent/` 与相关接口；保留表与 trace；不删历史数据。

### M5 评测与效果迭代（P1）

- **目标**：真实评测可复跑，badcase → 归因 → 改动登记 → 回归 → 对比报告闭环。
- **交付**：
  - `eval/`、`iteration.py`；`verify_eval_report/verify_badcase/verify_iteration/verify_iteration_report` 4 张表；
  - 13 个接口（meta、eval、iteration、config）；`GET /demo` 归入 M7，因此 P1 总计为 14 个接口；
  - 配置与版本、评测报告、迭代工作台 3 个页面。
- **验收**：同集同版本固定种子复跑一致；门禁（错配 0、召回降 ≤2pp、成本/P95 升 ≤10%）；回归使用留出集；报告可导出；不编造数据。
- **回滚**：回退文件；新表 `downgrade`；评测/迭代开关关闭。

### M6 只读旁路（P2）

- **前置**：pgvector 依赖与 PostgreSQL `vector` 扩展确认（L2，见 §5）；不可用则保持关闭。
- **目标**：实体/文档 RAG 与 MCP 只读出口，不参与判定、默认关闭。
- **交付**：
  - `verify_alias/verify_embedding/verify_document/verify_doc_chunk/verify_mcp_call` 5 张表；
  - 6 个接口（doc 4、job qa、mcp）；知识文档页 + 问一问抽屉；
  - 配置项默认 `enabled=false`，关闭时零嵌入、零查询。
- **验收**：TEST AC-24/25；开/关判定结果一致且 AUTO 不增加；MCP 无 token 401、越权 403、超限 429；引用可回指；索引故障回退未命中。
- **回滚**：所有开关置 `false`；新表 `downgrade`；前端入口不渲染。

### M7 演示自证与发布（P1）

- **目标**：面试官 3~5 次点击看到判定、trace、评测、成本与错误态。
- **交付**：`GET /verify/demo`、演示种子 CLI、只读演示账号、重跑限行与限流、失败态开关、演示入口、`verify_demo_seed` 表。
- **验收**：TEST AC-26 5/5；样例覆盖 `AUTO/MULTI/UNABLE`；全部来自真实运行；P2 未开启入口不暴露；空态写“本期未实现”。
- **回滚**：`verify.demo.enabled=false`；删除种子不影响业务表。

---

## 4. 质量门禁

| 门禁 | 命令/要求 |
|---|---|
| 后端静态检查 | `uv run ruff check app/plugin/module_verify/`（不加 `--fix`） |
| 后端测试 | `uv run pytest -q` |
| 数据库迁移 | `uv run main.py revision` / `upgrade`，并验证 `downgrade -1` |
| 前端类型 | `pnpm type-check` |
| 前端测试 | `pnpm test` |
| 前端构建 | `pnpm build:prod` |
| 契约一致性 | 接口签名、表结构、原因码、权限点变更先改 design/requirements 再改代码 |
| 发布前 | 执行 TESTING §17 设计预留未暴露校验 |

### 4.1 分阶段效果目标

| 阶段 | 目标口径 | 说明 |
|---|---|---|
| baseline（规则 r1） | L1/L2 准确率 100%，L3 召回 0%，模型成本 0 | 已实测口径，作为对比起点 |
| +model | L3 召回 > 0，错配 0 | 证明模型增量价值，不设虚高目标 |
| +semantic | L3 召回不低于 +model，额外 P95 ≤500ms | 语义只补候选，不直接 AUTO |
| +memory | 复核率下降，污染率 0 | 观察项，不承诺下降幅度 |

> 目标值用于排期与门禁；报告必须写实测数字，禁止用目标值冒充结果。

交付必须附命令与真实输出；未覆盖项、回滚点必须列出。单 PR 有效 diff ≤300 行，超出先拆分。

---

## 5. L2 前置确认

| 项 | 里程碑 | 处理 |
|---|---|---|
| LangGraph | M4 | 已从 `backend/.venv` 卸载（按用户要求清理）；M4 开工前需正式登记并处理 certifi/idna 依赖；依赖文件保持 HEAD |
| pgvector + `vector` 扩展 | M6 | Python 包 0.5.1 已安装到 `backend/.venv`；远程 PG 16.15 已装 `vector 0.6.0`，距离运算与 HNSW 索引验证通过；依赖登记待确认 |
| 表结构/接口签名 | M3~M7 | 先更新 design/06-api-contract.md，再写代码与迁移 |
| Docker/Compose | 全程 | 开发期冻结；功能完成后再统一落地 |

> 环境基线：远程 PG 16.15 + pgvector 0.6.0、Redis 7 为原生服务（非 Docker）；库 `agent_platform`，应用账号 `agent_verify`。验证命令见 §4。

---

## 6. 风险与回滚

| 风险 | 影响 | 对策 |
|---|---|---|
| 范围蔓延（32 接口/15 表） | 核心链路迟迟不可演示 | 冻结 P0，完成后再开 P1/P2 |
| PG 无 vector 扩展 | 语义/文档 RAG 不可用 | M6 前置确认；回退词法；默认关闭 |
| 模型成本或不可用 | 演示中断 | 网关降级 `MODEL_UNAVAILABLE`；演示限行与限流 |
| 文档与实现漂移 | 验收失真 | 进度只改 PLAN；契约变更先改 requirements/design/TESTING |
| 测试债务 | 后期返工 | 每个接口至少成功/参数校验/无权限三路径 |

回滚原则：代码回退不删历史数据；迁移只 `downgrade` 新增项；旁路功能一律开关关闭并隐藏入口。

---

## 7. 设计预留与不做

- **设计预留（不实现、不暴露）**：复核队列、Shadow、双控、外部审批、SSO/OIDC、多租户、告警/SLO。
- **不做**：Multi-Agent、开放式 ReAct、容灾、自建 BPM、客户现场交付、H5/小程序。
- 设计预留项不得以空实现、假接口、TODO、静默返回或假数据出现。

---

## 8. 变更规则

1. 里程碑状态变化只改本文件 §2/§3；不得把未实现标记为已完成。
2. 范围、契约、原因码、权限点变化先改 requirements/design/TESTING，再同步本文件。
3. 一个里程碑一个 PR；实现与测试断言修改分开提交。
4. 新增依赖、表结构、接口签名属 L2，先给方案与影响面，确认后实施。
