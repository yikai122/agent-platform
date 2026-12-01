# 系统需求规格说明书（SRS）

| 项 | 内容 |
|---|---|
| 文档编号 | AGP-SRS-001 |
| 版本 | v1.2 |
| 状态 | 初稿（待评审） |
| 日期 | 2026-12-01 |
| 适用系统版本 | 3.4.1 |
| 关联文档 | [HLD](./HLD.md)、[LLD](./LLD.md)、[TEST](./TEST.md)、[PLAN](../PLAN.md)、[DESIGN-SPEC](../DESIGN-SPEC.md)、[COVERAGE-PLAN](../COVERAGE-PLAN.md) |

> v1.1 起，名单核验的功能需求、业务流程、数据字典、界面需求与非功能需求已由原项目计划文档迁入本文件（§3.8、§4.5），本文件为需求唯一真源；原文档已完成拆分并删除。
> v1.2：底座功能明细（AUTH/SYS/MON/TASK/AI/FILE/GEN）压缩为 §3.1 平台能力基线，本文只保留 `module_verify` 需求。

> 编写依据：GB/T 8567《计算机软件文档编制规范》与 IEEE 1016 的精简实践。需求编号全局唯一，供 LLD 与 TEST 追溯。

---

## 1. 引言

### 1.1 目的

定义系统的功能需求、非功能需求、角色权限与验收标准，作为设计、开发、测试与验收的共同基线。

### 1.2 范围

**背景**：跨境业务的准入与供应商管理，需要逐行回答“名单里这家公司是不是它自称的那一家”。人工核对 3000 行约一周，换人结论就变；认错主体是合规事故，认不出只是慢。目标是在成熟企业级后台底座上集成 agent 工作流，把名单逐行对齐 GLEIF 权威主数据，输出三档结论与依据字段；改判可审计，系统可公网部署。

本系统由两部分组成：

1. **企业级后台底座**（FastapiAdmin 脚手架）：认证授权、系统管理、监控、定时任务、工作流编排、AI 助手、文件、代码生成。
2. **名单核验智能体**（`module_verify` 插件）：在底座上以插件方式接入，用 agent 工作流对导入名单逐行核验并输出三档结论；需求明细见 §3.8。

**本期做**：名单导入、agent 工作流（含 EXPAND 有界环）、三档结论与依据、降级原因码、改判留痕与回滚、列表筛选、导出、权限、取消重跑、时间线 SSE、单行 trace、评测与成本计量、语义召回对照、知识库解释问答、预算阈值配置化。

**本期不做**：可视化拖拽工作流搭建器（类 n8n/Dify）、向量库或知识库作为判定主链路、多租户 SaaS、复杂 RBAC 矩阵、H5/小程序端、客户现场驻场类功能。

### 1.3 术语与缩写

| 术语 | 说明 |
|---|---|
| RBAC | 基于角色的访问控制；权限点形如 `module_<域>:<子模块>:<动作>` |
| 动态菜单路由 | 前端路由由后端 `sys_menu` 数据生成（mixed 模式与前端菜单合并） |
| 会话快照 | 登录后写入 Redis 的 `SessionInfoSchema`，含权限、菜单、在线信息 |
| 编排（Orchestration） | 画布式节点/边定义 + 内置处理器执行的工作流 |
| 插件 | `backend/app/plugin/module_*` 目录，启动时自动发现并挂载路由 |
| SSE / WS | Server-Sent Events / WebSocket，分别用于通知、健康流与 AI 流式对话 |
| FR / NFR | 功能需求 / 非功能需求 |
| 三档结论 | `AUTO`（自动通过）/ `MULTI`（多候选，需人工确认）/ `UNABLE`（无法判断） |
| 依据字段 | 匹配名、LEI、辖区、分数、规则版本、数据日期 |
| 错配 | 把 A 判成 B 并自动放行；本项目红线指标 |
| 候选溢出 | 候选数超上限，降级为无法判断 |
| trace | 单行阶段轨迹：每步工具调用、耗时、是否调用模型 |
| fresh / replay | 首次执行调模型（可审计）/ 重跑按 trace 重放且不调模型（可复算） |

