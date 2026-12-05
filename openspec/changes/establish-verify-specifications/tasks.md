# Tasks

> 第1—7组保留文档迁移/修订及未完成独立审查。第8—13组依据用户本次明确执行授权实施主核验闭环，均须真实验证后勾选；不以文档进度推断业务完成。部署、文档问答及真实评测未通过前不归档整个变更。

## 1. 规格迁移校验

- [x] 1.1 校验 proposal 与九个 capability delta specs，确认每个 Requirement 均含 SHALL/MUST、Scenario 含 WHEN/THEN，且能力路径与 proposal 一致；验证命令：`openspec validate establish-verify-specifications --strict --no-interactive`
- [x] 1.2 对照迁移前需求分组检查九个 specs 的覆盖情况，记录任何删减、合并或拆分决定；验证方式：形成逐 capability 的覆盖核对结果，且不把旧编号作为新契约标识

## 2. OpenSpec 上下文与文档索引

- [x] 2.1 更新 `openspec/config.yaml`，移除对 `docs/requirements.md` 的上下文依赖并指向活动变更与主规格；验证方式：配置可被 `openspec status --change establish-verify-specifications --json` 正常读取
- [x] 2.2 重构 `docs/README.md`，建立 OpenSpec 当前规格、活动变更、工程手册和外部参考目录入口；验证方式：`docs/requirements.md` 不再被索引，外部参考只链接 `docs/external/README.md`
- [x] 2.3 更新根 `README.md` 的文档入口与规格说明；验证方式：根 README 只链接原生 OpenSpec 入口和工程索引，不复制需求正文
- [x] 2.4 建立 `docs/external/`，迁移范围基线并新增项目外部参考文件，删除旧 `docs/SCOPE-BASELINE.md`；验证方式：外部目录仅由 `docs/external/README.md` 索引，工程文档不直接链接外部文件

## 3. 工程流程与验收文档

- [x] 3.1 重构 `docs/PLAN.md`，按原生变更流程重排阶段、顺序与出口，移除旧需求章节和旧编号引用；验证方式：阶段只引用 OpenSpec 产物，且 `grep` 当前文档无 `docs/requirements.md` 与旧 `FR-*` / `NFR-*` 编号
- [x] 3.2 重构 `docs/engineering/WORKFLOW.md`，明确 proposal/specs/design/tasks、L0/L1/L2、独立审查、对账、sync/archive 边界；验证方式：流程与内置 `spec-driven` 一致，且不新增平行任务或模板体系
- [x] 3.3 重构 `docs/engineering/TESTING.md`，保持唯一验收命令入口，并把覆盖映射改为 capability、Requirement、Scenario；验证方式：命令块可执行，当前文档引用不指向旧需求文件
- [x] 3.4 重构 `docs/engineering/TRACEABILITY.md`，按 capability、Requirement、Scenario、测试与证据建立追溯方法；验证方式：当前契约不再依赖旧需求编号，历史归档仅作溯源
- [x] 3.5 重构 `docs/engineering/RUNBOOK.md`，保留运行、排障、备份、回滚与发布证据步骤，并引用对应能力规格；验证方式：手册不复制需求正文，且关键操作均有验证与回滚点
- [x] 3.6 清除 OpenSpec 规格与当前工程文档中的外部参考内容，统一迁移到外部目录；验证方式：当前工程文档与规格不复制外部参考正文，历史归档和外部目录除外

## 4. 协作入口与 PR 模板

- [x] 4.1 更新 `AGENTS.md` 的文档职责、阅读顺序和真源表，使其指向活动变更与 OpenSpec 主规格；验证方式：不再把 `docs/requirements.md` 作为需求输入，并保持禁止读取 `docs/interview/`
- [x] 4.2 重构 `CONTRIBUTING.md`，说明原生变更流程、文档维护规则与交付证据要求；验证方式：贡献指南与 WORKFLOW、TESTING 的命令入口一致
- [x] 4.3 更新 `.github/PULL_REQUEST_TEMPLATE.md`，加入 capability、Requirement/Scenario、规格校验、测试证据、对账与回滚字段；验证方式：模板不再要求填写旧需求编号，且区分文档检查与实现验收

