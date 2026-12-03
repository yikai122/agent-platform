# 架构速览

> 目标：5 分钟内了解系统边界、模块、运行模式与质量门禁。
> 详细契约见 [design/README.md](./design/README.md) 与 [design/00-architecture.md](./design/00-architecture.md)；需求见 [requirements.md](./requirements.md)。

## 1. 定位与边界

`module_verify` 是 FastapiAdmin 的插件式名单核验模块：导入数据 → 归一化/匹配 → Agent 候选 → 规则判定 → trace/改判/回滚 → 导出/评测。

不做：

- 不做多 Agent 角色分工；
- 不做客户现场驻场交付；
- 不做实时多源接入（首期只接 GLEIF，经适配器）；
- RAG / MCP 只做只读旁路，不参与判定。

边界：不修改 `app/core`、`app/api/v1/routers.py`、认证 / RBAC / 调度、`app/modules/ai`；新增能力全部落在 `backend/app/plugin/module_verify/**` 与 `frontend/web/src/{api,views}/module_verify/**`。

## 2. 核心约束

| 约束 | 含义 |
|---|---|
| 模型只产候选，规则负责判定 | 保住错配红线，模型不可直接放行 |
| 单 Agent | 可复现、可预算、可审计 |
| 数据真实性与可复跑 | 数据清单 / 快照 / 真值 / 版本进入主链路 |
| Trace 与 Replay | 每个结论可回放，版本不一致返回 409 |
| 插件 / 适配器接入 | 升级安全，不侵入脚手架 |

## 3. 模块

| 模块 | 职责 |
|---|---|
| `controller/service/crud/model/schema` | 标准五件套与接口 |
| `executor/stream` | 作业状态机、队列、幂等、SSE |
| `kernel/` | 归一化、匹配、三档判定、原因码（只依赖标准库） |
| `adapters/` | 参考数据（GLEIF / CSV / 别名）统一接口 |
| `agent/` | 受控规划、工具选择、终止矩阵、trace / replay |
| `eval/` | 数据集、离线评测、消融、回归门禁 |
| `qa/`、`mcp_server/`、`review/`、`shadow/`、`demo/` | 只读旁路、预留能力、演示入口 |
| 前端 `api/views/module_verify` | 列表、详情、Trace、评测、问答、演示 |

分层依赖：`controller → service/executor → agent/eval → adapters → kernel`，禁止反向 import。

## 4. 运行模式

`fresh`（首次运行）、`replay`（按版本复跑）、`retry`（基础设施失败重跑）、`demo_rerun`（演示重跑）。幂等键为 `job_id + row_id + run_mode`。

## 5. 质量门禁

| 范围 | 命令 |
|---|---|
| 后端静态检查 | `cd backend; uv run ruff check app/plugin/module_verify/` |
| 后端测试 | `cd backend; uv run pytest -q` |
| 迁移 | `uv run main.py revision` / `upgrade`，并验证 `downgrade -1` |
| 前端 | `cd frontend/web; pnpm type-check; pnpm test; pnpm build:prod` |

命令细则与用例见 [engineering/TESTING.md](./engineering/TESTING.md)；接口契约以运行时 OpenAPI 为准。

## 6. 安全姿态

- 全部接口声明 `module_verify:*` 权限点；前端 `v-hasPerm` 只控制显隐；
- 工具 / MCP 使用独立权限与服务账号，MCP 只读、默认关闭；
- 不写入真实密钥或客户数据；`.env.dev` 不入库；
- 审计与 trace 保留，改判 / 回滚必须留痕。

## 7. 详细文档

- 需求与验收：[requirements.md](./requirements.md)
- 架构决策：[decisions/README.md](./decisions/README.md)
- 详细契约：[design/README.md](./design/README.md)
- 工程手册：[engineering/](./engineering/)
- 与上游偏离：[../PATCH.md](../PATCH.md)
