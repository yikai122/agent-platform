# Agent 协作规则

> 本文件只写 AI 的行为边界与工作流程，不写系统设计。
> 文档地图与唯一真源见 [docs/README.md](docs/README.md)；工程规范见 [TESTING.md 第 3 节](docs/engineering/TESTING.md)。
>
> **格式与借鉴**：入口文件遵循 [agents.md](https://agents.md/) 开放约定；任务拆分参考 [Spec Kit](https://github.com/github/spec-kit) 的 constitution → spec → plan → tasks；任务卡字段参考 KEP/RFC 的 Goals / Non-goals / Risks。标准建议的内容按下表分流，本文件不复述：
>
> | agents.md 建议内容 | 承载位置 |
> |---|---|
> | 项目概览、文档地图 | [docs/README.md](docs/README.md) |
> | 构建 / 测试 / 验收命令 | 本文件 §7；细则见 [TESTING.md §3](docs/engineering/TESTING.md) |
> | 代码风格与工程规范 | [TESTING.md §3](docs/engineering/TESTING.md) |
> | 架构与关键决策 | [architecture.md](docs/architecture.md)、[design/README.md](docs/design/README.md)、[decisions/README.md](docs/decisions/README.md) |
> | 安全边界与红线 | 本文件 §4 |
> | 规格与任务拆分 | [requirements.md](docs/requirements.md)、[design/README.md](docs/design/README.md)、[PLAN.md](docs/PLAN.md)、[TASK-CARD.md](docs/engineering/TASK-CARD.md) |

## 0. 优先级与冲突裁决

1. 用户当次明确指令（仅对当次任务生效）
2. [PLAN.md](docs/PLAN.md)：范围、阶段、优先级、排期
3. [requirements.md](docs/requirements.md)、[architecture.md](docs/architecture.md)、[design/README.md](docs/design/README.md)、[decisions/README.md](docs/decisions/README.md)：需求与契约
4. [TESTING.md §3](docs/engineering/TESTING.md)：工程规范唯一真源
5. [SKILL.md](SKILL.md)：脚手架用法参考
6. [CONTRIBUTING.md](CONTRIBUTING.md) 与上游默认约定

- 冲突时高优先级生效，不折中实现；在交付说明中列出冲突，不自行改规范。
- 已知裁决：SKILL §3 的"路由在 `app/api/v1/routers.py` 注册"不适用于插件；以 `app/core/discover.py` 自动发现为准。

## 1. 开工顺序

1. 读 [docs/README.md](docs/README.md) 的"唯一真源"表，确认该看哪份文档。
2. 读 PLAN 对应里程碑与验收口径。
3. 读 requirements/design 相关条款与 TESTING 对应用例。
4. 查 SKILL 的脚手架用法与现成组件，能复用则复用。
5. `docs/interview/` 禁止读取、引用、修改，也不得在代码或文档中链接。

## 2. 任务卡与交付纪律

任务必须填满 6 项：目标、允许改动、禁止改动、契约依据、验收命令、回滚点；缺项先向用户确认。
模板见 [TASK-CARD.md](docs/engineering/TASK-CARD.md)。

- 一个任务一个 PR，有效 diff 建议不超过 300 行；超出先拆分。
- 禁止顺手重构、禁止改无关文件、禁止夹带格式化。
- 实现与"修改测试断言"分开提交；不得为通过测试而放宽断言。
- 同一时间并行的任务不超过 2 个。

## 3. 分级授权

| 级别 | 范围 | AI 权限 | 人工动作 |
|---|---|---|---|
| L0 机械 | 格式化、import 排序、样板 CRUD、i18n 词条、样式、测试脚手架 | 直接修改 | 不看，靠机器门禁 |
| L1 业务 | `service.py`、`executor.py`、`agent/` 节点、前端页面逻辑 | 可写 | 审逻辑、边界、错误路径 |
| L2 高风险 | `model.py`、Alembic 迁移、`schema.py`、接口签名、`kernel/` 规则、评测真值与口径、依赖、CI、Docker | 先给方案与影响面 | 用户确认后才可实施 |

L2 方案至少包含：改动内容、影响面、兼容性、迁移与回滚方式、验证命令。

## 4. 红线（未经用户当次确认禁止）

- 修改 `docker/`、`docker-compose*.yaml`、`deploy.sh`、镜像/端口/volume/network/健康检查。
- 修改脚手架核心：`app/core/`、`app/api/v1/routers.py`、认证、RBAC、菜单、调度、`app/modules/ai`。
- 修改已有 Alembic 迁移历史、直接调用 `create_all`、跳过迁移。
- 修改接口签名、响应信封、权限标识而未先更新 `docs/design/08-api-contract.md`。
- 修改评测真值、数据集来源或统计口径。
- 新增/升级依赖、修改 CI workflow。
- 运行会改写锁文件的命令（`uv lock`/`uv add`/`uv sync`）、安装系统级软件；用 Docker 挂载系统目录等方式绕过 sudo/权限。
- 未经 ADR 引入新的 Agent 框架或编排库；整段拷贝开源项目代码需先确认许可证。
- 写入真实密钥或客户数据；读取、打印 `.env.dev` 内容。
- 改写 git 历史、force push、直接提交或合并到受保护分支。
- 删除或移动 `docs/interview/`。

## 5. 技术基线与取舍

1. 项目契约优先：architecture/design 已定的选型与边界，不因某个开源项目而重写。
2. 脚手架优先复用：模块结构、权限、响应信封、插件发现、i18n 以 SKILL 为准。
3. 编排选型以 architecture/design 为准（LangGraph），实现契约以 design/08-api-contract.md 为准；引入新框架/依赖属 L2，先给 ADR。
4. 开源 Agent 工程只作模式校验，不拷贝代码、不默认引依赖：MCP 的工具边界、OpenTelemetry GenAI 的可观测、Ragas/DeepEval/promptfoo 的评测组织、Spec Kit 的 spec→plan→tasks 拆分。

## 6. 项目特定约束（其他文档未覆盖）

- 脚手架 agno 会话底座与 `app/modules/ai` 保持不动；`module_verify` 的 Agent 运行时独立实现。
- 代码生成器产物先落临时目录再拷贝；生成模型不得加 `generated_plugin: True`，否则 Alembic 会漏表。
- 脚手架多余功能保留源码、不注册不使用，不直接删除模块文件。
- 核心业务的循环/环逻辑不得依赖脚手架 DAG 工作流引擎，需独立实现。
- `backend/env/.env.example` 只放占位符；真实配置只写入已 gitignore 的 `.env.dev`。

## 7. 验收与审查

| 范围 | 命令 |
|---|---|
| 后端静态检查（自有代码） | `uv run ruff check app/plugin/module_verify/` |
| 后端测试 | `uv run pytest -q` |
| 数据库迁移 | `uv run main.py revision` / `upgrade`，并验证 `downgrade -1` |
| 前端类型 | `pnpm type-check` |
| 前端测试 | `pnpm test` |
| 前端构建 | `pnpm build:prod` |

> 静态检查只覆盖自有代码（`app/plugin/module_verify/`）。脚手架官方文件自带历史 lint 债务（官方 CI 本身在 ruff 步骤失败），不纳入本项目门禁，也不为通过门禁去批量改写官方文件。

交付必须附命令与真实输出，不得只写"已通过"；未覆盖项与回滚点必须列出。
评测改动额外附复跑命令、报告 diff、样本范围与统计口径。

审查分级：

| 级别 | 对象 |
|---|---|
| P0 逐行 | `model.py` + 迁移、`schema.py` + `controller.py`、`kernel/`、`agent/{tools,graph,trace,replay}`、`eval/` 真值与口径、依赖/CI/密钥 |
| P1 抽查 | `service.py`、`executor.py` 的状态机/事务/幂等/重试/SSE 生命周期；前端契约、权限、空态 |
| P2 机器 | 格式化、import、类型注解、样板 CRUD、测试脚手架、样式 |

审查清单见 [PR 模板](.github/PULL_REQUEST_TEMPLATE.md)。写的人不审自己的 L2 改动。

## 8. 文档维护

- 一个事实只写一处；重复内容改为链接，不在本文件复述设计。
- 新增文档必须说明它替代或引用了哪份现有文档，否则不建。
- 不新增第二份计划、规范或检查清单；需求变化先改真源文档，再改代码。
- AGENTS 只写 AI 行为，不写系统设计；文档迁移属 L2，需人工确认。

## 9. Docker 冻结（开发期）

开发验收完成前，不改 Docker 相关配置：`docker/`、`docker-compose*.yaml`、`deploy.sh`、镜像/端口/volume/network/健康检查。
所需依赖用现有环境或本机服务解决，测试不得依赖临时修改 Docker。例外：用户明确要求时才可变更。