## 5. 旧需求源移除与引用清理

- [x] 5.1 在删除前搜索全仓当前文档中的 `docs/requirements.md`、`requirements.md` 与旧 `FR-*` / `NFR-*` 引用，逐项替换或确认仅存在于历史归档；验证方式：保留搜索结果与处理说明
- [x] 5.2 删除 `docs/requirements.md`，保留 `docs/external/` 作为非规范性外部参考目录；验证方式：旧需求文件与旧范围基线文件不存在，外部参考只由目录索引和 AGENTS 全局入口指向

## 6. 集成校验与交付

- [x] 6.1 执行 OpenSpec strict validate、Markdown 本地链接检查与 `git diff --check`；验证方式：三项检查均通过，并记录实际命令、退出码与关键输出
- [x] 6.2 复核本次变更仅涉及批准的文档、规格与 OpenSpec 配置文件；验证方式：`git status --short` 与 diff 文件清单确认无业务代码、依赖、CI、Docker 或部署脚本改动
- [x] 6.3 完成独立审查与交付对账，记录未覆盖项、风险与回滚点；验证方式：交付说明明确文档迁移完成不等于业务功能验收，且所有未执行项未被勾选

## 7. 本轮原生约束、契约与能力映射修订

- [x] 7.1 将已确认红线写入 AGENTS，修订 proposal、design 及现有工程入口，删除附加流程、任务与引用；验证：沿用官方主线与原生产物，未新增文件目录、改动元数据或同步目标规格，实施范围未审阅的限制仍明确。
- [x] 7.2 修订静态回放 Requirement/Scenario 并同步 TESTING、RUNBOOK；验证：零外部调用、业务状态不变与独立报告保存的口径一致。
- [x] 7.3 补齐 Agent 工具协议、观察与上下文、问答检索契约及 design 能力映射；验证：每个新增 Requirement 有正常/异常场景，TESTING、TRACEABILITY 有对应定位，问答保持选做。
- [x] 7.4 在仓库根目录按 TESTING §3.1 重新执行文档验证并核对 diff 范围；验证：OpenSpec strict、链接与格式检查通过，记录实际命令/退出码，无失效的附加流程引用，不把 CLI 结构状态当作业务验收。
- [ ] 7.5 对本轮文档修订完成独立审查并关闭阻断问题；验证：保留独立审查者、结论和处理依据，原 6.3 记录不充当本轮审查。

## 8. 实施契约与数据规则

- [x] 8.1 更新已批准的proposal/design/tasks与接口、原因码规格，登记成熟工程来源；验证：OpenSpec strict通过，无原生格式改造。
- [x] 8.2 重写参考快照质量检查和只读查询，保留原快照；验证：缺字段、重复/冲突、校验失败阻断发布，摄取回归通过。
- [x] 8.3 重写纯函数规则与完整结果契约；验证：全部AUTO门槛及原因码边界通过，内核无I/O。
- [x] 8.4 追加模型、预算/评测持久化及核验菜单迁移；验证：隔离库升级/降级、保留旧数据、无模型漂移，并发唯一性以唯一索引实现且可按名降级。

## 9. 异步作业与受控模型

- [x] 9.1 实现严格JSON runs接口、权限与所有者隔离，下线旧上传接口；验证：Schema、401/403/404、分页及旧路由关闭测试通过。
- [x] 9.2 实现插件lifespan执行器、原子领取、幂等、租约、手动重试；验证：提交后可见、并发去重、崩溃收尾及迟到写入测试通过。
- [ ] 9.3 实现SDK模型适配、固定主备和单动作工具环；验证：真实Function calling关联、拒绝伪调用/多动作/越权，缺配置零外调。
- [x] 9.4 实现Observation、上下文裁剪、限流与预算账本；验证：错误/空结果区分、截断/窗口、各预算、未知用量及重试计量测试通过。

## 10. Trace、回放与人工记录

- [x] 10.1 实现白名单Trace与证据版本化；验证：关键步骤/用量/终止完整、脱敏与写入失败路径通过。
- [x] 10.2 实现静态Replay；验证：外部调用及业务写入均为零，证据缺失明确报告，原数据不变。
- [x] 10.3 实现追加式人工改判；验证：原判不被覆盖、权限及并发校验通过、评测不使用人工覆盖结果。

