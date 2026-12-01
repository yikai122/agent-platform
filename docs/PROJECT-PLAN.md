# 名单核验 Agent · 项目计划与开发规范

| 项 | 值 |
|---|---|
| 版本 | **v0.9** |
| 日期 | 2026-12-01 |
| 状态 | 草案（待评审） |
| 读者 | 开发者本人 / 技术评审 |
| 底座 | `fastapiadmin/FastapiAdmin` v3.4.1（MIT）— **FastAPI + Vue3 + TypeScript**，未改动其任何既有文件 |
| 本次变更 | 按“快速开发 + 面试”做减法：修正 4 处与脚手架不符的假设（前端目录约定、registry 非注册表、插件零样例、逐字节比较口径）；执行载体定为 `BackgroundTasks`；SSE 复用底座 `core/sse_manager.py`；FR-16 / NFR-13 降级；里程碑由 8 段压到 7 段并前移探针；新增 §20 演示脚本 |

> **边界声明**：本仓库当前**只新增本文件**。后续开发在 §11 的插件目录内新增，不改框架文件；必须修改时先在 §11 登记。verify 工具自带，**不改** `ai/tools/registry.py`；前端页面按底座约定落在 `views/module_verify`。

## 修订记录

| 版本 | 日期 | 变更 |
|---|---|---|
| v0.1 | 2026-12-01 | 初稿 |
| v0.2 | 2026-12-01 | 修正路由路径与权限码；改用插件自动发现（零框架改动）；补编号体系/术语/假设/风险/开放问题 |
| v0.3 | 2026-12-01 | 按能力权重重排优先级：工具编排、效果评估、成本稳定性升为 P0；客户现场降为 P2；新增 FR-13~16 与 NFR-09/10；里程碑 M1–M8 |
| v0.4 | 2026-12-01 | **技术选型定稿**：底座 FastapiAdmin（FastAPI+Vue3+TS）+ LangGraph 编排；需求依据换为 15 条小公司 JD 正文级统计（含语言/工具分布）；新增 §2.5 与 M0 |
| v0.5 | 2026-12-01 | 规范化为需求文档：加 §0 类型标注与对标、优先级定义、§7.5 追溯矩阵、§10 接口 schema 与错误码、§4.5 数据字典、§10.5 页面需求；FR-13/14/16 验收改为可测断言；§3/§18 与 §7 对齐 |
| v0.6 | 2026-12-01 | `EXPAND` 改为**有界 tool-calling 环**：白名单 3 工具、6 步/20s/4000 token、越权判定拦截、环检测；新增 **fresh/replay 双模式**（replay 不调模型、逐字节一致）；FR-17/18、NFR-11/12、A17/18、4 个环降级码；M4 扩到 2.5 天 |
| v0.7 | 2026-12-01 | 补架构骨架：§11.0 总览（分层/数据流/执行模型/横切）、§11.3 外层重入上限（`max_expand_rounds=2`）、§11.4 取消与超时传播、§11.5 trace 批量写入；`run` 改 202+后台任务、行级并发度 4；OQ-09 关闭 |
| v0.8 | 2026-12-01 | 补 agno 边界（底座会话/知识库保留，verify 编排用 LangGraph，含“为什么不用 agno”对照与隔离规则）；§0 导读；§11.0 边界图；执行载体注明可复用底座 APScheduler |
| v0.9 | 2026-12-01 | 按脚手架实测修订：插件机制在代码中但 `app/plugin/` 无样例（M1 先探针）；前端路径改 `views/module_verify` / `api/module_verify`；删去“共用 registry”与 registry 修改点；执行载体定 `BackgroundTasks + Semaphore(4)`（OQ-04、OQ-10 关闭）；SSE 复用 `SSEConnectionManager` 并按 `job_id` 前端过滤；NFR-01/FR-18/A3/A18 改“字段级一致”；FR-16→P2、NFR-13→P1；`max_expand_rounds` 首期 1；trace 改为行级一次写入；里程碑压缩并新增 §20 |

## 0. 文档规范与对标

**文档类型**：单文件混合文档（需求 + 设计 + 规范），每节用下表标注类型。**需求类章节是验收依据**；设计类章节描述实现约束，可随实现调整但需回写；规范类章节是工程约束。

**导读（按关注点找章节）**

| 你想知道 | 去哪看 |
|---|---|
| 为什么做、为谁做、解决什么问题 | §1 背景与目标 |
| **需求依据从哪来、优先级怎么定** | §2（数据）+ §0 优先级定义 |
| **要做什么、不做什么** | §3 范围 |
| **技术选型与理由（含为什么不用 agno 编排）** | §2.5 |
| **系统架构：分层、数据流、执行模型** | §11.0 |
| **有界 tool-calling 环怎么约束** | §11.1 |
| **可复算怎么保证** | §11.2 |
| **取消 / 超时 / trace 落库** | §11.3–11.5 |
| 数据表、接口、页面 | §9、§10、§10.5 |
| 怎么验收、每步判据 | §18 + §7.5 矩阵 |
| 什么时候交什么 | §19 里程碑 |
| **面试怎么演、会被问什么** | §20 演示脚本与必答问题 |

| 节 | 类型 | 用途 |
|---|---|---|
| §1 背景与目标、§2 需求依据、§3 范围、§4 术语、§4.5 数据字典、§5 角色权限、§6 流程状态、§7 功能需求、§7.5 追溯、§8 非功能需求、§10.5 界面需求、§16 假设 | **需求** | 评审与验收的合同 |
| §2.5 技术选型、§9 数据模型、§10 接口契约、§11 工作流设计、§12 集成边界 | **设计** | 实现约束，变更需回写需求 |
| §13 开发规范、§14 部署回滚 | **规范** | 工程门禁 |
| §15 风险、§17 开放问题、§18 验收、§19 里程碑 | **计划** | 过程管理 |

**对标基线**（按需回查原仓库，不在本文件复制其内容）：

| 基线 | 用途 | 本文件落点 |
|---|---|---|
| ISO/IEC/IEEE 29148（SRS 结构） | 章节骨架、需求编号、可追溯 | §7 编号、§7.5 矩阵、§8 测法 |
| 12-Factor Agents（humanlayer） | 显式控制流、状态可恢复、工具调用可观测 | §11 状态与预算、§10.5 trace |
| AGENTS.md 约定 | 仓库级 agent 行为与约束 | §12 改动边界、§13 规范 |
| LangGraph 官方模板结构 | 图/节点/工具/检查点分层 | §11、§12 目录 |

**优先级定义**（§2、§7、§8 共用）：

| 级别 | 含义 | 判定 |
|---|---|---|
| **P0** | 阻塞发布：缺一项不得对外演示 | 演示脚本缺这一步就断 |
| **P1** | 本期交付：可延到 M7 之后，但本期必须完成 | 有替代路径或可降级 |
| **P2** | 可延后：本期不做或只做手工验证 | 不影响演示主线 |

## 1. 背景与目标

跨境业务的准入与供应商管理，需要逐行回答“名单里这家公司是不是它自称的那一家”。人工核对 3000 行约一周，换人结论就变；认错主体是合规事故，认不出只是慢。

**目标**：在成熟企业级后台底座上，集成 agent 工作流，把名单逐行对齐 GLEIF 权威主数据，输出三档结论与依据字段；改判可审计；系统可公网部署。

## 2. 需求依据与优先级

