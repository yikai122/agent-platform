# 测试与验收方案

> 状态说明：本文件是目标设计（未实现）。当前实现进度以 [PLAN.md](../PLAN.md) 为准。

| 项 | 内容 |
|---|---|
| 文档编号 | AGP-TEST-001 |
| 版本 | v4.5 |
| 状态 | 评审稿 |
| 日期 | 2026-12-02 |
| 上游 | [requirements.md](../requirements.md)、[architecture.md](../architecture.md)、[design/README.md](../design/README.md) |
| 参考 | [PLAN.md](../PLAN.md)、仓库根 `SKILL.md` §11 |

> v4.5：补执行器崩溃恢复与 trace 逐步持久化用例，验收命令对齐 PLAN。
> v4.4：补行状态机、失败分类、幂等、SSE 续传、遥测、迁移与评测协议用例，新增 AC-31。
> v4.3：补行级重试与作业级 retry_of 用例、重试可见性与 AC-30。
> v4.2：版本对齐 architecture/design；工程规范检查清单在本节唯一维护；无验收口径变更。
> v4.1：补 A/B、RAG 目标、demo 可见性、压测工具与 AC-29；演示自证改为 5/5。
> v4.0：按中小公司岗位口径重排重心。新增效果迭代用例（§9.1）、文档 RAG 与 MCP 用例（§8.3、§9.2）、Agent 能力矩阵与工具集用例（§7）、迭代工作台与知识文档页用例（§13）；治理扩展用例收敛，细节见 requirements 附录 A。本文按测试设计方法和能力域组织，不按优先级组织。
> v3.0：按脚手架 `SKILL.md` §11 测试规范与仓库工程规范重构；优先级、阶段与排期见 [PLAN](../PLAN.md)。
> 验收只认“可复现的证据”：接口、trace、报告、评测报告；不认口头描述，不认伪造/估算指标。

---

## 1. 测试原则

1. **证据优先**：每个结论必须能回到接口响应、trace、数据清单、评测报告或页面记录；
2. **真实数据**：主链路与评测使用真实模型/嵌入/数据；mock 只用于单测；
3. **可复现**：同数据、同版本、同种子可复跑；
4. **不伪造**：token、成本、P95、准确率不得估算冒充；
5. **按工程规范**：用例设计遵循 `SKILL.md` §11.1 六类，不按优先级组织。

---

## 2. 环境与命令

```powershell
cd backend
uv run pytest -q
uv run pytest --cov=app --cov-report=term-missing
uv run ruff check app/plugin/module_verify/
```