## 11. 评测、CLI与样例

- [ ] 11.1 实现样本校验/分层留出、固定版本评测与badcase报告；验证：分母、未知值、合成与真实分组、实体泄漏检查通过。
- [ ] 11.2 实现同集对照、双模型、消融、迭代差异与CLI；验证：共用执行链、失败注入、负收益及退化保留测试通过。
- [ ] 11.3 提供可复跑三档及Agent有效/失败样例；验证：样例执行真实后端链路，模拟与真实证据明确区分。

## 12. 核验Web

- [x] 12.1 重写API、首页/单条输入与作业列表；验证：旧上传入口消失、五态、鉴权、幂等及前后端契约测试通过。
- [ ] 12.2 实现结果/Trace/人工记录/评测和badcase展示；验证：字段与报告一致、原判可见、词条和权限一致。
- [ ] 12.3 实现安全轮询与窄屏；验证：KeepAlive停用取消、激活恢复、终态停止、乱序响应及浏览器交互通过。

## 13. 集成与交付

- [x] 13.1 按TESTING入口完成后端回归、前端类型/测试/构建、文档校验；验证：记录实际命令、退出码及未覆盖项，不隐式安装或升级依赖。
- [ ] 13.2 完成主模型受控连通性/Function calling验证；验证：只输出脱敏结果，不把单模型探测当双模型效果验收。
- [ ] 13.3 完成独立审查与规格对账；验证：独立上下文审查证据、问题处理、风险/回滚及真实评测未覆盖项明确。

## Workflow follow-up

- 本轮不执行 sync/archive。文档修订完成后仍不能把九份业务目标作为已交付行为同步。
- 本次仅执行已批准的第8—13组业务范围；实际部署和选做文档问答另待授权。真实评测需审核真值与模型配置，未完成不得标效果验收通过。
- 仅在真实完成相应范围、验证与独立审查后执行原生 Archive，并复核主规格及文档引用；不新增其他生命周期步骤。

## Verification Evidence

### 本次业务实施

- 8.2：根目录设置ENVIRONMENT=prod、TESTING=true（不加载.env.dev），执行 `uv run --directory backend --no-sync pytest -q tests/test_module_verify_arch.py tests/test_module_verify_kernel.py tests/test_module_verify_ingest.py`，退出码0，55 passed；仅使用临时快照，无外部调用。规则测试同时通过，但完整运行结果字段尚待后续任务，不提前勾选8.3。