> **数据来源**：本轮重抽 15 条「小公司（未上市、人数 <300、轮次 ≤B）agent 应用开发 / 全栈」在招 JD 的**正文**，逐条打标（脚本与标签规则见外部归档 `_archive/entity-match-agent-topic-20261130/岗位匹配-agent应用全栈/`，`analysis.md` §2b）。旧版 v0.3 的 40 份样本统计**已作废**：两轮口径不同，不可横向比较。

**能力频次（正文级，n=15）**

| 能力 | 命中 | 本项目判定 | 落点（需求编号） |
|---|---|---|---|
| 业务 / 客户 / 产品 | 15/15 | 弱信号（几乎人人提），不作优先级依据 | — |
| **后端**（Python/Java/Go + 数据库） | **14/15** | **P0** | NFR-04、NFR-08、FR-09 |
| **生产化交付**（上线/部署/并发/稳定性） | **14/15** | **P0** | NFR-01~08、§14 部署 |
| 系统集成 / 对接 | 11/15 | **P0** | FR-05、FR-06（工具与降级） |
| agent 智能体（MCP/工具调用/多智能体） | 10/15 | **P0** | FR-13、FR-14、FR-15 |
| 脚手架 / 平台（Dify/扣子/LangGraph） | 7/15 | P1（只做对照 demo，不作主链路） | §2.5 选型、M0 |
| RAG / 检索增强 | 7/15 | P2（只做默认关闭的对照开关） | FR-16 |
| 数据管道 / SQL | 7/15 | P1 | FR-01、FR-09 |
| AI 编程提效 | 7/15 | P2（工具使用，不占项目工期） | — |
| **效果评估**（评测集/准确率/回归） | 6/15 | **P0**（低频但高区分度：会的人少） | FR-03 |
| 全栈 / 前端 | 6/15 | P1 | §10.5 界面需求 |
| **成本 / 延迟** | 6/15 | **P0**（同上：低频高区分度） | FR-15 |

**语言分布（同一批正文）**：Python 13/15、Java 5/15、Go 4/15、Node/TS 2/15、PHP 0/15。

**agent 侧工具点名次数**：LangGraph 5 > Dify 4 > CrewAI 3 > 扣子 2 = LangChain 2 = LlamaIndex 2 = n8n 2 > AutoGen 1。

**推论**：优先级为 **编排与工具可见 > 评测数字 > 成本与延迟 > 权限审计 > 语义召回实验**。凡是无法产出“可被追问的数字或画面”的功能，一律后置；`eval` 与 `costlat` 虽是 6/15，恰因稀有而作为差异化卖点保留在 P0。

## 2.5 技术选型与依据

**选型结论**：**底座 = FastapiAdmin（FastAPI + Vue3 + TypeScript）；编排 = LangGraph；会话/知识库 = 底座自带的 agno（保留，不改）。**

| 候选 | 语言/生态 | 适配度 | 判定 |
|---|---|---|---|
| **FastapiAdmin v3.4.1** | Python（FastAPI）+ Vue3 + TS | 已有 RBAC/菜单/审计/代码生成/Docker/SSE 连接管理；`modules/ai/chat` 仅供对照，`ai/tools/registry.py` 是只读工具硬编码清单、**不是注册表** | ✅ **采用**（底座） |
| **LangGraph** | Python | JD 点名次数最高（5/15）；显式图 + 状态 + 检查点，契合「编排可见」 | ✅ **采用**（编排层） |
| **agno 2.5.8**（底座已内置） | Python | 会话/知识库/工具注入已跑通（`ai_factory.py` 的 `Agent`/`Team` + `db=` 适配器），但工具环在框架内部 | ✅ **保留**（仅 chat/会话，不承担 verify 编排） |
| Dify / 扣子 | 低代码平台 | 7/15 提及；上手快、可观测性弱、复杂分支与成本控制受限 | ⚠️ 仅做 M0 对照 demo（可选），不进主链路 |
| 自研编排（不依赖框架） | — | 可控但重造状态机/重试/检查点，工期不可接受 | ❌ 不采用 |

**为什么只让 agno 管会话、编排另用 LangGraph（必答质疑）**

agno 2.x 有 Workflow（顺序/并行/条件/loop），**技术上能承担** verify 编排；不选它是因为要求不同，不是能力不足：

| 我们的硬要求 | agno 路线 | LangGraph 路线 |
|---|---|---|
| 工具环内每条约束都可拦截（白名单、参数校验、越权判定丢弃、环检测） | 循环在框架内部，只能靠 hooks 插 | 循环体自己写，约束直接落到代码 |
| 可复算 replay | 仍需自建（session 记录是对话级，不是决策级） | 仍需自建（**这点两边打平**） |
| 求职信号 | JD 点名 0/15 | JD 点名 5/15 |
| 代价 | 代码最少、与底座最贴 | 多一套引擎（两套 tracing、两套错误模型） |

**边界**：`verify` 模块**不依赖 agno**，也不改 `ai/tools/registry.py`；agno 只服务 `modules/ai/chat`（底座既有），verify 的工具写在 `module_verify/agent/tools.py` 自用。两套引擎**零共享代码**、各写各的表，不会互相拖累；代价是工具定义不共用（业务工具本来只服务 verify，实际无重复）。

**依据（与 §2 数据同源）**

1. **语言对齐**：后端 Python 命中 13/15，为五种被提及语言中最高 —— 底座取 Python 栈。
2. **生态对齐**：被点名的 agent 工具全部在 Python 侧；LangGraph 出现次数高于任何一个低代码平台。
3. **缺口补齐**：FastapiAdmin 现成提供权限/审计/会话/SSE，缺的是 **agent 编排、评测、成本埋点** —— 正好是本项目的交付重心，也是面试要讲的三个数字。
4. **不重复造底座**：权限、菜单、审计、部署这些“企业刚需”由底座承担，工期全部投到 §11 的编排与评测上。
5. **不推翻已跑通的模块**：agno 的 chat/会话继续用；换掉它得重写会话、知识库、流式与取消，收益为零。

**面试叙事（技术选型的口头版本）**：*“底座用 FastapiAdmin 解决权限/审计/界面；会话和知识库用它自带的 agno，没动。名单核验的编排我自己用 LangGraph 写，因为我要在工具环里拦白名单、拦越权改判、数步数——这些得自己掌控循环体，agno 的循环在框架里，插进去要绕。Dify 那版我做过对照，适合快速验证但不可观测、成本不可控。”*

**被追问时的诚实版**：*“replay 这事两边都得自己写，所以它不构成选 LangGraph 的理由；选它的真实理由是环内可控性和 JD 里的出现频率。”*

## 3. 范围

**做**（每条对应 §7 的需求编号，范围与需求表严格对齐）

1. 名单导入（CSV/xlsx），逐行容错 —— FR-01
2. agent 工作流：归一 → 召回 → 判定 →（候选不足）**有界 tool-calling 环补候选** → 再召回 → 判定 —— FR-02、FR-05、FR-17
3. 三档结论 + 依据字段 + 规则版本 + 数据日期；**fresh 可审计、replay 可复算** —— FR-02、FR-04、FR-18、NFR-01
4. 失败降级为无法判断并写原因码 —— FR-06
5. 人工改判 + 留痕 + 回滚 —— FR-07
6. 列表筛选（三档/原因码）+ 分页 —— FR-09
7. 导出 CSV（UTF-8 BOM、固定列） —— FR-08
8. 角色权限生效（含按钮级） —— FR-10
9. 作业取消、重跑 —— FR-11
10. **工作流时间线 + 单行 trace（含环内每步决策）** —— FR-13、FR-14
11. **评测报告（错配率/准确率/召回率/无法判断率）** —— FR-03
12. **成本与延迟计量** —— FR-15
13. 语义召回对照实验（默认关闭；P2，演示主线不依赖） —— FR-16
14. 工作流预算/阈值配置化 —— FR-12（P2）

