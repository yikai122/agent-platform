# 07 前端架构与页面

> 来源：HLD §4.4；LLD §16、§17。
> 上位：[architecture.md](../architecture.md)｜相关：[UI-ENGINEERING-SPEC.md](../UI-ENGINEERING-SPEC.md)｜索引：[README.md](./README.md)

---

## 1. 前端架构（管理端）

| 层 | 落点 | 职责 |
|---|---|---|
| 页面 | `views/module_verify/**` | 作业、详情、Trace、问答、评测、迭代、文档、演示入口 |
| 组合式 | `useTable / useCrudDialog / useImportExport` | 列表分页、弹窗表单、导入导出；不复制页面逻辑 |
| 状态 | Pinia 按域拆分（用户/权限/字典/主题） | 只放跨页共享状态；页面态与 SSE 连接留在页面组件 |
| 路由 | 底座菜单下发 + `route_name` | 守卫校验 token 与权限点；`v-hasPerm` 只控显隐，不替代后端鉴权 |
| 接口 | `api/module_verify/**` | 统一信封、错误码、SSE 地址；不直连模型或数据库 |
| 构建 | Vite + TS + Element Plus | `pnpm type-check`、`pnpm test`、`pnpm build:prod`；i18n 中英双份；token 单一来源 |

约束：

- 不修改底座布局、路由注册与权限内核；新增页面只进 `views/module_verify`；
- SSE 页面实现 `onActivated/onDeactivated`，切页断开、回来按需恢复；
- 表格/表单/弹窗优先复用底座组件，不另起一套交互；
- 演示入口与 P2 预留页由开关控制，关闭时不渲染。

---

---

## 2. 前端页面与组件（对齐 SKILL.md §4）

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

### 2.1 菜单与页面落地规则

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
- UI：遵循 `docs/UI-ENGINEERING-SPEC.md`（布局、表格、空态、弹窗、可访问性）；视觉气质与品牌色以 `docs/DESIGN-SPEC.md` 为准。

前端统一使用 `v-hasPerm` 控制按钮显隐；错误态至少覆盖 403/404/429/超时/降级/SSE 断流。

---

---

## 3. 演示种子与只读账号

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