- 用户已明确批准执行主核验闭环重写并配置主模型；旧上传不留兼容层，未授权清库、改历史迁移或部署。
- 8.1：仓库根目录执行 `openspec validate establish-verify-specifications --strict --no-interactive`，退出码0，输出变更有效。仅证明产物结构，不代表代码验收。
- 12.1：重写 `frontend/web/src/api/module_verify/index.ts` 为运行资源契约（`createRun`/`listRuns`/`getRun`/`retryRun`/`getTrace`/`replayRun`/`listReviews`/`createReview`/`listSamples`/`listEvaluations`/`getEvaluation`），旧 `ping`/`createJob`/`getJobList`/`getJobDetail`/`getRowList` 与 `FormData` 上传全部移除；重写 `frontend/web/src/views/module_verify/list/index.vue`（演示首页说明区块 + 预置样例与单条自定义输入二选一提交 + 运行列表 + 详情）；新增 `views/module_verify/list/verify-view.ts`（纯函数：状态/结论元数据、LEI MOD97、格式化、输入与改判校验、严格载荷构造）、`views/module_verify/list/use-run-polling.ts`（轮询控制器）与三个 spec；`zh.json`/`en.json` 新增 `verify` 词条块（各 153 行，键结构一致）。命令与结果：`pnpm --dir frontend/web ts:check` 退出码0；`pnpm --dir frontend/web test` 退出码0，`18 passed (18)` / `126 passed (126)`（原 15 文件 96 项 + 新增 3 文件 30 项）；`pnpm --dir frontend/web build` 退出码0。契约测试断言：旧接口已不存在、创建只发送严格 JSON（样例仅 `sample_id`，自定义不发送空可选字段）、列表带分页与状态过滤、详情/Trace/回放/重试/改判按 `run_id` 寻址。鉴权：页面 `v-hasPerm` 与 `checkPerm` 使用 `module_verify:job:create`/`job:query`/`trace:query`/`trace:replay`/`decision:create`/`decision:query`/`evaluation:query`，与后端 `controller.py` 的 `AuthPermission` 一一对应。页面五态：加载（`v-loading`）、空数据（`FaEmptyState` 引导样例或单条输入）、错误（`FaTable :error` + `@retry`）、成功（列表与详情）、权限不足（`ElAlert` 提示且入口隐藏）。幂等：前端不实现幂等键、不隐式重放，重试仅由用户显式点击调用 `/retry` 子路径；幂等与并发唯一性由后端保障（见 8.4、9.1）。未覆盖：浏览器交互验证（12.3）。
- 12.2（展示已实现，未勾选）：结果（系统原判与最终结论、原因码、分数与分差、匹配名称/LEI/候选来源）、候选证据表、关键版本、用量（未知用量显示占位符而非零）、脱敏 Trace 步骤与静态回放报告、人工改判当前生效结论与历史记录、评测与 badcase 入口均已实现；系统原判在人工改判后仍可见（`baseline` + `current_review.from_verdict`）；字段与后端 `RunResultSchema`/`RunOutSchema` 对齐；词条 zh/en 键结构一致；权限标识与后端一致。未勾选原因：11.1—11.3 未实施，无版本化评测报告可核对“字段与报告一致”，待评测数据具备后补验。
- 12.3（轮询与窄屏已实现，未勾选）：轮询控制器单测 7 项覆盖启动即拉取、终态停止、停用丢弃在途响应、重新激活丢弃乱序旧响应、失败后下一间隔重试、重复启动不并发、停用后不再排程；页面在 `onDeactivated`/`onBeforeUnmount` 停止列表与详情轮询、在 `onActivated` 恢复；窄屏使用 `mobile-cards` 卡片、详情内 `flex-wrap` 与 `overflow-x-auto`。未勾选原因：浏览器交互（KeepAlive 停用/激活、终态停止、窄屏可读性）尚未实际验证，需可登录的运行前端与后端。
- 8.4：新增 `tests/test_module_verify_migrations.py`（5 项），同一环境执行 `uv run --directory backend --no-sync pytest -q tests/test_module_verify_migrations.py -p no:cacheprovider`，退出码0，5 passed；`ruff check --no-fix` 退出码0。验证中发现并修复缺陷：原 `downgrade()` 用 `batch.drop_constraint` 按名移除命名唯一约束，在 SQLite 上抛 `KeyError: uq_verify_job_dedupe_key`；按本次 design 修订改为唯一索引（`uq_verify_job_dedupe_key`、`uq_verify_job_active_owner`），`upgrade` 用 `op.create_index(unique=True)`、`downgrade` 用 `op.drop_index`。覆盖迁移链单一 head、升级后 12 个新列与 2 个唯一索引与 3 张新表与 6 个按钮权限、升级保留旧作业/行/改判记录、降级移除增量与权限并保留旧数据、head 状态下 autogenerate 不生成迁移文件（无模型漂移）。实现要点：测试库结构来自模型 `create_all` 且版本已 stamp 到 head，因此隔离副本需先回退本次增量与版本标记，迁移的升降级才能真实执行。未覆盖：MySQL 方言差异、大表索引创建耗时与锁行为、运行库存量数据量（未读取 `.env.dev`）；受影响行为回归（单活动运行 429、原子领取、重试）4 passed。
- 8.3：新增 `tests/test_module_verify_kernel_contract.py`，同一环境执行 `uv run --directory backend --no-sync pytest -q tests/test_module_verify_kernel_contract.py tests/test_module_verify_kernel.py -p no:cacheprovider`，退出码0，59 passed；`ruff check --no-fix` 退出码0。覆盖内核四个模块不导入任何 I/O 依赖（AST 静态核验）、判定确定性与不改写入参、阈值快照不可变；每个 AUTO 门槛的精确原因码（非 ACTIVE、未验证、LEI 无效、名称为空、辖区缺失、semantic/memory 来源）、多候选一律 MULTIPLE_CANDIDATES、阈值两侧判定与原因码、判定顺序优先级、判定输出必在 28 个原因码闭集内、闭集全部已分类且仅 transient 可重试；完整结果契约包含 Decision 字段集合与 DecisionSchema 一致、对外结果字段集合与 RunResultSchema 一致并可校验、候选字段集合固定、运行产出的回放证据可被静态回放直接消费且结论一致、基线路径零模型零预算事件。
- 13.1：按 `docs/engineering/TESTING.md` §3 执行，仓库根目录设置 ENVIRONMENT=prod、TESTING=true（不加载 .env.dev）。文档：`git --no-pager diff --check` 退出码0（仅仓库既有 LF→CRLF 提示）；`openspec.cmd validate establish-verify-specifications --strict --no-interactive` 退出码0，输出变更有效；`openspec.cmd validate --all --strict --no-interactive` 退出码0，`Totals: 1 passed, 0 failed`；本地 Markdown 链接检查输出 `Local Markdown links: OK (18 files)`。后端：`Push-Location backend; uv run --no-sync ruff check app/plugin/module_verify/; uv run --no-sync pytest -q; Pop-Location` 退出码0，ruff All checks passed，pytest `963 passed, 158 skipped, 7 warnings`（新增 5 个测试文件单独 ruff 均通过）。前端：`pnpm --dir frontend/web ts:check`、`pnpm --dir frontend/web test`（15 files / 96 tests）、`pnpm --dir frontend/web build`（3634 modules）均退出码0。未覆盖项：9.3 与 13.2 的真实模型与 Function calling 关联未验证（预算与价格未配置）；11.1—11.3 评测、CLI 与样例、12.1—12.3 核验 Web、8.3 与 8.4 验证、7.5 与 13.3 独立审查均未完成；document-qa 为选做切片，demo-operations 运维类需求未实施；未执行任何依赖安装、升级或锁文件改写。
- 10.1—10.3：新增 `tests/test_module_verify_trace.py`（18 项），同一环境执行 `uv run --directory backend --no-sync pytest -q tests/test_module_verify_trace.py -p no:cacheprovider`，退出码0，18 passed。覆盖 Trace 关键步骤（normalize/block/decide/emit）、步骤编号、阈值快照、终止原因与用量记录、未完成运行 complete=False、敏感字段脱敏、Trace 写入失败收尾为 TRACE_WRITE_FAILED；静态回放 external_calls=0 与 business_writes=0、禁止外部模型调用、回放前后结果证据与 Trace 行数不变、证据缺失/规则版本不匹配/候选字段不完整均明确报告、判定或候选分数被改动时给出差异明细；人工改判只追加记录与 review 阶段 Trace、系统原判与 review_revision 分别可见、过期 expected_revision 返回 409、未完成运行 409、AUTO 缺 LEI 422、401/403/404 权限与所有者校验、评测摘要不读取人工覆盖结果。
- 9.4：新增 `tests/test_module_verify_agent_runtime.py`（31 项）与 `tests/test_module_verify_budget.py`（11 项），同一环境执行 `uv run --directory backend --no-sync pytest -q tests/test_module_verify_agent_runtime.py tests/test_module_verify_budget.py -p no:cacheprovider`，退出码0。覆盖 Observation 的 success/empty/error/TOOL_TIMEOUT 区分与条数、字符窗口截断及证据 ID；上下文裁剪丢弃最早成对消息并保持 assistant/tool 配对，单对超窗按预算耗尽终止；工具白名单拒绝 SQL/HTTP 越权与畸形参数；单轮多动作、重复动作、工具失败、模型不可用、用量缺失、引用未观察证据均回落基线；提交限流按所有者隔离且接口返回 429；预算账本覆盖未配置、run/daily 预算不足、租约失效、预留与结算、未知用量保留预留额、失败调用预留计入 run 预算与重复结算冲突。真实模型与真实 Function calling 关联未验证（预算与价格未配置），不勾选 9.3。
- 9.2：新增 `tests/test_module_verify_executor.py`（5 项），同一环境执行 `uv run --directory backend --no-sync pytest -q tests/test_module_verify_executor.py -p no:cacheprovider`，退出码0，5 passed。覆盖领取后执行落终态与 Trace（零外调，termination=baseline_auto）、两执行器并发领取只成功一个、租约过期被 reap 收尾为 EXECUTOR_CRASH 且用量标记未知并释放活动名额、租约被夺后迟到 Trace 与终态写入均不落库、失败运行手动重试只生成一条新运行。
- 9.1：新增 `tests/test_module_verify_runs_api.py`（19 项），并删除已随接口下线的 `tests/test_module_verify_m3_api.py`；根目录设置 ENVIRONMENT=prod、TESTING=true（不加载 .env.dev），执行 `uv run --directory backend --no-sync pytest -q tests/test_module_verify_runs_api.py -p no:cacheprovider`，退出码0，19 passed。覆盖 401/403/404、严格 Schema（多余字段、样例与自定义混用、空白名称、错误 LEI/辖区、超长名称均 422）、分页与状态过滤、所有者隔离、同一所有者单活动运行 429、旧 `/verify/job` 与 `/verify/row` 已关闭。同一环境全量回归 `pytest -q --tb=line -p no:cacheprovider` 退出码0，898 passed、158 skipped；`ruff check --no-fix` 退出码0。