**不做**

- 可视化工作流搭建器（类 n8n/Dify）——那是产品，不是交付物；Dify/扣子 只做 M0 可选对照 demo
- 向量库作为主链路（与可复算冲突），仅作可选召回通道
- 多租户 SaaS、复杂 RBAC 矩阵、H5/小程序端
- 客户现场驻场类功能

## 4. 术语

| 术语 | 定义 |
|---|---|
| 三档结论 | `AUTO` / `MULTI` / `UNABLE` |
| 依据字段 | 匹配名、LEI、辖区、分数、规则版本、数据日期 |
| 错配 | 把 A 判成 B 并自动放行 |
| 候选溢出 | 候选数超上限，降级为无法判断 |
| trace | 单行的阶段轨迹：每步工具调用、耗时、是否调用模型 |
| 对照实验 | 同一评测集开关某特性，比较指标差异 |

## 4.5 数据字典（枚举闭集）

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
| `EXPAND_LIMIT_REACHED` | 外层重入达上限仍无候选（见 §11.3） |
| `JOB_TIMEOUT` | 作业级超时（默认 30 min），剩余行降级 |
| `TRACE_WRITE_FAILED` | trace 落库失败，该行不可 replay，降级 |

**作业状态 `job.status`**：`PENDING` / `RUNNING` / `DONE` / `FAILED` / `CANCELLED`（终态只有 `DONE`/`FAILED`/`CANCELLED`，重跑产生新作业）。

**角色 `role`**：`admin` / `reviewer` / `viewer`（见 §5）。

## 5. 角色与权限

| 角色 | 能力 |
|---|---|
| `admin` | 全部（底座超级用户） |
| `reviewer` | 导入、跑工作流、改判、导出 |
| `viewer` | 只读 |

权限码格式 `module_<模块>:<对象>:<动作>`：`module_verify:job:{query,create,run,cancel,export}`、`module_verify:record:override`。

写法：`Security(AuthPermission(["module_verify:job:run"]))`。

## 6. 业务流程与状态机

```
上传 → 建 Job → BLOCK → DECIDE ─┬─ 候选充足 ──────────────► EMIT
                                └─ 候选不足 → EXPAND ⟲ → BLOCK → DECIDE
                                              （有界 tool-calling 环，≤6 步）
EMIT → 改判（留痕）→ 导出
```

- 行内阶段：`BLOCK → DECIDE → (EXPAND ⟲ → BLOCK → DECIDE) → EMIT`；`EXPAND` 是**有界环**，环内步数与**外层重入轮数**各有上限（§11.1、§11.3）。
- 作业状态：`PENDING → RUNNING → DONE/FAILED/CANCELLED`；`run` 立即返回 202，由后台执行器推进（§11.0）；终态重跑=新作业（首次 `fresh`，重跑缺省 `replay`，§11.2）。

## 7. 功能需求

| 编号 | 需求 | 优先级 | 验收 |
|---|---|---|---|
| FR-01 | CSV/xlsx 导入，逐行容错 | P0 | 100 行脏数据跑通 |
| FR-02 | 每行三档之一 + 依据字段 | P0 | 抽 50 行人工比对，结论一致率 ≥95% |
| FR-03 | 错配 = 0 | P0 | 注入集漏放 0 |
| FR-04 | 可追溯（规则版本+数据日期+时间） | P0 | 重跑除时间戳一致 |
| FR-05 | 候选不足时模型补名（≤5），只进 MULTI | P0 | 模型候选永不 AUTO |
| FR-06 | 失败降级为无法判断并写原因码 | P0 | 断网/摘凭证各一次 |
| FR-07 | 改判留痕 + 回滚 | P0 | 改一条→可查→可回滚 |
| FR-08 | 导出 CSV（BOM、固定列） | P0 | Excel 双击不乱码 |
| FR-09 | 列表筛选（三档/原因码）+ 分页 | P0 | 1000 行 P95 ≤ 300ms |
| FR-10 | 权限生效 | P0 | viewer 直调改判接口 403 |
| FR-11 | 作业可取消、可重跑 | P1 | 取消后无新增模型调用 |
| FR-12 | 工作流配置化（YAML 调预算/阈值） | P2 | 改配置不重启生效 |
| **FR-13** | **工作流时间线**：阶段进入/离开、耗时、预算消耗，SSE 推送 | **P0** | 100 行作业中，`stage.entered/left` 在阶段切换后 **≤2s** 到达前端；事件序列完整率 **100%** |
| **FR-14** | **单行 trace**：这行走了哪些工具、是否调模型、为何降级 | **P0** | 任意行 trace 的 `step_no/tool/elapsed_ms` 齐全率 **100%**；`UNABLE` 行必带 `reason_code` |
| **FR-15** | **成本与延迟计量**：每作业模型调用次数、耗时、批次 P95、单条成本估算 | **P0** | 作业详情页出数，且与 §7.5 实测值误差 ≤5% |
| **FR-16** | **语义召回对照实验**：开关控制，同一评测集对比 L3 召回率 | **P2** | 同集开关各跑一次，输出对比表（L3 召回率与耗时差值）；默认关闭时**零向量调用**（抓包确认） |
| **FR-17** | **`EXPAND` 有界 tool-calling 环**：模型自主选工具与参数，白名单 + 步数/超时/token 上限 + 越权拦截；全程写 trace | **P0** | 6 步上限生效；非白名单调用 0 次执行；含 `verdict` 的返回 0 次生效；超时行出 `AGENT_TIMEOUT` |
| **FR-18** | **fresh / replay 双模式**：replay 不调模型，按 trace 重放，字段级一致 | **P0** | replay 运行时 `model_calls=0`；同输入重跑，结果字段级一致（排除 `id`/`decided_at`/`created_at`） |

> 优先级定义见 §0；验收中的阈值（95%、2s、5%）标为待定项，见 §17 OQ-07。

## 7.5 需求追溯矩阵

每行 = 一条需求；「验收」列指向 §18 的编号，「测法」列给出可执行证据。