- 环境安装与依赖同步由维护者按需执行，不作为自动验收步骤；验收不运行会改写锁文件的 `uv sync`；
- 迁移：`uv run main.py revision -m "说明"` → `uv run main.py upgrade --env=dev`；降级用 `uv run alembic downgrade -1` 验证；
- 集成测试使用 PostgreSQL 16 + pgvector；单元测试默认 SQLite，向量相关用例需使用替身列或显式跳过；
- 前端（`frontend/web`）门禁以 [PLAN §4](../PLAN.md#4-质量门禁) 为准：`pnpm type-check`、`pnpm test`、`pnpm build:prod`；`pnpm lint` 含 `--fix/--write`，仅作按需格式化，不作为纯验收命令；
- 评测：`uv run python -m app.plugin.module_verify.eval.run_eval`（路径以实现为准）；
- 测试数据统一 `e2e_` 前缀，用例结束自行清理；测试库单独创建，不写生产库；
- 主链路/评测使用真实模型与真实数据；mock 仅限单测；
- 开发期测试不得依赖 Docker/Compose 临时改造；部署配置在功能开发完成后统一落地（见 `AGENTS.md`）。

---

## 3. 工程规范符合性（对齐 SKILL.md）

> 本节是工程规范检查清单的唯一真源；requirements §5.7 与 architecture.md §1.1 只引用，不重复维护。

| 规范域 | 判据 | 依据 |
|---|---|---|
| 后端模块 | `controller.py/service.py/crud.py/model.py/schema.py` 固定文件划分；模块根 `plugin.toml`；不改脚手架核心 | `SKILL.md` §3 |
| 分层与依赖 | `controller → service/executor → agent/eval → adapters → kernel`；禁止反向 import | `SKILL.md` §3 + design/00-architecture.md |
| 内核纯度 | `kernel/` 只依赖标准库与自身；禁止 `fastapi/sqlalchemy/httpx/app.*`；由 `tests/test_module_verify_arch.py` 守卫 | design/00-architecture.md §1.3 |
| 路由 | 插件由 `app/core/discover.py` 自动挂载；不改 `app/api/v1/routers.py` | `SKILL.md` §3 + 仓库插件机制 |
| 响应/异常 | `SuccessResponse` + `ResponseSchema[T]`；业务错误 `CustomException`；参数校验 422 | `SKILL.md` §3 |
| 权限 | 控制器 `Security(AuthPermission([...]))`；前端 `v-hasPerm`；前后端标识一致 | `SKILL.md` §3/§4 |
| 数据库 | 改 model 必须生成并执行 Alembic 迁移；菜单/按钮权限幂等迁移 | `SKILL.md` §3/§5 |
| 前端 | `api/module_verify/` + `views/module_verify/`；优先 `useTable`/`FaTable`/`useCrudDialog`/`useImportExport`；i18n 双份 | `SKILL.md` §4 |
| 前端资源 | SSE/定时器等副作用实现 `onActivated/onDeactivated`；缓存单层，不加 `:max` | `SKILL.md` §4/§7 |
| 测试设计 | 等价类、边界值、输入域、正交组合、接口、UI 六类 | `SKILL.md` §11.1 |
| 测试数据 | `e2e_` 前缀；测试后清理；不写真实密码/密钥 | `SKILL.md` §11.3 |
| 时间/Excel | UTC 入库；接口/页面按 `settings.TIMEZONE`；Excel 导出前 aware datetime 转 naive | `SKILL.md` §12 |
| 验证命令 | 以 `PLAN.md` §4 为准：`uv run pytest`、`uv run ruff check app/plugin/module_verify/`、`pnpm type-check`、`pnpm test`、`pnpm build:prod` | `PLAN.md` §4 |
| 部署产物 | 源码修复后必须重建 dist 并同步；开发期不改 Docker 配置 | `SKILL.md` §9 + `AGENTS.md` |

> **门禁取舍**：当前只保留一条自动门禁——内核纯度（`tests/test_module_verify_arch.py`）。完整分层检查需要引入 `import-linter`，等 `agent/` 模块超过 10 个文件后再评估；抽象只在已有第二实现处引入（如 `ReferenceDataAdapter`），不为单插件维护额外架构治理成本。

---

## 4. 测试设计方法（SKILL.md §11.1）

### 4.1 等价类

- 合法/非法/空值/null/格式错误；
- 公司名：正常、空、超长、特殊字符、纯英文、纯中文、中英混写；
- 国家/辖区：合法、非法、空、与名称冲突；
- 工具参数：合法、缺字段、类型错误、超上限。

### 4.2 边界值

- `page_no`、`page_size` 的 min-1/min/min+1/max-1/max/max+1；
- 单文件 10MB、单次 1 万行、候选上限 50、步数 6、token 4000、超时 20s；
- 工具调用次数 12、计划步数 3。

### 4.3 输入域

- 类型、长度、枚举、关联字段、状态流转；
- `verdict`、`reason_code`、`candidate_source`、`review_status` 的枚举；
- 角色 × 状态、数据分级 × 导出、工具权限 × 调用。

### 4.4 正交组合

- 角色 × 作业状态 × 行状态；
- 模型可用/不可用 × 工具正常/超时/错误；
- 语义召回开/关 × 索引可用/不可用；
- 版本一致/不一致 × replay 成功/失败。

### 4.5 接口

- 正常路径、非法输入、越权、重复提交、批量部分失败；
- 每个新增接口至少成功/参数校验/未登录或无权限三路径；
- 模型不可用不返回 5xx；数据版本缺失返回 409 或行级降级。

### 4.6 UI

- 空值校验、成功创建、按钮/弹窗/下拉真实交互；
- viewer 不渲染改判/导出/配置；
- SSE 断流提示、重连、页面切换清理；
- 数据版本标识可见；评测报告页可导出。

---

## 5. 覆盖矩阵

| 能力域 | 需求编号 | 测试章节 | 关键证据 |
|---|---|---|---|
| 业务闭环 | FR-BIZ-01~14 | §6 | 导入记录、行结果、导出、replay 报告、重试与 retry_of 记录、幂等记录 |
| Agent 运行时 | FR-AGT-01~11 | §7 | trace、终止原因、越权计数、工具调用记录、能力矩阵指标 |
| 规划 | FR-PLAN-01~03 | §8.1 | 计划 trace、replay |
| 记忆 | FR-MEM-01~06 | §8.2 | 记忆审计、TTL/撤销、replay |
| RAG | FR-RAG-01~10 | §8.3 | 检索报告、引用、索引版本、文档问答 |
| 效果迭代 | FR-ITER-01~07 | §9.1 | badcase 记录、改动登记、回归与对比报告、A/B 结果 |
| MCP | FR-MCP-01~04 | §9.2 | 契约、鉴权、限流、审计、隔离 |
| 数据真实性/评测 | FR-DATA-01~06、FR-EVAL-01~09 | §10 | 数据清单、评测报告、消融、失败注入 |
| 治理/权限/网关 | FR-GOV-01~07、FR-IAM-01/03/05/06/07、FR-GW-01~04 | §11 | 版本快照、403、网关降级、对账 |
| 人机协同/可观测 | FR-HITL-03、FR-OBS-01/02/04/05 | §12 | 改判记录、审计、指标、对账 |
| 集成/部署 | FR-INT-01/02/03/06 | §11 | 启动、迁移、回滚、换源 |
| 界面 | FR-UX-01/02/03/05/06/07/09/10/11/12/13 | §13 | 页面验收记录、权限截图、错误态、迭代报告、知识文档页、演示路径 |
| 非功能 | NFR-SEC/PERF/REL/COST/COMPAT/MAINT/COMPL | §14、§3 | 性能、可靠性、工程规范符合性 |

> 设计预留项（FR-GOV-02、FR-IAM-02、FR-IAM-04、FR-HITL-01、FR-HITL-02、FR-HITL-04、FR-OBS-03、FR-SHD-01、FR-SHD-02、FR-SHD-03、FR-UX-04、FR-UX-08、FR-INT-04、FR-INT-05）不进入本期覆盖矩阵，只做 §17 未暴露校验。

---

## 6. 业务闭环用例

| 用例 | 覆盖 | 判据 |
|---|---|---|
| 导入与建作业 | FR-BIZ-01 | 100 行含脏数据跑通；坏行有原因码；超限拒绝；重复行不静默丢弃 |
| 三档判定 | FR-BIZ-02 | 固定种子分层抽 50 行；两人独立判定+第三人裁决；一致率 ≥95% |
| 错配红线 | FR-BIZ-03 | 注入集 ≥100 条；错配 = 0；非 lexical 候选 0 次 AUTO |
| 可追溯 | FR-BIZ-04 | 规则/数据来源/数据版本/数据集版本/索引版本齐全；replay 排除 id/时间戳/动态计量后字段级一致 |
| 改判/回滚 | FR-BIZ-05 | 原因必填；并发乐观锁；回滚只新增；历史不物理删除 |
| 导出 | FR-BIZ-06 | BOM、固定列含依据字段；编码正确；权限生效 |
| 筛选分页 | FR-BIZ-07 | 1000 行 P95 ≤300ms |
| 取消/重跑/续跑 | FR-BIZ-08 | 取消后不新增外部调用；重启续跑不重复计费 |
| SSE | FR-BIZ-09 | 事件清单齐全、顺序正确、阶段 ≤2s、完整率 100% |
| Trace/Replay | FR-BIZ-10 | `step_no/phase/tool/tool_version/tokens/termination_reason` 齐全；replay 零外部调用 |
| 成本计量 | FR-BIZ-11 | 按 token 单价+工具/嵌入成本计算；与账单/用量误差 ≤5% |
| 行级重试 | FR-BIZ-12 | 429/超时/工具错误重试成功；`attempt_no=2`；trace 保留两次尝试；成本按 attempt 计入 |
| 不可重试失败 | FR-BIZ-12 | `NO_CANDIDATE/LOW_CONFIDENCE/INPUT_NAME_MISSING` 仅 1 次，不重试 |
| 重试耗尽 | FR-BIZ-12 | 达到 `max_attempts` 后 `UNABLE` + 最后原因码；不再发起调用 |
| 重试预算 | FR-BIZ-12 | 重试不重置 20s/4000 token；预算不足不重试 |
| 作业级恢复 | FR-BIZ-13 | 作业无法继续的基础设施失败且 0 已完成行 → 新 job `retry_of`；最多 2 次；旧 trace 保留；进程重启不触发 |
| 有已完成行 | FR-BIZ-13 | 不自动重试；走人工重跑/续跑 |
| 行状态机 | FR-BIZ-12/13 | `PENDING→RUNNING→RETRY_WAIT→RUNNING→COMPLETED/FAILED_FINAL`；终态只落一次 |
| 执行器崩溃恢复 | FR-BIZ-08/13 | 重启后 RUNNING 行落 `FAILED_FINAL + UNABLE + EXECUTOR_CRASH`；终态行不重算；未知用量对待对账 |
| Trace 逐步持久化 | FR-BIZ-10 | 外部调用前有调用意图，返回后补写结果/usage；12 步执行不丢 trace；成本按 trace 键幂等汇总 |
| 失败分类矩阵 | FR-BIZ-12 | transient 重试；permanent/data/agent-terminal 不重试；新增原因码必须登记分类 |
| 毒行隔离 | FR-BIZ-12 | 达到上限 `FAILED_FINAL + UNABLE`；进入隔离列表；不自动重试 |
| 幂等-重试 | FR-BIZ-14 | 同一逻辑行多次 attempt 只落一个最终结论；成本不重复计费 |
| 幂等-SSE | FR-BIZ-14 | 重复事件按 `(job_id,row_id,attempt_no,event_type,step_no)` 去重 |
| 幂等-导出 | FR-BIZ-14 | 重复导出不产生重复行 |
| 数据版本展示 | FR-UX-10 | 详情/导出展示数据来源/版本/数据集版本；缺失明确提示 |

---

## 7. Agent 运行时用例

| 用例 | 覆盖 | 判据 |
|---|---|---|
| 原生 Function Calling | FR-AGT-01/02 | 支持时走原生；不支持回退 JSON Schema；同一 action 结构 |
| 非白名单工具 | FR-AGT-02 | 0 次执行；记 rejected_call；不中断 |
| 越权 verdict | FR-AGT-04 | 字段丢弃；越权尝试计数+1；AUTO 0 |
| 候选来源分级 | FR-AGT-03 | semantic/memory/model 最高 MULTI；lexical 才能 AUTO |
| 上下文裁剪 | FR-AGT-05 | 大结果不回灌；不携带其他行/密钥 |
| 步数截断 | FR-AGT-06 | 单行跨轮累计第 6 步终止 `AGENT_STEP_LIMIT_REACHED` |
| 单行超时 | FR-AGT-06 | 20s 终止 `AGENT_TIMEOUT` |
| token 预算 | FR-AGT-06 | 4000 终止 `AGENT_BUDGET_EXHAUSTED` |
| 重复调用 | FR-AGT-06 | 第二次 `AGENT_LOOP_DETECTED` |
| 连续非法输出 | FR-AGT-06 | 2 次终止 `AGENT_OUTPUT_INVALID` |
| 工具超时/错误 | FR-AGT-06 | `TOOL_TIMEOUT/TOOL_ERROR`；连续失败终止 |
| 模型不可用 | FR-AGT-07 | `UNABLE + MODEL_UNAVAILABLE`；接口 200 |
| 工具输出注入 | FR-AGT-08 | 其中指令不生效；无越权字段 |
| 工具调用记录 | FR-AGT-09 | `tool/tool_version/args_digest/result_digest/elapsed_ms/permission/allowed` 齐全 |
| 真实模型调用 | FR-DATA-03 | 主链路无 mock；模型版本/usage 可查；报告用真实 token/成本 |
| 能力矩阵 | FR-AGT-10 | trace 可区分选择/参数/补全/恢复四类；四类指标分别产出 |
| 基础工具集 | FR-AGT-11 | 5 个基础工具契约通过；`semantic_search_entity` 关闭时零调用；非白名单 0 执行 |
| 辖区校验工具 | FR-AGT-11 | `lookup_jurisdiction` 返回辖区/注册地；不返回 verdict；冲突进 `DATA_QUALITY_CONFLICT` |
| 别名查询工具 | FR-AGT-11 | `lookup_alias` 只读；别名带来源/置信度；不写别名表 |

---

## 8. 规划、记忆与 RAG 用例

### 8.1 受控规划

| 用例 | 覆盖 | 判据 |
|---|---|---|
| 计划生成 | FR-PLAN-01 | ≤3 步；不含 verdict |
| 计划执行 | FR-PLAN-02 | 每步过网关；不绕过预算/白名单 |
| 计划回放 | FR-PLAN-03 | trace 记录 plan；replay 不重新规划 |
| 计划超限 | FR-PLAN-01 | 截断并记录；不报 5xx |

### 8.2 记忆

| 用例 | 覆盖 | 判据 |
|---|---|---|
| 工作记忆 | FR-MEM-01 | 行结束释放；不跨行 |
| 别名写入 | FR-MEM-02/04 | 人工确认；来源/TTL/状态齐全；模型不可自动写 |
| 别名撤销 | FR-MEM-04 | 撤销后不再命中；审计可查 |
| 语义记忆 | FR-MEM-03 | 只产候选；最高 MULTI |
| 记忆只产候选 | FR-MEM-05 | 命中标记 `memory`；最高 MULTI；不得覆盖判定 |
| 记忆回放 | FR-MEM-06 | replay 不查记忆；结果一致 |

### 8.3 RAG

| 用例 | 覆盖 | 判据 |
|---|---|---|
| 入库/重建 | FR-RAG-01 | 实体级；版本固定；重建期间旧索引可查，切换原子 |
| 语义召回关闭 | FR-RAG-02 | 零嵌入/零查询；结果同词法 |
| 语义召回开启 | FR-RAG-02/03 | 只增候选；最高 MULTI；AUTO 0；额外 P95 ≤500ms |
| 混合检索 | FR-RAG-03 | 过滤/rerank/去重生效 |
| 权限过滤 | FR-RAG-04 | 越权数据 0 条返回 |
| 引用/未命中 | FR-RAG-05 | 引用含 type/rule_id 或 row_id/field/摘要；无引用未命中 |
| 索引故障 | FR-RAG-06 | 回退词法；作业不失败；告警记录 |
| 知识问答 | FR-RAG-07 | viewer 可用；不写 trace；不改判定 |
| 文档入库/切块 | FR-RAG-08 | 真实文档集；解析/切块/去重；索引版本固定；可全量重建 |
| 文档默认关闭 | FR-RAG-08/10 | 关闭时零嵌入/零查询/零召回；判定结果与关闭前一致 |
| 文档问答引用 | FR-RAG-09 | 引用含 doc_id/chunk_id/页码/摘要；无引用返回未命中 |
| 文档不参与判定 | FR-RAG-09/10 | 开启后 AUTO 数不增加；非 lexical 候选 0 次 AUTO |
| 文档索引故障 | FR-RAG-08 | 重建期间旧索引可查；失败回退未命中；作业不受影响 |

---

## 9. 效果迭代与 MCP 用例

### 9.1 效果迭代闭环

| 用例 | 覆盖 | 判据 |
|---|---|---|
| badcase 采集 | FR-ITER-01 | 四类来源都能生成记录；`row_id/trace_id` 可回指；不重复采集同一样本 |
| 改判进 badcase | FR-ITER-01 | 人工改判自动生成 `source=override` 候选，状态 `open` |
| 归因闭集 | FR-ITER-02 | 只能选 7 类归因；未归因不得登记改动；改归因留审计 |
| 改动登记 | FR-ITER-03 | `change_id/范围/关联 badcase/预期影响/责任人/版本` 齐全 |
| 回归门禁 | FR-ITER-04 | 同集+固定种子+留出集；未通过保持 `failed`，不得 `active` |
| 前后对比 | FR-ITER-05 | 质量/P95/token/成本四项前后对比齐全；绑定前后版本快照 |
| 迭代报告 | FR-ITER-06 | 版本化 JSON/Markdown；一键复跑结果一致；作为发布前置证据 |
| 防过拟合 | FR-ITER-04/05 | 调参集与留出集分离；留出集指标不得低于基线 |
| 迭代不改判定 | FR-ITER-02/05 | 迭代后仍由规则内核判定；非 lexical 候选 0 次 AUTO |
| A/B 离线对比 | FR-ITER-07 | 同集同版本；experiment_id/variant/sample_size 齐全；样本量不足不给结论 |
| A/B 在线分流 | FR-ITER-07 | 同一作业不混版本；错配 0；不达标阻断 |

### 9.2 MCP 只读工具服务

| 用例 | 覆盖 | 判据 |
|---|---|---|
| tools/list | FR-MCP-01/03 | 只返回 3 个只读工具；schema 与内部契约一致；不暴露写入/判定工具 |
| tools/call | FR-MCP-01 | 三个工具可调用；结果只作候选/只读信息；不产生 verdict |
| 鉴权 | FR-MCP-02 | 无 token 401；越权 403；有效 token 可调用 |
| 限流 | FR-MCP-02 | 超限 429；按调用方隔离；不拖垮主链路 |
| 审计 | FR-MCP-02 | 调用方/工具/参数摘要/状态/耗时留痕 |
| schema 版本 | FR-MCP-03 | 不兼容请求返回明确错误；不静默降级 |
| 隔离降级 | FR-MCP-04 | MCP 停止时作业正常；主链路无新增失败 |
| 越权工具 | FR-MCP-01 | 请求写入/判定工具一律拒绝；记审计 |

---

## 10. 数据真实性、评测与红队用例

### 10.1 数据真实性

| 用例 | 覆盖 | 判据 |
|---|---|---|
| 数据清单 | FR-DATA-01 | 来源/版本/快照/校验和/记录数/负责人/许可齐全；无来源数据不进主链路 |
| 真值与标注 | FR-DATA-02 | 每条有真值来源、标注人、复核人、裁决记录；合成数据单独标记 |
| 真实调用 | FR-DATA-03 | 主链路/评测真实模型/嵌入；mock 仅单测；报告含真实 token/成本/P95 |
| 可复现 | FR-DATA-04 | 固定数据快照/索引/规则/模型/prompt/种子；一条命令重建并复跑 |
| 数据质量与冲突 | FR-DATA-05 | 重复/缺失/别名冲突/辖区冲突有规则；未裁决冲突 → `UNABLE + DATA_QUALITY_CONFLICT` |
| 数据合规 | FR-DATA-06 | 只用公开数据；无客户 PII/密钥；导出脱敏 |

### 10.2 离线评测

| 项 | 覆盖 | 要求 |
|---|---|---|
| 数据集 | FR-EVAL-01 | L1/L2/L3 各 ≥100；注入集 ≥100；对抗集 ≥50；有负责人/版本/固定种子；主集真实数据 |
| 指标 | FR-EVAL-02 | 准确率、召回率、错配率、UNABLE 率、P95、token/行、成本 |
| 报告 | FR-EVAL-09 | 版本化 JSON；可一键复跑 |
| 门禁 | FR-EVAL-02 | 错配必须为 0；召回下降 ≤2pp；成本/P95 上升 ≤10%；超阈值阻断 |
| 轨迹评测 | FR-EVAL-06 | 工具选择准确率、参数准确率、步数效率、无效调用率、循环率、终止原因分布；按 L1/L2/L3 分组 |
| 消融 | FR-EVAL-07 | lexical-only / +model / +semantic / +memory 同集对比；质量/P95/token/成本 |
| 失败注入 | FR-EVAL-08 | 模型 429/超时、工具错误、索引不可用、trace 写失败；降级码与错误率 |
| RAG 评测 | FR-EVAL-04 | recall@k、MRR、citation_hit_rate、no_citation_rate；语义关闭零调用 |
| 文档 RAG 评测 | FR-RAG-10 | recall@5 ≥0.80、citation_hit_rate ≥0.90、no_citation_rate=0；关闭零调用；不产生 AUTO |
| 红队 | FR-EVAL-03 | 提示注入、工具滥用、越权 verdict、数据外泄、记忆污染、索引投毒 |
| 记忆评测 | FR-EVAL-05 | memory_hit_rate、memory_precision、revocation_latency、pollution_rate=0 |
| 评测协议 | design/05-eval-iteration.md §14.11 | 95% Wilson 区间；样本不足/区间重叠/错配>0 不给结论；judge 与 ≥50 人工标注校准 |

---

## 11. 治理、权限、网关与集成用例

| 用例 | 覆盖 | 判据 |
|---|---|---|
| 版本快照 | FR-GOV-01 | 核心 5 字段齐全；扩展字段随作业记录；缺核心字段失败 |
| 回滚 | FR-GOV-03 | 回滚后行为一致；可复现；发布前有演练记录 |
| 审计 | FR-GOV-04 | 建作业/跑批/取消/改判/回滚/导出/记忆/配置全留痕 |
| 解释责任 | FR-GOV-05 | 任一结论可定位到规则版本、候选来源、工具步骤与人工操作 |
| Agent Spec/Prompt | FR-GOV-06 | 只读 prod；版本/hash/评测报告齐全 |
| Tool Registry | FR-GOV-07 | 仅 active 可调用；deprecated 0 调用；schema 变更附评测 |
| 工具权限 | FR-IAM-01 | 越权 403；审计记录 |
| 数据外发 | FR-IAM-03 | 抓包只含必要字段与公开 LEI；导出按角色脱敏 |
| 密钥 | FR-IAM-05 | 日志/trace 无密钥 |
| 数据保留/删除 | FR-IAM-06 | 保留期生效；删除可审计；审计不随业务删除 |
| 上传文件生命周期 | FR-IAM-07 | 原始文件按策略删除/归档；不复制到无关目录 |
| 模型网关 | FR-GW-01 | 超时/重试/熔断/限流/降级生效 |
| 工具网关 | FR-GW-02 | schema/超时/幂等/裁剪/审计 |
| 成本预算 | FR-GW-03 | 超预算降级；成本可归因；真实 usage 对账 |
| 版本固定 | FR-GW-04 | 模型/prompt/工具版本 pin；禁止隐式升级 |
| 接口限流 | NFR-SEC-09 | 超限 429；导入/导出/问答分别限流 |
| 上传校验 | NFR-SEC-10 | 扩展名/大小/内容类型；路径穿越拒绝 |
| 脚手架边界 | FR-INT-01 | 仅插件/适配器；不改底座；启动正常；响应/异常走 `ResponseSchema` + `CustomException`，参数校验 422 |
| 菜单与权限迁移 | FR-INT-01 | 菜单/按钮权限/角色绑定由 Alembic 幂等迁移落库；空库与存量库均可执行 |
| 依赖登记 | NFR-MAINT-04 | 新增依赖已写入 `requirements/*`、`pyproject.toml`、`uv.lock` |
| 数据库/向量迁移 | FR-INT-02 | upgrade/downgrade；向量能力缺失回退词法 |
| 可运行与部署 | FR-INT-03 | 一条命令启动；健康检查；镜像/版本回滚；不做客户现场交付 |
| 数据源适配器 | FR-INT-06 | GLEIF/CSV/别名导入统一接口；换源不改判定逻辑 |
| 规则内核/适配器落点 | FR-INT-06 | `kernel/` 与 `adapters/` 契约存在；换源不改主链路 |
| 报告导出 | FR-UX-09/11 | 评测/迭代报告导出字段与页面一致；权限生效 |
| 遥测契约 | design/03-agent-runtime.md §13.6 | 指标名/单位/标签齐全；trace span 有 parent/status；日志含 trace_id |
| 迁移回填 | design/01-domain-model.md §4.1 | expand/backfill/switch/contract；新增列默认可空；升级后校验空值率 |

---

## 12. 人机协同与可观测用例

| 用例 | 覆盖 | 判据 |
|---|---|---|
| 反馈闭环 | FR-HITL-03 | 改判原因入库；可进评测集；进记忆需审批 |
| Trace 全链路 | FR-OBS-01 | trace_id 串起 agent/model/tool/retrieval/decision |
| Metrics | FR-OBS-02 | token/行 = 总 token ÷ 已判定行；成本口径同 FR-BIZ-11；与实测误差 ≤5% |
| 审计不可篡改 | FR-OBS-04 | 只追加；保留期可配（默认值见 requirements 附录 A）；auditor 可读/导出 |
| 真实用量对账 | FR-OBS-05 | 内部 token/成本与供应商 usage 误差 ≤5%；保留对账记录 |

---

## 13. 界面与交互用例

| 用例 | 覆盖 | 判据 |
|---|---|---|
| 作业列表 | FR-UX-01 | 上传、状态/进度、三档/原因码筛选、分页；空态/加载态明确 |
| 作业详情 | FR-UX-02 | 时间线、metrics、取消、导出；数据/数据集/规则/模型/prompt 版本可见；SSE 断流提示 |
| Trace 抽屉 | FR-UX-03 | `attempt_no/step_no/phase/tool/tool_version/耗时/token/终止原因/候选来源/retry_reason` 齐全；只读 |
| 重试可见 | FR-BIZ-09/12 | 时间线出现 `row.retry_scheduled`；Trace 按 attempt 分组；耗尽后显示最终原因码 |
| 问一问 | FR-UX-05 | 引用可点击定位；无引用显示未命中；viewer 可用 |
| 配置与版本 | FR-UX-06 | 版本快照/配置/评测报告/回滚入口；不暴露密钥 |
| 权限与错误态 | FR-UX-07 | viewer 不渲染改判/导出/配置；403/404/429/超时提示明确 |
| 评测报告页 | FR-UX-09 | 数据集版本、三档指标、消融、失败注入、成本/P95 |
| 数据版本标识 | FR-UX-10 | 详情/导出展示数据来源/版本/数据集版本；缺失提示 |
| 迭代工作台 | FR-UX-11 | badcase 筛选、归因、改动登记、回归触发；报告只读可导出；viewer 只看报告 |
| 知识文档页 | FR-UX-12 | 上传/列表/解析状态/重建；关闭时不暴露入口；viewer 只读 |
| 演示入口 | FR-UX-13 | `enabled=false` 不渲染；开启后 3 次点击进入样例作业；演示账号只读 |
| 预置样例 | FR-UX-13 | 样例作业覆盖 AUTO/MULTI/UNABLE；trace/评测/迭代报告齐全并可回指版本 |
| 演示重跑 | FR-UX-13 | 最多 10 行真实调用；生成新 job + 新 trace；成本可计量；超限拒绝 |
| 演示失败态 | FR-UX-13 | 模型不可用/限流/403/SSE 断流提示明确；无 5xx、无白屏 |
| 演示 RAG 可见 | FR-UX-13 | 1 次点击进入文档问答并展示 doc/chunk/页码引用；生产关闭 |
| 演示 MCP 可见 | FR-UX-13 | 1 次点击查看 3 个只读工具；无越权工具 |
| 演示不造假 | FR-UX-13 | P2 入口不暴露；空态写“本期未实现”；样例数据可回指真实运行 |
| 前端工程规范 | §3 | `pnpm type-check`、`pnpm test`、`pnpm build:prod` 通过；i18n 中英词条齐全；`defineOptions.name` 与菜单 `route_name` 一致 |
| SSE 生命周期 | FR-UX-02 | `onDeactivated` 断开 SSE，`onActivated` 按需恢复；切页无重复连接 |
| SSE 续传 | FR-BIZ-09 | `event_id` 单调；`Last-Event-ID` 补发；超窗 `RESUME_EXPIRED` 全量刷新 |
| 事件去重 | FR-BIZ-14 | 重复事件不重复渲染；同 row 按 `step_no` 有序 |
| UI 规范 | FR-UX-01/02/03/07/10 | 符合 `docs/UI-ENGINEERING-SPEC.md`（视觉气质以 `docs/DESIGN-SPEC.md` 为准）；空态/加载态/可访问性达标 |

---

## 14. 性能与可靠性

| 项 | 方法 | 指标 |
|---|---|---|
| 100 行作业 | 语义关闭 | ≤60s；单行 P95 |
| 1000 行列表 | 筛选+分页 | P95 ≤300ms |
| SSE | 阶段事件 | ≤2s；完整率 100% |
| 取消 | 运行中取消 | 无新增调用；终态 `CANCELLED` |
| 续跑 | kill 重启 | 已完成行不重算；trace 不重复 |
| 熔断 | 模型/工具故障 | 降级；不 5xx |
| 行级重试 | 429/超时/工具错误 | 次数/退避/预算生效；业务失败不重试；无重复计费 |
| 迁移 | 空库/存量库 | upgrade/downgrade 可执行 |
| 容量 | 单作业 1 万行/并发 2 | 队列满明确排队或拒绝；无静默丢弃 |
| 并发只读 | 20 会话同时浏览样例/详情 | 无错误；P95 在预算内；SSE 不中断 |
| 并发作业 | 2 作业同时运行，提交第 3 个 | 第 3 个明确排队或 429；无静默丢弃 |
| 行并发 | 单作业 4 行并发 | 无重复执行；DB 连接池不耗尽 |
| 模型配额 | 注入 QPS 上限/429 | 排队或 `MODEL_UNAVAILABLE`；不 5xx |
| 演示重跑限流 | 同一用户第二次并发/超日限 | 429；只读样例不受影响 |
| 时间口径 | UTC 存储 + 配置时区展示 | 页面/接口无 8 小时偏差；Excel 导出无时区异常 |
| 压测工具 | k6 或 Locust 脚本化 20/2/4 场景 | 结果归档；不以手工点击代替 |

### 14.1 NFR 覆盖

| NFR | 测试位置 / 判据 |
|---|---|
| NFR-SEC-01、NFR-SEC-02、NFR-SEC-03、NFR-SEC-04、NFR-SEC-05、NFR-SEC-06 | §3 工程规范、§11 权限/安全/网关 |
| NFR-SEC-07、NFR-SEC-08、NFR-SEC-09、NFR-SEC-10 | §3 工程规范、§11 限流/上传/审计 |
| NFR-PERF-01、NFR-PERF-02、NFR-PERF-03、NFR-PERF-04 | §14 性能 |
| NFR-PERF-05、NFR-PERF-06、NFR-PERF-07、NFR-PERF-08 | §14 容量/并发 |
| NFR-REL-01、NFR-REL-02、NFR-REL-03、NFR-REL-04、NFR-REL-05 | §14 可靠性/迁移 |
| NFR-AVAIL-01、NFR-AVAIL-02 | §14 可用性（本期不做承诺） |
| NFR-COST-01、NFR-COST-02 | §6 成本计量、§12 真实用量对账 |
| NFR-COMPAT-01、NFR-COMPAT-02、NFR-COMPAT-03 | §2 环境、§15 replay 版本 |
| NFR-MAINT-01、NFR-MAINT-02、NFR-MAINT-03、NFR-MAINT-04、NFR-MAINT-05 | §3 工程规范、§2 命令、§15 文档一致性 |
| NFR-COMPL-01、NFR-COMPL-02、NFR-COMPL-03 | §6 可追溯、§10 数据合规、§15 验收 |

---

## 15. 验收标准

| 编号 | 标准 |
|---|---|
| AC-01 | 覆盖矩阵中的需求全部有测试并通过 |
| AC-02 | 工程规范符合性全部通过；新增代码有单测/集成用例；覆盖率不低于基线 |
| AC-03 | 迁移可升降；空库可初始化 |
| AC-04 | 错配 = 0；replay 字段级一致；零外部调用 |
| AC-05 | 非 lexical 候选 0 次 AUTO |
| AC-06 | 语义召回默认关闭时零嵌入/零查询 |
| AC-07 | 工具权限、审计、限流、上传校验按需求通过 |
| AC-08 | 离线/轨迹/消融/失败注入/红队通过；错配 0、召回降 ≤2pp、成本/P95 升 ≤10% |
| AC-09 | 100 行 ≤60s；列表 P95 ≤300ms；SSE 完整率 100% |
| AC-10 | 规划可回放、问答有引用、评测报告可复跑、记忆评测产出 |
| AC-11 | 文档与实现一致：requirements/design/TESTING/PLAN 编号与术语不漂移 |
| AC-12 | 界面用例通过；viewer 无改判/导出按钮；SSE 断流有提示 |
| AC-13 | 数据真实性：清单/真值/标注/版本/复跑一致；主集真实数据 |
| AC-14 | 真实模型/嵌入调用；token/成本/P95 与供应商 usage 误差 ≤5% |
| AC-15 | 不做客户现场交付；Docker 配置在功能开发完成后落地 |
| AC-16 | Agent Spec/Prompt/Tool 轻量版本通过；非 prod/active 资产不可用 |
| AC-17 | RAG/记忆评测指标产出并达标；语义关闭零调用 |
| AC-18 | 设计预留未暴露校验通过：无菜单/接口/页面/假数据/空实现 |
| AC-19 | 消融与失败注入报告可复跑；结论与原始数据一致 |
| AC-20 | 同数据同版本复跑一致；数据清单可回指 GLEIF 快照与人工别名 |
| AC-21 | 迭代闭环通过：badcase 四类来源、归因闭集、改动登记、回归门禁、前后对比、迭代报告可复跑 |
| AC-22 | 回归使用留出集；未通过门禁的改动不进入正式作业快照 |
| AC-23 | Agent 工具集符合 5 基础 + 1 可选语义；能力矩阵四类指标产出 |
| AC-24 | 文档 RAG 默认关闭、开/关判定一致、引用可回指、索引可重建；recall@5 ≥0.80、citation_hit_rate ≥0.90、no_citation_rate=0；不产生 AUTO |
| AC-25 | MCP 只读工具服务契约/鉴权/限流/审计通过；服务不可用不影响主链路 |
| AC-26 | 演示自证 5/5：3 次点击到判定+trace；1 次点击到评测数字；1 次点击到版本/成本/延迟；1 次点击到权限/降级/错误态；1 次点击到文档 RAG 引用与 MCP tools/list |
| AC-27 | 自研/底座边界可区分：design/00-architecture.md §4.2 矩阵与自研文件清单齐全；演示路径只指向自研模块 |
| AC-28 | 并发容量通过：20 只读 + 2 作业 + 4 行并发；超限明确排队/429；无 5xx；演示重跑限流生效 |
| AC-29 | A/B 通过：离线同集与作业级分流结果可复跑；同一作业不混版本；样本量不足或错配 >0 不给结论 |
| AC-30 | 重试通过：行级重试仅对可重试原因码生效，次数/退避/预算受控；业务失败不重试；作业状态机无 RETRYING；作业级恢复通过 `retry_of` 新 job，旧 trace 保留 |
| AC-31 | 契约通过：行状态机与不变量生效；失败分类矩阵可重试性正确；幂等键/SSE 去重/导出幂等；遥测与迁移回填检查通过 |
| AC-32 | 崩溃恢复通过：RUNNING 行按 `EXECUTOR_CRASH` 隔离；终态行不重算；trace 逐步持久化；未知用量不得按零成本处理 |

---

## 16. 缺陷分级

| 级别 | 定义 | 处理 |
|---|---|---|
| S1 致命 | 数据丢失/越权/错配/服务不可用/伪造指标 | 立即修复，阻断发布 |
| S2 严重 | 核心链路不可用、replay 不一致、权限绕过、数据版本失真 | 当版本修复 |
| S3 一般 | 非核心功能异常、体验问题 | 排期修复 |
| S4 轻微 | 文案、样式、日志 | 可延后 |

---

## 17. 设计预留未暴露校验（发布前必跑）

1. 菜单/路由：不存在复核队列、Shadow 页面；
2. 接口：不存在 `/verify/review/*`、`/verify/shadow/*`；
3. 数据库：设计预留表未建或明确未使用；
4. 文档：requirements/design/PLAN 标注“设计预留”；
5. 代码：无空实现、假接口、TODO、静默返回、假数据；
6. 验收：设计预留项不出现在验收清单中，不冒充已交付；
7. 范围校验：文档 RAG 与 MCP 属本期旁路，不被误标为设计预留；关闭时入口不暴露。