以下 1.2—6.3 是原文档迁移的历史证据，不作为本轮修订通过的证明。

### 覆盖核对（1.2）

- 旧需求按业务链路迁移到九个 capability，旧 `FR-*` / `NFR-*` 编号不再作为当前契约主键。
- 独立审查后补回：真值判定边界、15 个最小原因码及新增码规则、完整结果字段、工具只读与禁止修改规则/阈值/数据/真值。
- `document-qa` 保留为 v5.3 已批准的默认关闭选做切片；proposal 记录其相对 v5.2 的范围变更，不改变主闭环完成定义。

### 旧引用搜索（5.1）

- 当前工程文档与 capability specs 中无 `docs/requirements.md`、`docs/SCOPE-BASELINE.md`、旧 `FR-*` / `NFR-*` 引用。
- 旧文件名与旧编号仅保留在历史归档、变更迁移说明和 tasks 验证描述中。
- 归档 `requirements.md` 的当前入口已改指本 change 的 proposal。

### 校验命令（6.1）

- `openspec.cmd validate establish-verify-specifications --strict --no-interactive`：退出码 0，输出 `Change 'establish-verify-specifications' is valid`。
- `openspec.cmd validate --all --strict --no-interactive`：退出码 0，输出 `Totals: 1 passed, 0 failed (1 items)`。
- `git --no-pager diff --check`：退出码 0；仅有仓库既有 LF→CRLF 提示。
- 按 `docs/engineering/TESTING.md` §3.1 执行本地 Markdown 链接检查：退出码 0，输出 `Local Markdown links: OK (27 files)`。