| 需求 | 优先级 | 里程碑 | 验收 | 测法 / 证据 |
|---|---|---|---|---|
| FR-01 导入 | P0 | M3 | A2 | 100 行脏数据导入成功，坏行有原因 |
| FR-02 三档+依据 | P0 | M2、M3 | A3 | 抽 50 行人工比对，一致率 ≥95% |
| FR-03 错配=0 | P0 | M3、M6 | A4 | 注入集跑批，错配计数 = 0 |
| FR-04 可追溯 | P0 | M2、M3 | A3 | 重跑比对，字段级一致（排除 `id`/`decided_at`/`created_at`） |
| FR-05 模型补名 | P0 | M4 | A5 | 模型候选全部落 `MULTI`，AUTO 计数 = 0 |
| FR-06 降级 | P0 | M4 | A14 | 断网、摘凭证各一次，均出 `MODEL_UNAVAILABLE` |
| FR-07 改判+留痕+回滚 | P0 | M3、M5 | A9 | 改一条→查 `verify_decision`→回滚成功 |
| FR-08 导出 | P0 | M3 | A10 | Excel 双击不乱码，列头与契约一致 |
| FR-09 筛选分页 | P0 | M3 | A11 | 1000 行列表 P95 ≤300ms |
| FR-10 权限 | P0 | M5 | A12 | viewer 直调改判接口返回 403 |
| FR-11 取消/重跑 | P1 | M4 | A13 | 取消后 `model_calls` 不再增长 |
| FR-12 配置化 | P2 | M6（可选） | A16 | 改 YAML 调预算，不重启生效 |
| FR-13 时间线 | P0 | M5 | A6 | SSE 事件 ≤2s 到达，序列完整率 100% |
| FR-14 trace | P0 | M4 | A7 | 字段齐全率 100%，UNABLE 必带原因码 |
| FR-15 成本延迟 | P0 | M4 | A8 | 页面数值与 §7.5 实测误差 ≤5% |
| FR-16 对照实验 | P2 | M6（可选） | A15 | 开关各跑一次出对比表；关闭时零向量调用 |
| **FR-17 有界 tool-calling 环** | P0 | M4 | A17 | 步数上限/白名单/越权拦截/超时四项各测一次 |
| **FR-18 fresh/replay** | P0 | M4、M6 | A18 | replay 跑批 `model_calls=0`，结果字段级一致 |
| NFR-01~13 | 见 §8 | 见 §19 | A1–A19 | 见 §8「测法」列 |

## 8. 非功能需求

| 编号 | 要求 | 测法 |
|---|---|---|
| NFR-01 | 可复算：同输入+同数据日期+同规则版本→结果**字段级一致**（排除 `id`/`decided_at`/`created_at`；**仅对 `replay` 模式成立**，见 §11.2） | 重跑比对 |
| NFR-02 | 审计：建作业/跑批/改判/导出全部留痕 | 查审计日志 |
| NFR-03 | 降级不阻断：单行失败不影响其他行 | 注入异常行 |
| NFR-04 | 性能：100 行 ≤ 60s（行级并发 4）；列表 P95 ≤ 300ms | 计时脚本 |
| NFR-05 | 成本可计量：token 与调用次数逐作业统计 | 作业详情 |
| NFR-06 | 可观测：失败能定位到行与阶段 | 事件回放 |
| NFR-07 | 安全：凭证只走环境变量；对外只发 `{公司名, 国家}` | 抓包确认 |
| NFR-08 | 兼容：Python 3.12、底座 v3.4.1、SQLite/MySQL/PG | 多库启动 |
| **NFR-09** | **实验可复现**：语义召回固定模型版本、离线预计算、结果缓存 | 同集重跑指标一致 |
| **NFR-10** | **追踪开销**：trace 不得让批次耗时增加超过 5% | 开关 trace 对比 |
| **NFR-11** | **环有界**：`EXPAND` 环的单行调用数 ≤6 工具调用 + ≤6 模型调用；环内耗时 ≤20s | 注入“永远不 final”的假模型，断言被截断 |
| **NFR-12** | **replay 零模型**：`replay` 模式下整批 `model_calls=0`，且不发起任何网络模型请求 | 抓包 + metrics 断言 |
| **NFR-13** | **可续跑**（P1，可延后）：进程被杀后重启，同一作业可续跑且不重复计费 | kill 后重启，断言已完成行不重算 |

> NFR-13 降为 **P1**（可延后）；NFR-10 的“开销 ≤5%”作**可选验证**（只记录，不作上线门禁）。

## 9. 数据模型

全部新增表，主键 UUID（与底座一致，M2 建表时验证）。表前缀 `verify_`。

| 表 | 关键字段 |
|---|---|
| `verify_job` | id, name, status, total_rows, data_date, rule_version, created_by, created_at, finished_at, model_calls, elapsed_ms, **run_mode(fresh/replay)**, replay_of(job_id), **cancel_requested(bool)** |
| `verify_row` | id, job_id, row_no, raw_name, raw_country, verdict, reason_code, lei, matched_name, matched_jurisdiction, score, evidence(JSON), decided_at |
| `verify_decision` | id, row_id, from_verdict, to_verdict, operator_id, reason, created_at（只追加） |
| `verify_event` | id, job_id, seq, event, payload(JSON), created_at（**后置，可选**：SSE 走内存广播，事件表仅作审计） |
| **`verify_trace`** | id, row_id, step_no, **iteration**, **decided_by(rule/model)**, tool, input(JSON), output(JSON), **decision(JSON)**, **verdict_attempt(bool)**, elapsed_ms, created_at |
| **`verify_alias`** | id, raw_name, alias_name, lei, source(decision_id), created_at（**后置，M6 可选**） |

> **首期只建 4 张**：`verify_job / verify_row / verify_trace / verify_decision`。`verify_alias` 与 `verify_event` 后置，避免 M2 建表范围过大。

> `verify_trace` 是 **replay 的唯一真源**：`decided_by='model'` 的行按 `step_no` 顺序重放即可还原环内决策；`decision` 保存模型原始返回（含被拦截的调用），`verdict_attempt` 标记越权尝试。

迁移：`backend/app/alembic/versions/YYYY_MM_DD_HHMM_描述.py`，不改既有迁移。

## 10. 接口契约

前缀 `/verify`（插件目录 `module_verify` 自动映射）。

| 方法 | 路径 | 权限 |
|---|---|---|
| POST | `/verify/job` | `module_verify:job:create` |
| GET | `/verify/job/{id}` | `module_verify:job:query` |
| POST | `/verify/job/{id}/run` | `module_verify:job:run` |
| POST | `/verify/job/{id}/cancel` | `module_verify:job:cancel` |
| GET | `/verify/job/{id}/events` | `module_verify:job:query`（SSE） |
| **GET** | **`/verify/row/{id}/trace`** | `module_verify:job:query` |
| **GET** | **`/verify/job/{id}/metrics`** | `module_verify:job:query` |
| GET | `/verify/record` | `module_verify:job:query` |
| POST | `/verify/record/{id}/override` | `module_verify:record:override` |
| POST | `/verify/record/{id}/rollback` | `module_verify:record:override` |
| GET | `/verify/job/{id}/export` | `module_verify:job:export` |

SSE 事件：`job.started` / `job.cancel_requested` / `stage.entered` / `stage.left` / `expand.called` / **`agent.step`** / **`agent.tool_call`** / **`agent.loop_terminated`** / `row.decided` / `job.degraded` / `job.finished` / **`metrics.updated`**。

> **SSE 实现**：复用 `app/core/sse_manager.py` 的 `SSEConnectionManager`（进程内直发 + Redis pub/sub 跨进程广播，`notice` 已在用）。它按“用户 / 全体”路由，**没有 `job_id` 维度**，因此作业事件用 `broadcast` 推送、前端按 `job_id` 过滤；`verify_event` 表仅作审计可选，不做推流真源。`stop_sse_relays()` 在底座中定义了但未被调用，进程退出由系统回收，本期不改底座。

**运行模式**：`POST /verify/job/{id}/run` 接受可选 body `{"mode": "fresh" | "replay"}`，**立即返回 202 + job_id**（后台执行，见 §11.0 执行模型）。规则：

| 场景 | 允许的 mode | 说明 |
|---|---|---|
| 作业首次执行（无 trace） | 必须 `fresh` | 指定 `replay` → 409 `REPLAY_MISMATCH` |
| 重跑（有 trace 且日期/规则版本一致） | 缺省 `replay`，可显式 `fresh` 强制重算 | `replay` 时不调模型 |
| 重跑但 `data_date`/`rule_version` 已变 | 必须 `fresh` | 请求 `replay` → 409 `REPLAY_MISMATCH` |

