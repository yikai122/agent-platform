# 文档索引

> 本目录是项目的设计与工程文档入口。`docs/interview/` 仅用于个人面试复习，不被工程引用。

## 一、核心文档

| 文档 | 作用 | 读者 |
|---|---|---|
| [PLAN.md](./PLAN.md) | 唯一优先级、里程碑、门禁、风险 | 自己 / 技术负责人 |
| [design/SRS.md](./design/SRS.md) | 需求、范围、状态机、验收口径 | 业务 / 测试 / 面试官 |
| [design/HLD.md](./design/HLD.md) | 架构、选型、ADR、能力归属 | 技术负责人 / 面试官 |
| [design/LLD.md](./design/LLD.md) | 文件级模块、表、接口、配置、契约 | 开发 / 测试 |
| [design/TEST.md](./design/TEST.md) | 用例矩阵、工程规范、验收标准 | 测试 / 发布 |
| [UI-ENGINEERING-SPEC.md](./UI-ENGINEERING-SPEC.md) | 前端工程契约 | 前端 |
| [DESIGN-SPEC.md](./DESIGN-SPEC.md) | 视觉与品牌规范 | 前端 / 设计 |
| [engineering/COVERAGE-PLAN.md](./engineering/COVERAGE-PLAN.md) | 脚手架测试覆盖率基线 | 工程参考 |
| [engineering/runbook.md](./engineering/runbook.md) | 故障处置手册 | 运维 / 演示保障 |

## 二、唯一真源

| 内容 | 唯一真源 |
|---|---|
| 优先级、里程碑、门禁 | `PLAN.md` |
| 需求、范围、验收口径 | `design/SRS.md` |
| 架构、选型、能力归属、ADR | `design/HLD.md` |
| 文件级模块树、接口、表、配置 | `design/LLD.md` |
| 工程规范清单、用例、验收 | `design/TEST.md` |

## 三、当前实现状态

当前代码只完成 M1 探针；SRS/HLD/LLD/TEST 描述的是目标设计，不代表已实现。

| 项 | 状态 |
|---|---|
| 插件骨架、`GET /verify/ping`、权限码、菜单迁移 | 已完成 |
| 数据表、业务接口、Agent 运行时、RAG、评测 | 未实现 |

实现进度以 [PLAN.md](./PLAN.md) 为准。

## 四、与脚手架 SKILL.md 的对应

- SKILL.md §3 的“路由统一注册”在插件场景由 `app/core/discover.py` 承接，不修改 `app/api/v1/routers.py`；
- `module_verify` 为单功能插件，采用平铺布局；SKILL.md §3 的 `module/feature` 示例适用于多级模块；
- SKILL.md §11.2 的 `docs/TEST-COVERAGE.md` 在本项目由 [design/TEST.md](./design/TEST.md) 与 [engineering/COVERAGE-PLAN.md](./engineering/COVERAGE-PLAN.md) 承接。