### 范围复核（6.2）

- 改动仅涉及文档、OpenSpec 规格与配置、PR 模板和外部参考目录。
- 未修改业务代码、依赖、CI、Docker、数据库迁移或部署脚本。
- 未读取、引用、修改、删除或移动 `docs/interview/`。

### 独立审查与对账（6.3）

- CodeReview 首次结论提出 3 个阻断问题与 3 个警告。
- 已修复：产品非目标与范围冻结、`document-qa` 范围变更依据、原因码/真值边界/工具只读/结果字段、归档断链、验收证据留存。
- 已明确本变更不执行 sync/archive，避免把未实现目标行为同步为当前行为。
- 未覆盖项：业务实现、业务测试、运行验收、部署与上线均未执行，不能表述为功能完成。
- 回滚点：可通过 Git 恢复本次文档与规格改动；不覆盖用户既有工作区变更。

### 初次契约修订检查（历史记录）

以下为红线纠正前的检查结果，不替代当前 7.1、7.4 的重新验证。

- 环境与范围：仓库根目录 `d:\WorkSpace\agent-platform`，Windows PowerShell，OpenSpec 2.3.0；仅修订 14 份既有 Markdown 文档，未创建目录/文件，未读业务代码、未执行业务测试。
- `openspec.cmd validate establish-verify-specifications --strict --no-interactive`：退出码 0，输出 `Change 'establish-verify-specifications' is valid`。
- `openspec.cmd validate --all --strict --no-interactive`：退出码 0，输出 `Totals: 1 passed, 0 failed (1 items)`。
- `git --no-pager diff --check`：退出码 0，无空白错误；存在 Git 的 LF→CRLF 提示，未修改换行策略。
- 按 TESTING §3.1 执行本地 Markdown 链接检查：退出码 0，输出 `Local Markdown links: OK (14 files)`；新增章节锚点按实际标题人工核对，未验证外部网站。
- `openspec.cmd instructions apply --change establish-verify-specifications --json`：CLI 退出码 0，状态为 `ready` 且仍有未完成任务，不再是 `all_done`。初次经 PowerShell `ConvertFrom-Json` 汇总时出现中文解码错误，该次汇总未作为通过依据；改用 Node 以 UTF-8 捕获 CLI 输出后 JSON 解析通过。
- `git status --short` 与 `git --no-pager diff --stat`：退出码 0，改动仅为既有文档；元数据、主规格、代码、依赖、CI、Docker、部署脚本及外部参考文件未改动。
- 一致性对账：五个新增 Requirement 均有正常/异常 Scenario，并在 TESTING 与 TRACEABILITY 定位；Replay 的零外部调用、业务状态不变、资料缺失及独立报告保存已对齐。
- 未覆盖项：本轮独立审查、业务实施范围审阅、业务实现/测试、运行和部署验收；均未宣称完成，也未执行 sync/archive。
- 回滚点：仅反向恢复本轮 14 份文档的 diff；保留原迁移证据，不重置工作区或改写历史。