> 默认值已定案：首次 `fresh`、重跑 `replay`（原 OQ-09 关闭）。

**统一响应包**：`{"code": 200, "msg": "success", "data": {...}}`（底座 `SuccessResponse`）；分页用 `PageResultSchema`（`list` + `total` + `page` + `page_size`）。

**请求 / 响应示例**

```jsonc
// POST /verify/job  (multipart: file + name)
// → data
{ "id": "8f3c…", "name": "2026-12 供应商名单", "status": "PENDING", "total_rows": 100 }

// GET /verify/job/{id} → data
{ "id": "8f3c…", "status": "DONE", "total_rows": 100, "data_date": "2026-11-30",
  "rule_version": "r3", "model_calls": 12, "elapsed_ms": 45000,
  "counters": { "AUTO": 71, "MULTI": 21, "UNABLE": 8 } }

// GET /verify/row/{id}/trace → data
{ "row_id": "a1b2…", "steps": [
  { "step_no": 1, "iteration": 0, "decided_by": "rule",  "tool": "normalize",     "elapsed_ms": 3,  "model_called": false, "output": { "name": "acme ltd" } },
  { "step_no": 2, "iteration": 0, "decided_by": "rule",  "tool": "search_entity", "elapsed_ms": 41, "model_called": false, "output": { "candidates": 0 } },
  { "step_no": 3, "iteration": 1, "decided_by": "model", "tool": "search_entity", "elapsed_ms": 52, "model_called": true,
    "decision": { "tool": "search_entity", "args": { "name": "ACME Trading Ltd", "country": "CN" } }, "output": { "candidates": 2 } }
] }

// GET /verify/job/{id}/metrics → data
{ "model_calls": 12, "elapsed_ms": 45000, "p95_row_ms": 380,
  "est_cost_cny": 0.12, "per_row_cost_cny": 0.0012 }

// SSE data:  stage.entered
{ "event": "stage.entered", "seq": 12, "job_id": "8f3c…", "payload": { "stage": "BLOCK", "at": "2026-12-01T10:00:00+08:00" } }
```

**错误码**

| HTTP | code | 场景 |
|---|---|---|
| 400 | `PARAM_INVALID` | 参数缺失或格式错 |
| 403 | `PERMISSION_DENIED` | 无对应权限码 |
| 404 | `NOT_FOUND` | 作业/行不存在 |
| 409 | `JOB_STATE_CONFLICT` | 对非 `PENDING/RUNNING` 作业执行 run/cancel |
| 409 | `REPLAY_MISMATCH` | replay 的 `data_date`/`rule_version` 与原作业不一致 |
| 422 | `IMPORT_FAILED` | 文件解析失败、缺必需列、行数超上限 |
| 500 | `INTERNAL` | 未预期异常（写审计） |

> 模型端点不可用**不抛 HTTP 错误**：作业内降级为 `UNABLE` + `MODEL_UNAVAILABLE`，接口仍 200。

## 10.5 界面需求（页面清单与交互）

| 页面 | 路由 | 关键元素 | 覆盖需求 |
|---|---|---|---|
| 作业列表 | `/verify/list` | 作业名、状态、进度、行数统计；上传入口 | FR-01、FR-09 |
| 作业详情 | `/verify/job/:id` | 时间线（SSE 实时）、metrics 卡片、进度条、**取消按钮（运行中显示）**、行结果表（筛选/分页） | FR-13、FR-15、FR-11、FR-09 |
| 行详情抽屉 | 详情页内 | trace 步骤表（工具/耗时/是否调模型/降级原因）；环内步骤标 `decided_by=model` 并显示模型原始调用参数 | FR-14、FR-17、FR-06 |
| 改判对话框 | 行右侧操作 | 目标结论 + 原因（必填） | FR-07 |
| 导出 | 详情页工具条 | 导出按钮（reviewer 及以上可见） | FR-08 |

**交互约束**：`viewer` 不显示改判/导出按钮（FR-10）；时间线断流时页面显示“连接中断，重试中”，不得静默失败；筛选条件写进 URL query 便于分享（FR-09）；取消后按钮置灰并显示“已请求取消，等待当前行结束”，直到收到 `job.finished(cancelled)`。

## 11. Agent 工作流设计

### 11.0 架构总览

**分层**

```
┌──────────────────── Vue3 管理端（§10.5）────────────────────┐
│ 作业列表 │ 作业详情（SSE 时间线） │ 行 trace 抽屉 │ 改判 │ 导出 │
└──────────────────────────┬──────────────────────────────────┘
                           │ HTTP + SSE
┌──────────────────────────▼──────────────────────────────────┐
│ FastAPI 路由层（底座提供）：RBAC 鉴权 │ 操作审计 │ 统一响应   │
│  POST /job · POST /job/{id}/run · GET /events · /trace · /metrics │
├──────────────────────────────────────────────────────────────┤
│ 作业执行器（service 层，后台任务，§11.4）                     │
│   ┌────────────────────────────────────────────────────┐    │
│   │ 行队列（并发度 4，可配置）→ 每行走一次 LangGraph 图 │    │
│   │   BLOCK → DECIDE → (EXPAND⟲ ≤1 轮) → DECIDE → EMIT  │    │
│   └────────────────────────────────────────────────────┘    │
├──────────────────────────────────────────────────────────────┤
│ 工具层（verify 自带 agent/tools.py）：search_entity · lookup_lei · verify_registration │
├──────────────────────────────────────────────────────────────┤
│ 存储：verify_job / verify_row / verify_trace / verify_decision / verify_event │
└──────────────────────────────────────────────────────────────┘
   横切：trace 采集（§11.5）· 评测 · 成本计量 · HITL 改判
```

**数据流（一行从头到尾）**

```
CSV 行 → verify_job(PENDING) → run(202) → 执行器取行
   → 归一 → trace(decided_by=rule) → verify_row(verdict) → verify_event(SSE)
   → 结果页 / 导出 CSV（读 verify_row）
```

**执行模型**

| 项 | 取值 | 说明 |
|---|---|---|
| run 语义 | **202 + job_id，后台执行** | 不阻塞 HTTP；进度由 SSE/轮询给 |
| 执行载体 | **`BackgroundTasks` + `asyncio.Semaphore(row_concurrency)`** | 后台任务不占请求线程，信号量控行级并发；底座 APScheduler 是定时触发语义（已被 cronjob 封装 + 分布式锁），不适合行队列，**不复用**（OQ-10 关闭）。多 worker 时靠 DB 行状态 + `row_id + run_mode` 幂等跳过兜底 |
| 行级并发 | `row_concurrency = 4`（配置项） | 100 行 ≤60s 的前提；串行演示时可调 1 |
| 事务边界 | 每行独立事务 | 单行失败不连累批次（NFR-03） |
| 幂等 | 同 job 重复 run：按 `row_id + run_mode` 跳过已完成行 | 防重复计费；重启后可续跑 |
| 背压 | 有界队列（并发度 × 2），满则暂停取行 | 防止全量读入内存 |

**横切关注点挂点**

| 关注点 | 挂在哪 | 证据 |
|---|---|---|
| trace | 编排层每个工具/模型步 | `verify_trace`（§9） |
| 评测 | 离线脚本读 `verify_row` + 标注集 | `eval/`（§12） |
| 成本 | 编排层模型调用计数 + token 用量 | `verify_job.model_calls`（§10） |
| HITL | 改判接口 + 按钮级权限 | `verify_decision`（§9） |