### 1.4 参考文档

- [HLD.md](./HLD.md)、[LLD.md](./LLD.md)：名单核验的架构与详细设计（§5.7、§10.3）
- [PLAN.md](../PLAN.md)：风险、假设、开放问题与里程碑
- [DESIGN-SPEC.md](../DESIGN-SPEC.md)、[UI-ENGINEERING-SPEC.md](../UI-ENGINEERING-SPEC.md)：UI 与前端工程规范
- [COVERAGE-PLAN.md](../COVERAGE-PLAN.md)：测试覆盖口径与历史基线
- 代码即事实：路由总表 [routers.py](file:///d:/WorkSpace/agent-platform/backend/app/api/v1/routers.py)、启动装配 [app/__init__.py](file:///d:/WorkSpace/agent-platform/backend/app/__init__.py)

---

## 2. 总体描述

### 2.1 产品定位

以成熟后台底座承载企业通用管理能力，再以插件方式叠加垂直业务（名单核验）与 AI/agent 能力；要求可公网部署、可审计、可按角色收敛权限。

### 2.2 用户角色

| 角色 | 定义 | 权限边界 |
|---|---|---|
| 超级管理员 | `is_superuser=true` | 全部接口；AI 只读运维工具唯一可用者 |
| 系统管理员 | 授予系统域权限的角色 | 用户/角色/菜单/参数等管理，不默认拥有业务域权限 |
| 普通用户 | 仅授予业务域查询类权限 | 仅能访问被授权的菜单与接口 |
| 名单核验复核员 reviewer | 规划业务角色 | 导入名单、运行工作流、改判、回滚、导出 |
| 名单核验只读 viewer | 规划业务角色 | 查看作业、行结果、trace 与解释问答，不可写 |
| 未登录访客 | 无 token | 仅白名单接口（登录、验证码、健康检查等） |

### 2.3 运行环境

| 项 | 要求 |
|---|---|
| 后端运行时 | Python 3.12，uv 管理依赖 |
| 数据库 | MySQL 8.0 / PostgreSQL / SQLite（三方言兼容） |
| 缓存 | Redis 7 |
| 前端 | 现代浏览器（Chromium/Firefox/Safari 最新两版），Vue3 构建产物 |
| 部署 | Docker Compose：`mysql`、`redis`、`backend`、`nginx` |
| 开发 | 后端 `uv run main.py run --env=dev`（8001），前端 `pnpm dev`（5180，base `/web`） |

### 2.4 设计与实现约束

1. 分层不变式：controller 不写业务逻辑；ORM 对象不出接口；service 编排、crud 持久化。
2. 所有接口必须声明权限点（公开接口显式列入白名单）。
3. 前端路由与按钮显隐以后端权限为准，前端仅做展示层收敛。
4. 新业务优先以插件接入；不改动既有 `modules/ai` 与 `verify` 的共享边界（[LLD §10.3](./LLD.md)）。
5. 统一响应信封 `{code,msg,data,status_code,success}`；分页统一 `{page_no,page_size,total,has_next,items}`。

---

## 3. 功能需求

### 3.1 平台能力基线

以下能力由底座 v3.4.1 提供，本项目不改动、不重复设计，仅作为依赖与集成面：

| 域 | 能力 | 本项目用法 |
|---|---|---|
| 认证与会话 | 登录、验证码、双 token、在线会话治理 | 直接复用 |
| 系统管理 | 用户/角色/菜单/部门/岗位/字典/参数/公告/工单/版本/审计 | 复用菜单、角色与权限点 |
| 监控 | 在线用户、缓存/Redis、服务器与健康检查 | 直接复用 |
| 任务与工作流 | APScheduler 定时任务、画布式 DAG 编排 | 不复用执行引擎（见 HLD 决策） |
| AI 助手 | Agno 会话、流式对话、模型配置、只读工具 | 仅复用知识库做 verify 解释问答 |
| 文件与代码生成 | 上传下载、模板生成 | 直接复用 |

> 底座既有 190 条接口与 25 张表不在本文展开，见底座仓库；当前实测 191 条中含本项目 `GET /verify/ping` 1 条。本节以下只描述 `module_verify` 插件。





### 3.8 名单核验智能体（VER，插件）

需求来源：由原项目计划文档迁入本文件，本节为需求唯一真源。当前后端仅实现 M1 探针（`GET /verify/ping`）与 M2 作业表；以下为待实现需求。

#### 3.8.1 系统级需求摘要

| 编号 | 需求 | 说明 | 优先级 | 对应 FR |
|---|---|---|---|---|
| VER-01 | 名单导入与作业 | 上传名单建作业，状态机 `PENDING→RUNNING→DONE/FAILED/CANCELLED` | P0 | FR-01 |
| VER-02 | 工作流执行 | BLOCK→DECIDE→（候选不足）EXPAND 环→EMIT；判定只由规则产出 | P0 | FR-02、FR-05、FR-17 |
| VER-03 | 时间线 SSE | `job.*`、`stage.*`、`agent.*`、`row.decided` 等事件，事件序列完整率 100% | P0 | FR-13 |
| VER-04 | 行结果与改判 | 三档结论 + 依据字段；改判/回滚留痕 | P0 | FR-02、FR-07、FR-09 |
| VER-05 | trace 与 replay | 单行 trace 可回放，缺失即标记不可 replay | P0 | FR-14、FR-18 |
| VER-06 | 导出 | 结果导出含结论与依据 | P0 | FR-08 |
| VER-07 | 预算与降级 | 模型/轮数预算可配置；端点不可用降级为 `UNABLE + MODEL_UNAVAILABLE`，接口不报 5xx | P0 | FR-06、FR-12 |
| VER-08 | 隔离约束 | 不 import agno、不改 `ai/tools/registry.py`；独立权限点 `module_verify:*` | P0 | NFR-14 |
| VER-09 | 知识库解释问答 | 规则条款与行 trace 摘要入底座知识库，详情页可提问；只读，不参与判定 | P1 | FR-19 |

#### 3.8.2 功能需求明细（FR）

| 编号 | 需求 | 优先级 | 验收要点 |
|---|---|---|---|
| FR-01 | CSV/xlsx 导入，逐行容错 | P0 | 100 行脏数据跑通，坏行有原因码 |
| FR-02 | 每行三档之一 + 依据字段 | P0 | 抽 50 行人工比对，结论一致率 ≥95% |
| FR-03 | 错配 = 0 | P0 | 注入集漏放 0 |
| FR-04 | 可追溯（规则版本+数据日期+时间） | P0 | 重跑除时间戳一致 |
| FR-05 | 候选不足时模型补名（≤5），只进 MULTI | P0 | 模型候选永不 AUTO |
| FR-06 | 失败降级为无法判断并写原因码 | P0 | 断网/摘凭证各一次均出 `MODEL_UNAVAILABLE` |
| FR-07 | 改判留痕 + 回滚 | P0 | 改一条→可查→可回滚 |
| FR-08 | 导出 CSV（BOM、固定列） | P0 | Excel 双击不乱码，列头与契约一致 |
| FR-09 | 列表筛选（三档/原因码）+ 分页 | P0 | 1000 行 P95 ≤300ms |
| FR-10 | 权限生效（含按钮级） | P0 | viewer 直调改判接口 403 |
| FR-11 | 作业可取消、可重跑 | P1 | 取消后无新增模型调用 |
| FR-12 | 工作流配置化（YAML 调预算/阈值） | P2 | 改配置不重启生效 |
| FR-13 | 工作流时间线：阶段进入/离开、耗时、预算消耗，SSE 推送 | P0 | 100 行作业中阶段事件 ≤2s 到达；序列完整率 100% |
| FR-14 | 单行 trace：工具、是否调模型、降级原因 | P0 | `step_no/tool/elapsed_ms` 齐全率 100%；`UNABLE` 必带原因码 |
| FR-15 | 成本与延迟计量：调用次数、耗时、P95、单条成本 | P0 | 作业详情页出数，与实测误差 ≤5% |
| FR-16 | 语义召回对照实验：开关控制，同集对比 L3 召回率 | P1 | 开关各跑一次出对比表；默认关闭时零向量调用（抓包确认） |
| FR-17 | `EXPAND` 有界 tool-calling 环：白名单 + 步数/超时/token 上限 + 越权拦截 | P0 | 6 步上限生效；非白名单调用 0 次执行；含 `verdict` 的返回 0 次生效 |
| FR-18 | fresh / replay 双模式 | P0 | replay 时 `model_calls=0`；结果字段级一致（排除 `id`/时间戳） |
| FR-19 | 核验解释问答：规则条款与行 trace 摘要入底座知识库，详情页可问 | P1 | 回答引用具体行号或字段；问答前后行结论不变、不新增 `verify_trace` |

#### 3.8.3 业务流程与状态机

```
上传 → 建 Job → BLOCK → DECIDE ─┬─ 候选充足 ──────────────► EMIT
                                └─ 候选不足 → EXPAND ⟲ → BLOCK → DECIDE
                                              （有界 tool-calling 环，≤6 步）
EMIT → 改判（留痕）→ 导出
```

- 行内阶段：`BLOCK → DECIDE → (EXPAND ⟲ → BLOCK → DECIDE) → EMIT`；环内步数与外层重入轮数各有上限。
- 作业状态：`PENDING → RUNNING → DONE/FAILED/CANCELLED`；`run` 立即返回 202，由后台执行器推进；终态重跑=新作业（首次 `fresh`，重跑缺省 `replay`）。

#### 3.8.4 数据字典（枚举闭集）

**判定结论 `verdict`**

| 值 | 含义 | 是否可直接放行 |
|---|---|---|
| `AUTO` | 唯一高置信匹配，自动通过 | 是 |
| `MULTI` | 多候选或模型补名，需人工确认 | 否 |
| `UNABLE` | 无法判断（含降级），需人工处理 | 否 |

**降级/原因码 `reason_code`**（闭集，新增需评审）

| 值 | 触发条件 |
|---|---|
| `NO_CANDIDATE` | 召回为空 |
| `LOW_CONFIDENCE` | 最高分低于阈值 |
| `CANDIDATE_OVERFLOW` | 候选数超上限 |
| `COUNTRY_MISMATCH` | 名称命中但辖区不符 |
| `MODEL_UNAVAILABLE` | 模型端点不可用或超预算 |
| `INPUT_NAME_MISSING` | 原始行缺公司名 |
| `AGENT_TIMEOUT` | `EXPAND` 环单行超时（>20s） |
| `AGENT_LOOP_DETECTED` | 环内重复调用同一 `(tool,args)` |
| `AGENT_OUTPUT_INVALID` | 环内模型返回不合协议（连续 2 次） |
| `AGENT_BUDGET_EXHAUSTED` | 环内 token 预算耗尽 |
| `EXPAND_LIMIT_REACHED` | 外层重入达上限仍无候选 |
| `JOB_TIMEOUT` | 作业级超时（默认 30 min），剩余行降级 |
| `TRACE_WRITE_FAILED` | trace 落库失败，该行不可 replay，降级 |

**作业状态 `job.status`**：`PENDING` / `RUNNING` / `DONE` / `FAILED` / `CANCELLED`（终态只有后三个，重跑产生新作业）。

**角色 `role`**：`admin`（底座超级用户）/ `reviewer` / `viewer`。

#### 3.8.5 界面需求

| 页面 | 路由 | 关键元素 | 覆盖需求 |
|---|---|---|---|
| 作业列表 | `/verify/list` | 作业名、状态、进度、行数统计；上传入口 | FR-01、FR-09 |
| 作业详情 | `/verify/job/:id` | 时间线（SSE）、metrics 卡片、进度条、取消按钮、行结果表（筛选/分页） | FR-13、FR-15、FR-11、FR-09 |
| 行详情抽屉 | 详情页内 | trace 步骤表；环内步骤标 `decided_by=model` 并显示原始调用参数 | FR-14、FR-17、FR-06 |
| 改判对话框 | 行右侧操作 | 目标结论 + 原因（必填） | FR-07 |
| 导出 | 详情页工具条 | 导出按钮（reviewer 及以上可见） | FR-08 |
| 问一问抽屉 | 详情页内 | 回答引用具体条款或行字段，可点击定位到行；无引用即未命中 | FR-19 |

交互约束：`viewer` 不显示改判/导出按钮；时间线断流显示“连接中断，重试中”不得静默失败；筛选条件写进 URL query；取消后按钮置灰直到收到 `job.finished(cancelled)`；问一问失败只影响该抽屉，`viewer` 也可用（只读、不参与判定）。

#### 3.8.6 权限点

格式 `module_verify:<对象>:<动作>`：`job:{query,create,run,cancel,export}`、`record:override`。

### 3.9 扩展性与可配置需求

| 编号 | 需求 | 说明 |
|---|---|---|
| EXT-01 | 插件热插入 | 新增 `app/plugin/module_x/controller.py` 即挂载 `/x`，启动期检测路由冲突并中止 |
| EXT-02 | 菜单即配置 | 新页面通过菜单数据配置即可出现在侧栏并生成路由 |
| EXT-03 | 参数即配置 | 站点名称、Logo、开关等通过 `sys_param` 管理并缓存 |
| EXT-04 | 处理器扩展 | 内置任务处理器按模块自动收集，画布可拖拽 |

---

## 4. 非功能需求

### 4.1 安全（NFR-SEC）

| 编号 | 要求 | 当前实现依据 |
|---|---|---|
| NFR-SEC-01 | 双 token + Redis 会话；access/refresh 默认 12h；滑动续期；会话绝对上限 7 天 | [setting.py](file:///d:/WorkSpace/agent-platform/backend/app/config/setting.py#L68-L76) |
| NFR-SEC-02 | 登录限流：单 IP 60 秒 10 次 | 同上 `LOGIN_RATE_LIMIT_*` |
| NFR-SEC-03 | 每次请求从数据库重算角色/菜单权限，授权即时生效；停用账号与改密立即踢下线 | [dependencies.py](file:///d:/WorkSpace/agent-platform/backend/app/core/dependencies.py#L200-L235) |
| NFR-SEC-04 | 密码使用 pbkdf2-sha256（60 万轮）加盐存储 | `sys_user.password` 种子格式 |
| NFR-SEC-05 | 敏感字段静态加密（Fernet，密钥可由 `DATA_ENCRYPTION_KEY` 轮换） | [crypto_util.py](file:///d:/WorkSpace/agent-platform/backend/app/utils/crypto_util.py) |
| NFR-SEC-06 | 生产 CORS 必须显式配置域名，未配置则不下发跨域许可 | `PROD_CORS_ORIGINS` / `ALLOW_ORIGINS` |
| NFR-SEC-07 | 上传校验扩展名与大小（10MB），禁止路径穿越 | `ALLOWED_EXTENSIONS`、`MAX_FILE_SIZE` |
| NFR-SEC-08 | AI 只读工具仅超管可用，普通用户传 `use_tools=true` 也不注入 | [service.py](file:///d:/WorkSpace/agent-platform/backend/app/modules/ai/chat/service.py#L214-L232) |
| NFR-SEC-09 | 操作日志经 `OperationLogRoute` 记录写操作 | [router_class.py](file:///d:/WorkSpace/agent-platform/backend/app/core/router_class.py) |

### 4.2 性能与容量（NFR-PERF）

| 编号 | 要求 |
|---|---|
| NFR-PERF-01 | 列表接口统一分页，`page_size` 上限 100；支持 `order_by` JSON |
| NFR-PERF-02 | 数据库连接池默认 10 + 20 溢出，预检开启，30s 超时，1800s 回收 |
| NFR-PERF-03 | 长连接：AI 对话走 WebSocket 流式；通知/健康检查走 SSE |
| NFR-PERF-04 | LLM 请求总超时 60s、连接超时 10s；历史上下文仅 3 轮 |
| NFR-PERF-05 | 缓存命中优先：系统参数与字典启动时加载到 Redis |

### 4.3 可用性与运维（NFR-AVAIL / OBS）

| 编号 | 要求 |
|---|---|
| NFR-AVAIL-01 | 提供 `/monitor/health/check` 与 SSE 实时健康流 |
| NFR-AVAIL-02 | 多 worker 部署时调度器通过 Redis 锁选主，异常退出自动接管 |
| NFR-AVAIL-03 | 启动即失败：插件导入失败、路由冲突直接中止，不带病启动 |
| NFR-OBS-01 | loguru 统一日志；响应头回传 `X-Request-ID`；登录/操作日志入库 |

### 4.4 兼容与可维护（NFR-COMPAT / MAINT）

| 编号 | 要求 |
|---|---|
| NFR-COMPAT-01 | 同一套代码兼容 MySQL/PostgreSQL/SQLite（JSON 列经 `JSONType` 适配） |
| NFR-COMPAT-02 | 前端支持主流现代浏览器与移动端自适应布局 |
| NFR-MAINT-01 | 后端 ruff 检查（line-length 200，规则集见 [pyproject.toml](file:///d:/WorkSpace/agent-platform/backend/pyproject.toml#L81-L139)）；前端 ESLint/TS 校验 |
| NFR-MAINT-02 | 单元/集成测试分层；覆盖率口径见 [COVERAGE-PLAN](../COVERAGE-PLAN.md) |
| NFR-MAINT-03 | 数据库变更必须走 Alembic 迁移，禁止手工改表 |

### 4.5 名单核验（NFR-VER）

| 编号 | 要求 | 测法 |
|---|---|---|
| NFR-01 | 可复算：同输入 + 同数据日期 + 同规则版本 → 结果字段级一致（排除 `id`/`decided_at`/`created_at`；仅对 `replay` 成立） | 重跑比对 |
| NFR-02 | 审计：建作业/跑批/改判/导出全部留痕 | 查审计日志 |
| NFR-03 | 降级不阻断：单行失败不影响其他行 | 注入异常行 |
| NFR-04 | 性能：100 行 ≤60s（行级并发 4）；列表 P95 ≤300ms | 计时脚本 |
| NFR-05 | 成本可计量：token 与调用次数逐作业统计 | 作业详情 |
| NFR-06 | 可观测：失败能定位到行与阶段 | 事件回放 |
| NFR-07 | 安全：凭证只走环境变量；对外只发 `{公司名, 国家}` | 抓包确认 |
| NFR-08 | 兼容：Python 3.12、底座 3.4.1、SQLite/MySQL/PG | 多库启动 |
| NFR-09 | 实验可复现：语义召回固定模型版本、离线预计算、结果缓存 | 同集重跑指标一致 |
| NFR-10 | 追踪开销：trace 不得让批次耗时增加超过 5%（可选验证） | 开关 trace 对比 |
| NFR-11 | 环有界：`EXPAND` 环单行 ≤6 工具调用 + ≤6 模型调用；环内耗时 ≤20s | 注入“永不 final”假模型，断言被截断 |
| NFR-12 | replay 零模型：`replay` 整批 `model_calls=0`，不发起网络模型请求 | 抓包 + metrics 断言 |
| NFR-13 | 可续跑（P1，可延后）：进程被杀重启后同一作业可续跑且不重复计费 | kill 后重启，断言已完成行不重算 |
| NFR-14 | 知识库问答只读隔离：问答不影响行判定与 replay，不写 `verify_trace`；问答失败不阻断作业与详情页 | 问答期间重跑 replay，结果字段级一致 |

---

## 5. 权限矩阵（关键场景）

| 能力 | 超管 | 系统管理员 | 普通用户 | verify reviewer | verify viewer |
|---|---|---|---|---|---|
| 系统管理全量 | ✅ | ✅ | ❌ | ❌ | ❌ |
| 监控查看 | ✅ | ✅（按授权） | ❌ | ❌ | ❌ |
| 定时任务管理 | ✅ | ✅ | ❌ | ❌ | ❌ |
| 工作流编排 | ✅ | ✅ | ❌ | ❌ | ❌ |
| AI 对话（query） | ✅ | 按授权 | ✅ | ❌ | ❌ |
| AI 模型配置管理 | ✅ | 按授权（当前与 chat:update 共用） | ❌ | ❌ | ❌ |
| AI 只读运维工具 | ✅（唯一） | ❌ | ❌ | ❌ | ❌ |
| 名单核验导入/运行 | ✅ | ✅ | ❌ | ✅ | ❌ |
| 名单核验改判/回滚 | ✅ | ✅ | ❌ | ✅ | ❌ |
| 名单核验查看/问答 | ✅ | ✅ | ❌ | ✅ | ✅ |

> 已知问题：`module_ai:chat:update` 同时控制「会话重命名」与「模型配置写操作」，建议后续拆分为 `module_ai:model:manage`（详见 HLD §11 风险）。

---

## 6. 数据与集成要求

1. **数据保留**：登录/操作日志、工单、公告、版本按业务需要长期保留；软删除以 `is_deleted` 标记。
2. **AI 外部集成**：仅通过 OpenAI 兼容接口（`base_url + api_key + model_id`），不做供应商专有 SDK 绑定。
3. **数据库迁移**：每次模型变更生成 Alembic 版本文件；dev 启动自动 `upgrade head`。
4. **默认数据**：菜单/字典/参数/用户通过 `backend/sql/*.json` 种子 + [initialize.py](file:///d:/WorkSpace/agent-platform/backend/app/scripts/initialize.py) 装配。
5. **插件数据**：首期四张表由插件自带迁移创建（`verify_job`、`verify_row`、`verify_trace`、`verify_decision`，自 `2026_12_01_1700_verify_job_table.py` 起）；`verify_alias` 与 `verify_event` 后置。表前缀统一 `verify_`，主键沿用底座自增 `id`，对外标识用 `uuid`。
6. **判定枚举闭集**：`verdict ∈ {AUTO, MULTI, UNABLE}`；`reason_code`、`job.status`、`role` 见 §3.8.4。

---

## 7. 验收标准与追溯

| 需求组 | 验收标准 | 对应测试 |
|---|---|---|
| VER-01~09 / FR-01~19 | 按 §3.8.2 每条 FR 的验收要点逐条通过 | TEST §4.7、§4.8 |
| NFR-VER-01~14 | 按 §4.5 测法通过 | TEST §4.8、§6 |
| 底座能力（认证/系统/监控/任务/AI/文件/生成） | 由平台验收，基线见 COVERAGE-PLAN | 底座测试 |
| 全局 | 后端 `uv run pytest` 全绿、ruff 无新增问题；前端 `pnpm build` 通过 | TEST §2 |

---

## 8. 假设、依赖与待确认项

| 编号 | 内容 | 影响 |
|---|---|---|
| Q-01 | 名单核验 M3~M6 后端接口尚未实现（当前仅 M1 探针与 M2 作业表），前端仅有类型与常量占位 | FR 需求按 [PLAN §4](../PLAN.md) 排期 |
| Q-02 | AI 附件上传前端已有入口，后端未消费 `files` 字段 | 需求方需确认是否纳入 |
| Q-03 | AI 无配额/限流/内容审核，普通用户可自定义模型端点（安全风险） | 需补策略 |
| Q-04 | 对象存储 SDK（boto3/COS/OBS/SFTP）未在 `pyproject.toml` 声明，按需安装 | 部署一致性 |
| Q-05 | `module_ai:chat:update` 权限粒度过粗 | 建议拆分 |
| Q-06 | 生产必须配置 `SECRET_KEY`、`DATA_ENCRYPTION_KEY`、`PROD_CORS_ORIGINS` | 缺失将降低安全性或导致 CORS 拒绝 |
