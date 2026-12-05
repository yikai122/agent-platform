# Agent 协作入口

> 本文件只规定研发助手的权限与行为边界，不规定业务 Agent 的实现方式。
> 文档入口：[docs/README](docs/README.md)；研发流程：[WORKFLOW](docs/engineering/WORKFLOW.md)；验收方法：[TESTING](docs/engineering/TESTING.md)。

## 1. 当前起点与阅读顺序

工程文档按“刚收到需求、尚未开始业务开发”建立。该起点不代表已经审计仓库中的代码，也不授权删除或重置已有实现。

1. 先读用户当次要求，确认允许读取和修改的范围；本轮文档建设不读取代码。
2. 读文档索引、需求输入和 PLAN 对应阶段。
3. 读相关 OpenSpec 当前规格与活动变更，再读需要的设计参考。
4. 进入经批准的代码任务后，再查 [SKILL](SKILL.md) 的脚手架用法与可复用组件。
5. `docs/interview/` 禁止读取、引用、修改、删除或移动，也不得在代码或文档中链接。

开工前检查 Git 状态，保留用户已有暂存与未暂存改动。不得以“从头开始”为由清空工作区、改写历史或推断业务已完成。

## 2. 文档职责与冲突

| 内容 | 依据 |
|---|---|
| 当次目标、范围和授权 | 用户当次明确指令 |
| 产品需求输入与范围约束 | [requirements](docs/requirements.md) |
| 阶段顺序与出口 | [PLAN](docs/PLAN.md) |
| 当前行为与本次行为增量 | `openspec/specs/` 与经批准的 `openspec/changes/<name>/specs/` |
| 本次方案与实施步骤 | 对应变更的 `design.md`、`tasks.md` |
| 系统级设计参考与决策 | [architecture](docs/architecture.md)、[design](docs/design/README.md)、[decisions](docs/decisions/README.md) |
| 研发流程、测试、运行与证据 | [WORKFLOW](docs/engineering/WORKFLOW.md)、[TESTING](docs/engineering/TESTING.md)、[RUNBOOK](docs/engineering/RUNBOOK.md)、[TRACEABILITY](docs/engineering/TRACEABILITY.md) |

- 不以任务清单覆盖规格，不以实现现状覆盖需求，不以路线图替代行为契约。
- 需求输入与参考方案有冲突时，在提案中列明并确认，不能默默折中。
- 生成 proposal/design/tasks 不是批准；L2 的明确授权优先于工具显示的“可实施”状态。
- SKILL 是脚手架参考，不覆盖本文件。插件使用自动发现机制，不按其通用示例修改核心路由注册。

## 3. 原生 OpenSpec 流程

执行 [WORKFLOW](docs/engineering/WORKFLOW.md)：澄清 → proposal/specs/design/tasks → 批准 → apply → 测试与独立审查 → 对账 → sync/archive。

- 使用内置 `spec-driven`，不派生 schema，不自建第二套任务卡、变更编号或模板库。
- proposal 写目标、非目标、来源、允许/禁止范围、影响和授权级别；design 写风险与回滚；tasks 写步骤和验收命令。
- 阻塞实施的未知项必须确认；非阻塞假设明确标注，不能写成事实。
- 只勾选真实完成的任务，不因产物存在就标记功能完成。
- 不顺手重构、不改无关文件、不夹带格式化；大变更先拆成可独立验收的切片，同期并行任务不超过两个。
- 不为通过测试放宽有效断言；需要修订测试契约时单独说明依据与批准。

## 4. 分级授权

| 级别 | 范围 | 实施权限 |
|---|---|---|
| L0 机械 | 格式、import、样板、词条、样式、测试脚手架 | 当次范围内可直接实施，按范围检查 |
| L1 业务 | service、executor、业务 Agent 节点、页面逻辑 | 经确认的变更范围内实施，复核边界与错误路径 |
| L2 高风险 | 数据模型、迁移、Schema、接口、权限、规则内核、评测真值/口径、依赖、CI、Docker、文档体系重建 | 先给方案与影响面，当次明确确认后实施 |

L2 方案必须覆盖改动、影响、兼容性、迁移/回滚和验证。编写者不能独自完成自己的 L2 批准；独立审查不替代人工授权。

## 5. 红线

未经用户当次明确确认，不得：

- 修改 `docker/`、`docker-compose*.yaml`、`deploy.sh`、镜像、端口、volume、network 或健康检查；开发期 Docker 冻结，测试不得临时改变部署配置。
- 修改脚手架核心 `app/core/`、`app/api/v1/routers.py`、认证、RBAC、菜单、调度或 `app/modules/ai`。
- 修改已有 Alembic 迁移历史、直接调用 `create_all` 或跳过迁移。
- 修改接口签名、响应信封或权限标识而不先批准相应规格与契约变更；输入输出参考见 [design/06](docs/design/06-io-contracts.md)。
- 修改评测真值、数据集来源或统计口径。
- 新增/升级依赖、修改 CI、运行改写锁文件的命令，或安装系统级软件；不绕过系统权限。
- 引入新的业务 Agent 框架或编排库；选型须说明必要性并记录决策，不由工程流程文档预选框架。
- 整段拷贝未核实许可证的外部项目代码。
- 读取或打印 `.env.dev`，写入真实密钥、凭据或客户数据。
- 改写 Git 历史、强推、直接提交或合并受保护分支。

代码修改授权不自动包含提交、推送、部署、服务器重启、凭据轮换或外部资源变更授权。

## 6. 脚手架边界

- 业务开发优先位于 `app/plugin/module_verify` 和 `frontend/web`，复用已有组件及认证、响应机制。
- 脚手架 agno 会话底座与 `app/modules/ai` 保持不动；业务 Agent 运行时独立实现。
- 循环/环逻辑不得依赖脚手架 DAG 工作流引擎。
- 代码生成器先落临时目录；生成模型不得增加会被 Alembic 忽略的 `generated_plugin: True` 标记。
- 多余脚手架功能保留源码、不注册不使用，不直接删除模块文件。
- `backend/env/.env.example` 仅放占位符；不在受版本控制的文件中记录真实配置。

## 7. 验收与交付

命令唯一入口是 [TESTING §3](docs/engineering/TESTING.md)，不要在其他入口复制一套不一致的命令。

- 交付写出实际执行的命令、退出码与关键输出，列出未覆盖项、风险、回滚点。
- 文档检查不等于代码测试；OpenSpec validate 不等于实现验收；归档不等于上线。
- 评测变更须附数据/样本版本、统计口径、复跑命令和报告差异。
- P0 逐项审查模型/迁移、Schema/接口、权限、规则内核、工具边界、Trace/Replay、评测与依赖；P1 检查业务状态、事务、幂等、重试与页面契约；P2 机械变更以自动检查为主。
- 业务与高风险变更的独立审查材料、对账方法及存放位置按 WORKFLOW 执行；交付入口见 [PR 模板](.github/PULL_REQUEST_TEMPLATE.md)。

## 8. 文档维护

一个事实只维护一处。详细行为进入 OpenSpec 后，需求输入只保留来源，不同步复制完整行为；架构参考不承担实现进度。

不从代码自动生成并批准需求。需求或方案调整先更新活动变更，必要时取得批准，再实施；交付后同步主规格并归档。新增文档必须说明替代关系或不可由现有产物承担的用途。