**图定义**：LangGraph `StateGraph`；节点 `BLOCK / DECIDE / EXPAND / EMIT`；条件边 `DECIDE→EXPAND`（候选不足）、`EXPAND→BLOCK`（有新候选）、`DECIDE→EMIT`（候选充足）；跨阶段状态仅 `rows / stage / needs_expand / counters / budget / replay`；语义召回开关 `matcher.semantic_enabled=false`（FR-16，默认关，只影响召回不影响判定）。

**与底座既有 AI 模块的边界**（两套引擎各自独立，零共享代码）

```
┌─ 底座既有（不改）──────────────┐    ┌─ 本项目新增 ─────────────────┐
│ modules/ai/chat（agno 2.5.8）  │    │ plugin/module_verify          │
│  Agent / Team + 会话存储        │    │  LangGraph 图 + 后台执行器      │
│  db: agno Async{SQLite,MySQL,  │    │  db: SQLAlchemy（同一主库）     │
│      Postgres}Db               │    │  tools: agent/tools.py（自带） │
└────────────────────────────────┘    └───────────────────────────────┘
          零共享代码：不 import agno，不改 ai/tools/registry.py
```

- `verify` **不 import agno**，agno 只服务 chat 会话与知识库。
- 两边共用同一主库（MySQL/Postgres/SQLite），但各写各的表：agno 写会话表，verify 写 `verify_*`。
- **无共享工具面**：`ai/tools/registry.py` 只是 chat 的只读工具清单（`build_readonly_tools()` 硬编码 3 个），verify 的 `search_entity / lookup_lei / verify_registration` 写在 `agent/tools.py`；后续若真要共用，再抽独立模块，本期不做。

**设计规则（分层不变式）**

- 业务逻辑不进 controller；ORM 对象不出接口（§13）。
- 编排层只依赖工具层接口，不直接依赖底座 ORM。
- 行列结果只由 `DECIDE` 产出；模型只能在 `EXPAND` 里产候选（§11.1）。

### 11.1 `EXPAND` 阶段：受限 tool-calling 环

`EXPAND` 不是“一次补名调用”，而是**有界的 tool-calling 环**：模型在环内自主决定调哪个工具、传什么参数，直到拿到可用候选或触发终止条件。

```
BLOCK ──候选不足──► EXPAND ⟲ ──有新候选──► BLOCK ──► DECIDE
                     │
                     └──终止且无候选──► UNABLE
```

**环内协议**（模型每步只允许返回两种结构之一，其余丢弃并计违规）

```jsonc
{ "tool": "search_entity", "args": { "name": "ACME 贸易", "country": "CN" } }   // 调工具
{ "final": true, "reason": "no_more_variants" }                                  // 主动结束
```

| 约束 | 取值 | 越界行为 |
|---|---|---|
| 工具白名单 | `search_entity`、`lookup_lei`、`verify_registration` | 非白名单调用**不执行**，记 `rejected_call`，继续下一步 |
| 最大步数 | `max_agent_steps = 6` | 达上限 → 终止，已有候选则进 `MULTI`，无候选则 `UNABLE` |
| 单行超时 | `agent_row_timeout_ms = 20000` | 超时 → 终止 + `AGENT_TIMEOUT` |
| 单行 token 预算 | `agent_row_token_budget = 4000` | 超预算 → 终止 + `AGENT_BUDGET_EXHAUSTED` |
| 重复调用 | 同一 `(tool, args)` 出现第 2 次 | 直接终止 + `AGENT_LOOP_DETECTED` |
| 输出校验 | 不合协议的返回 | 丢弃 + `AGENT_OUTPUT_INVALID`；连续 2 次违规即终止 |
| **越权判定** | 返回中含 `verdict` / `AUTO` 等结论字段 | **字段丢弃**，记 `verdict_attempt`，判定仍由 `DECIDE` 规则给 |

**终止条件（任一命中即退出）**：模型返回 `final`；候选数达标（≥1 且最高分 ≥ 阈值）；步数/超时/token/重复调用触发；连续 2 次输出违规。

**每步落库** `verify_trace`（新增字段见 §9）：`iteration`、`decided_by='model'`、`tool`、`input`、`output`、`elapsed_ms`、`verdict_attempt`。SSE 同步推 `agent.step` / `agent.tool_call`（见 §10）。

**结果去向**：环内产出的候选**一律只进 `MULTI`**，绝不进 `AUTO`；环内不写结论字段。

### 11.2 可复算怎么保住：fresh / replay 双模式

模型参与的环天然不可复算，所以把“可复算”落在 **replay** 上：

| 模式 | 行为 | 可复算 |
|---|---|---|
| `fresh`（首次跑） | 调模型，逐步决策写入 `verify_trace` | ❌ 不保证（但全程可审计） |
| `replay`（重跑） | **不调模型**，按 `verify_trace` 记录的决策序列重放工具调用 | ✅ 同输入 + 同数据日期 + 同规则版本 → 字段级一致（排除 `id`/时间戳） |

- 重跑默认走 `replay`；`replay` 时 `model_calls` 必须为 0（写入 metrics，可被验收断言）；
- `replay` 期间若数据源版本变化（`data_date` 不符）→ 拒绝 replay，降级为 `fresh` 并标记 `replay_mismatch`；
- 这条是 NFR-01 的修订依据：**NFR-01 只对 `replay` 成立**，`fresh` 的保证是“可审计”而非“可复算”。

### 11.3 外层重入上限（防止“环套环”）

§11.1 只管**环内**步数；`EXPAND → BLOCK → DECIDE` 如果候选仍不足，**会再次进入 `EXPAND`**，这一层必须有独立上限，否则单行可能无限重入。

| 参数 | 取值 | 语义 |
|---|---|---|
| `max_expand_rounds` | **1**（可配到 2） | 首期只允许重入 1 轮（即最多 2 次 `DECIDE`），压测后再按需放宽 |
| `max_agent_steps` | 6 | **每轮**环内步数（§11.1） |
| `max_tool_calls_per_row` | **12** | 单行工具调用总上限（跨轮累计） |
| `agent_row_timeout_ms` | 20000 | 单行总超时（跨轮累计，不重置） |

- 达 `max_expand_rounds` 仍有候选但分数不足 → 落 `MULTI`（交人工）；
- 达上限且完全无候选 → `UNABLE` + `EXPAND_LIMIT_REACHED`（§4.5）；
- 超时/工具调用超限与环内同类处理：终止该行，不影响其他行（NFR-03）。

### 11.4 取消与超时如何贯穿到环内

`POST /cancel` 不能只改数据库状态——正在跑的环必须能被真正叫停。

**取消协议（协作式）**

1. `cancel` 请求写 `verify_job.cancel_requested = true` 并推 SSE `job.cancel_requested`；
2. 执行器在**三个检查点**读该标志：取新行前、每轮 `BLOCK` 前、**每次工具调用前**；
3. 命中即停止取新行、当前行标记 `CANCELLED`（已产生的 trace 保留）；
4. **在途的模型调用不强行 kill**，设置 `agent_row_timeout_ms` 上限后等待其返回，返回结果丢弃、不再发起后续调用；
5. 在途调用全部落定后，作业状态 `RUNNING → CANCELLED`，SSE 推 `job.finished(reason=cancelled)`。

**为什么不在环中间直接抛异常**：LangGraph 的图状态需要干净退出才能保证 `verify_trace` 完整（replay 依赖它）；强杀会留下半条 trace，重跑时 replay 会错位。

