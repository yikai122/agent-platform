# 实施计划（PLAN）

| 项 | 内容 |
|---|---|
| 文档编号 | AGP-PLAN-001 |
| 版本 | v5.0 |
| 状态 | 当前进度快照 |
| 日期 | 2026-12-02 |
| 关联 | [SRS](./design/SRS.md)、[HLD](./design/HLD.md)、[LLD](./design/LLD.md)、[TEST](./design/TEST.md) |

> v5.0：按 m1-restart 分支实际代码裁剪，删除未实现里程碑与设计预留，文档只描述当前真实存在的实现。
> 后续功能重新规划时，不得沿用本文件的历史条目，需先补充需求与设计。

---

## 1. 当前范围

本期只包含 M1 探针，用于验证脚手架插件接入链路：

| 项 | 状态 | 说明 |
|---|---|---|
| 插件骨架 | 已完成 | `app/plugin/module_verify/`，由 `app/core/discover.py` 自动发现并挂载到 `/verify` |
| 探针接口 | 已完成 | `GET /verify/ping`，返回 pong 与当前用户名 |
| 权限码 | 已完成 | `module_verify:job:query` |
| 菜单迁移 | 已完成 | `2026_12_01_1600_verify_plugin_menu.py` |
| 前端占位页 | 已完成 | `views/module_verify/list/index.vue`（组件名 `VerifyList`） |
| 数据表 / 业务接口 / Agent / RAG / 评测 | 未实现 | 已从仓库清理，不纳入本期 |

---

## 2. 里程碑

| 里程碑 | 状态 | 验收 |
|---|---|---|
| M1 基础接入 | 已完成 | 服务可启动；`/verify/ping` 在登录且具备权限时返回 200，无权限返回 403；菜单迁移在空库与存量库均可执行 |

---

## 3. 质量门禁

| 门禁 | 要求 |
|---|---|
| 工程规范 | 符合 `SKILL.md` §3 后端、§4 前端、§11 测试 |
| 后端 | `uv run ruff check` 通过；`uv run pytest -q` 通过 |
| 前端 | `pnpm ts:check`、`pnpm lint`、`pnpm test`、`pnpm build` 通过 |
| 迁移 | upgrade / downgrade 均可执行；空库可初始化 |

---

## 4. 设计约束（后续开发沿用）

1. 不修改脚手架核心：`app/core/`、`app/api/v1/routers.py`、认证、RBAC、菜单、调度、`app/modules/ai`；
2. 业务能力以插件形式接入，由自动发现机制挂载；
3. 表结构变更必须通过 Alembic 迁移，不调用 `create_all`；
4. 真实密钥与客户数据不入库，`.env.example` 只放占位符。

---

## 5. 下一步

需求变更后的新范围尚未确定。重新规划前必须先更新 SRS/HLD/LLD，再进入开发；不得以未实现的设计充当已完成功能。