### 本轮独立审查（7.5）

待独立审查；编写者的一致性检查不作为独立审查通过依据。

### 原生红线与文档纠正验证（7.1、7.4）

- 用户确认：严格对齐官方，按已确认的六条原生红线修正文档；不新增文件或目录，不读取业务代码，不自动同步、归档或提交。
- 结果：AGENTS §5 已写入强制红线；流程说明对齐官方 Explore → Propose → Review → Apply → Archive。此前附加流程及其 10 项配套任务已撤除，不转成另一套任务或状态；保留 Replay 与能力映射修订。
- 工作目录：`d:\WorkSpace\agent-platform`。`openspec.cmd validate establish-verify-specifications --strict --no-interactive` 退出码 0，输出 `Change 'establish-verify-specifications' is valid`；`openspec.cmd validate --all --strict --no-interactive` 退出码 0，输出 `Totals: 1 passed, 0 failed (1 items)`。
- 按 TESTING §3.1 执行本地 Markdown 链接检查：退出码 0，输出 `Local Markdown links: OK (15 files)`；当前章节锚点人工核对，不沿用已删除章节的链接。
- `git --no-pager diff --check`：退出码 0，无空白错误；仅有 LF→CRLF 提示，未修改换行配置。
- `openspec.cmd templates --schema spec-driven --json`：退出码 0，四类模板均为 `source: package`；元数据、schema、官方模板与安装包均未修改。
- 定向检索既有工程入口、工程手册与活动变更：已删除的流程术语及章节引用无残留；AGENTS 中只保留明确禁止该机制的红线。
- `git --no-pager diff --name-status`、`git --no-pager diff --stat`：退出码 0，工作区净改动为 15 份既有 Markdown 文档（含前轮保留的契约修订），没有新增、删除或移动文件；回滚仅反向恢复本次相关 diff。
- 状态核对：以 UTF-8 读取 `openspec.cmd instructions apply --change establish-verify-specifications --json` 的输出可正常解析；任务统计只反映文档工作，不代表业务范围审阅或实现通过。
- 未覆盖项：7.5 独立审查、业务实施范围 Review、业务实现与测试、运行及部署验收。当前仍有业务规划阻塞项，不执行 sync/archive，也不宣称整个变更已可交付。