**超时的三层**

| 层 | 参数 | 触发后 |
|---|---|---|
| 单次工具调用 | `tool_timeout_ms = 5000` | 该次调用失败，计入 `rejected_call`，继续 |
| 单行 | `agent_row_timeout_ms = 20000` | 该行终止，`AGENT_TIMEOUT` |
| 作业 | `job_timeout_ms`（默认 30 min） | 整体取消，剩余行 `UNABLE` + `JOB_TIMEOUT` |

### 11.5 trace 写入策略

`verify_trace` 是 replay 的唯一真源。每步同步写一条会放大事务次数，因此**按行缓冲、行结束前一次性写入**（首期不做跨行异步批量）：

| 项 | 取值 | 理由 |
|---|---|---|
| 缓冲粒度 | 每行一个 buffer（≤6 步） | 行内顺序天然有序 |
| 写入时机 | 行进入 `EMIT` 前一次性写该行 trace（行独立事务） | 与 NFR-03 的单行事务边界一致 |
| 失败处理 | 重试 1 次；仍失败 → 该行 `UNABLE` + `TRACE_WRITE_FAILED`，不静默丢 | trace 缺失等于 replay 不可用 |
| 顺序保证 | 按 `(row_id, step_no)` 写入，`step_no` 由编排层单调递增 | replay 按此排序重放 |
| 不做 | 跨行异步批量缓冲、5% 开销门禁 | 100 行规模下单行写入已足够；NFR-10 降为可选验证 |

**测法（NFR-10，可选）**：同一批 100 行，开关 trace 采集各跑一次，记录批次耗时差异（只记录，不设门禁）。

## 12. 集成方式与改动边界

采用底座**插件自动发现**（`app/core/discover.py`）：扫描 `app/plugin/module_*/**/controller.py`，`module_xxx → /xxx`，`controller.py` 顶层 `APIRouter` 实例自动注册。

```text
backend/app/plugin/module_verify/
├── __init__.py
├── controller.py
├── schema.py
├── crud.py
├── service.py
├── executor.py   ← 后台执行器：行队列、并发度、取消检查点（§11.0/§11.4）
├── model.py
├── eval/        ← 评测与出数脚本（M6 可选）
└── agent/       ← LangGraph 图、有界环（§11.1）、tools.py（自带工具）、replay、trace 记录
```

插件目录要求：每级含 `__init__.py`；目录名合法标识符；`controller.py` 顶层定义 `APIRouter`。

> **注意**：机制已在 [discover.py](file:///d:/WorkSpace/agent-platform/backend/app/core/discover.py) 中，但当前 `app/plugin/` 下只有 `__init__.py`、**没有任何模块样例**。M1 先用一个只暴露 `/verify/ping` 的空插件做探针，再写业务代码。

| # | 路径 | 类型 | 原因 | 状态 |
|---|---|---|---|---|
| 1 | `docs/PROJECT-PLAN.md` | 新增 | 本文件 | ✅ |
| 2 | `app/plugin/module_verify/**` | 新增 | 业务模块，含 `agent/tools.py` 自带工具 | 待办 |
| 3 | `app/alembic/versions/*_verify_tables.py` | 新增 | 建表（首期 4 张） | 待办 |
| 4 | `app/alembic/versions/*_verify_menu.py` | 新增 | 菜单/权限数据（照 `workflow_p0_menus` 先例，`component_path=module_verify/...`） | 待办 |
| 5 | `frontend/web/src/views/module_verify/**` | 新增 | 核对台/时间线/metrics 页面 | 待办 |
| 6 | `frontend/web/src/api/module_verify/**` | 新增 | 接口封装 | 待办 |
| 7 | `app/modules/ai/tools/registry.py` | **不改** | 只是 chat 的只读工具硬编码清单，不是注册表；verify 自带工具 | — |
| 8 | `app/modules/ai/chat/**`、`app/config/setting.py`、数据库连接 | **不改** | 与 verify 零共享代码；复用同一主库，verify 表走自己的迁移 | — |

## 13. 开发规范

**模块分层**：`model.py`（模型）/ `schema.py`（入参出参）/ `crud.py`（数据访问）/ `service.py`（业务与事务）/ `controller.py`（路由鉴权）。业务逻辑不得进 controller，ORM 对象不得直接出接口。

**路由与响应**：`APIRouter(route_class=OperationLogRoute, ...)` 自动审计；`Security(get_current_user)` / `Security(AuthPermission([...]))`；统一 `SuccessResponse(data=..., msg=...)`，分页 `PageResultSchema`。

**迁移**：`alembic revision --autogenerate` + `alembic upgrade head`；不改既有迁移；必须给 `downgrade`。

**生成器**：`app/modules/generator/gencode/` 先生成 CRUD 五件套，再改 `service`/`controller` 业务部分。

**质量门禁**：`ruff check`、`ruff format --check`、`mypy`、`pytest`；前端 `npm run lint && npm run build`；Conventional Commits。

**前端**：页面入 `frontend/web/src/views/module_verify/`，接口封装 `src/api/module_verify/`（对齐底座的 `module_*` 目录约定与菜单 `component_path`）；状态 Pinia；不引第二套 UI 库。

## 14. 部署与回滚

- 本地：`docker compose -f docker/docker-compose.yaml up -d`
- 公网：`deploy.sh` + 域名 + HTTPS（`docker/nginx/`）
- 回滚：镜像按 tag 回退；迁移必须有 `downgrade`；审计数据只追加不回滚
- 凭证：只走 `.env`（gitignore）

## 15. 风险与对策

| 风险 | 影响 | 对策 |
|---|---|---|
| 底座升级破坏插件 API | 业务模块失效 | 锁 v3.4.1；升级前分支验证 |
| 模型端点不可用 | 大批 UNABLE | 降级 + 原因码 + 内网网关切换 |
| 导入规模过大（>10 万行） | 内存与耗时 | 分页处理 + 行数上限 |
| 误判（错配） | 合规事故 | 注入集测错配=0；候选溢出降级 |
| 权限配置遗漏 | 越权改判 | 权限与按钮绑定 + 403 测试 |
| 名单隐私 | 泄露 | 只发 `{公司名, 国家}`；导出需 reviewer |
| **堆技术但答不上取舍** | 面试反噬 | 每个技术点必须带对照数据或明确不做理由（§20 必答问题逐个准备） |
| **环失控（步数/成本爆炸）** | 单行耗时与 token 超预算，拖垮批次 | 硬上限 6 步/20s/4000 token + 环检测；NFR-11 用假模型压测 |
| **模型越权改判** | 合规事故（绕过规则放行） | 环内丢弃一切结论字段；判定只由 `DECIDE` 规则产出；`verdict_attempt` 计数进审计 |
| **replay 与 fresh 结果不一致** | 可复算承诺失效 | `verify_trace` 为唯一真源；replay 断言 `model_calls=0`；日期/规则版本不一致即拒 |

## 16. 假设与依赖

| 项 | 假设 | 变化影响 |
|---|---|---|
| 数据源 | GLEIF 全量快照可离线获取 | 索引重建、基线变化 |
| 模型 | OpenAI 兼容端点 | 仅改环境变量 |
| 底座 | v3.4.1，插件发现可用 | 需改集成方式 |
| 运行时 | Python 3.12，三库任一 | 驱动与迁移验证 |
| 规模 | 单次导入 ≤ 1 万行 | 并发与分批策略 |

## 17. 开放问题

| 编号 | 问题 | 待定 |
|---|---|---|
| OQ-01 | 角色命名 `reviewer/viewer` 还是中文语义 | 待确认 |
| OQ-02 | 表前缀统一 `verify_` | 待确认 |
| OQ-03 | 前端菜单注册：数据迁移写菜单表 vs 插件前端约定 | M1 探针验证（已有 `workflow_p0_menus` 先例，按 `component_path=module_verify/...` 写） |
| OQ-04 | 工具注册能否做成注册式扩展，避免改 `ai/tools/registry.py` | **已关闭**：verify 工具自带，不改 registry |
| OQ-05 | 语义召回默认开关（关闭=保守，开启=指标好看） | 实验后定 |
| OQ-06 | 评测样本量（L1/L2/L3 各多少行） | 出数前定 |
| OQ-07 | 验收阈值（一致率 95%、SSE ≤2s、误差 ≤5%） | 首次评测后定 |
| OQ-08 | 环上限（6 步 / 20s / 4000 token）与工具白名单是否够用 | M4 压测后定 |
| OQ-10 | 行级并发度 4 与 `BackgroundTasks` 是否够（大文件时是否要独立 worker） | **已关闭**：首期 `BackgroundTasks` + `Semaphore(4)`；多 worker 靠 DB 幂等兜底 |

## 18. 验收标准

**主链路（3 分钟点通，覆盖全部 P0 需求）**

| 编号 | 步骤 | 覆盖 | 通过判据 |
|---|---|---|---|
| **A0** | 空插件探针 + 一条菜单迁移 | OQ-03 | `/verify/ping` 可达，菜单出现，`component_path` 生效 |
| A1 | 登录 → 进入「名单核验」 | FR-10 | 菜单可见，`viewer` 无改判按钮 |
| A2 | 上传 100 行（含脏行） | FR-01 | 导入成功，坏行有原因码 |
| A3 | 看行结果 | FR-02、FR-04 | 三档齐全；抽 50 行一致率 ≥95%；重跑字段级一致（排除 `id`/时间戳） |
| A4 | 注入集跑批 | FR-03 | 错配计数 = 0 |
| A5 | 构造候选不足的行使模型补名 | FR-05 | 该行落 `MULTI`，AUTO 计数 = 0 |
| A6 | 观察时间线 | FR-13 | 阶段切换 ≤2s 事件到达，序列完整（`SSEConnectionManager` 广播，前端按 `job_id` 过滤） |
| A7 | 点开任意行看 trace | FR-14 | 字段齐全；UNABLE 行有原因码 |
| A8 | 看 metrics | FR-15 | 调用次数/耗时/P95/单条成本齐备 |
| A9 | 改判一行 → 留痕 → 回滚 | FR-07 | 决策表有记录，回滚生效 |
| A10 | 导出 CSV | FR-08 | 列头与契约一致，Excel 不乱码 |
| A11 | 筛选 + 翻页 | FR-09 | 1000 行 P95 ≤300ms |
| A12 | viewer 直调改判接口 | FR-10 | 返回 403 |
| A13 | 运行中取消作业 | FR-11、§11.4 | 按钮置灰提示；在途调用返回后 `model_calls` 不再增长；终态 `CANCELLED` |
| A14 | 断网/摘凭证跑一批 | FR-06 | 出 `MODEL_UNAVAILABLE`，作业不中断 |

**附加验证（离线脚本，不进演示）**

| 编号 | 步骤 | 覆盖 | 通过判据 |
|---|---|---|---|
| A15 | 语义召回开关各跑一次 | FR-16 | 出对比表；关闭时零向量调用 |
| A16 | 改 YAML 调预算后重跑 | FR-12 | 不重启生效 |
| **A17** | 注入「永不 final」的假模型 + 非白名单工具调用 | FR-17、NFR-11 | 第 6 步被截断；非白名单 0 次执行；越权 verdict 0 次生效 |
| **A18** | 同一作业跑 fresh 一次、replay 一次 | FR-18、NFR-12 | replay 的 `model_calls=0`，结果与 fresh 字段级一致（排除 `id`/时间戳） |
| **A19** | 跑批中途 kill 进程后重启并续跑 | NFR-13 | 已完成行不重算，trace 条数不变 |

## 19. 里程碑

| 阶段 | 内容 | 完成标志 | 预估 |
|---|---|---|---|
| **M0** | （可选）选型对照：Dify/扣子 版与 LangGraph 版各 1 条链路，只产一页结论 | 结论页；不做也可，面试口述用 | 0–0.5 天 |
| M1 | **探针**：空插件 + 一条菜单迁移 + viewer 403 + SSE 广播复用 | `/verify/ping` 可达、菜单可见、403 生效（A0） | 0.5 天 |
| M2 | 领域内核（归一/判定/相似度）+ 首期 4 张表 + 生成器 CRUD + 单测 | 领域测试绿，迁移可升降 | 1 天 |
| M3 | 上传 / 列表筛选 / 导出 / 改判留痕与回滚 | 100 行端到端跑通（A2、A3、A9–A11） | 1.5 天 |
| M4 | LangGraph 图 + trace 落库 + 有界环（FR-17）+ replay 重放 + metrics + 降级 | FR-14/15/17/18、A5/A7/A8/A14/A17 | 2 天 |
| M5 | 前端详情页（先轮询，再切 SSE）+ 按钮级权限 | FR-13/10、A1/A6/A12 | 1 天 |
| M6 | （可选）评测报告（FR-03）、别名记忆、语义召回（FR-16）、配置化（FR-12）、续跑（NFR-13） | A15/A16/A18/A19 | 1–2 天 |
| M7 | 公网部署 | 域名可访问 | 0.5 天 |

> 主线（M1–M5）≈ 6 天，可覆盖全部演示画面；M6 是可延后的加分项，M0 不做也不影响交付。

## 20. 面试演示脚本与必答问题

**3 分钟演示（按顺序点，不跳步）**

| # | 动作 | 讲什么 |
|---|---|---|
| 1 | 上传 100 行含脏行 | 逐行容错，坏行有原因码 |
| 2 | 点「运行」→ 202 | 为什么异步 + 行级并发 4 |
| 3 | 时间线滚动 | 阶段事件推送（SSE，复用底座连接管理） |
| 4 | 点一行看 trace | 哪步规则、哪步模型、耗时、降级原因 |
| 5 | 打开一条候选不足的行 | 有界环：白名单 / 6 步 / 越权 `verdict` 被丢弃 |
| 6 | 看 metrics | 调用次数、P95、单条成本 |
| 7 | 改判 → 留痕 → 回滚 | 可审计 |
| 8 | 换 `viewer` 登录 | 按钮消失、接口 403 |

**必答问题（每个都要有数字或明确的不做理由）**

1. 为什么不用 agno 编排？→ 环内约束必须落到代码；JD 点名 5/15；agno 继续管聊天，不推翻。
2. replay 能复算什么、不能复算什么？→ 只对 `replay` 成立；`fresh` 只保证可审计；比较口径是字段级（排除 id/时间戳）。
3. 环为什么是 6 步 / 20s / 4000 token？→ 最坏路径估算 + A17 假模型压测截断。
4. 单行事务与并发 4 怎么来的？→ 100 行 ≤60s，单行 P95 × 4 的余量。
5. 为什么不把向量检索做进主链路？→ 与可复算冲突，只做默认关闭的对照实验（FR-16，P2）。
