# 测试与验收方案（TEST）

| 项 | 内容 |
|---|---|
| 文档编号 | AGP-TEST-001 |
| 版本 | v1.3 |
| 状态 | 初稿（待评审） |
| 日期 | 2026-12-01 |
| 上游 | [SRS.md](./SRS.md)、[HLD.md](./HLD.md)、[LLD.md](./LLD.md) |
| 参考 | [COVERAGE-PLAN.md](../COVERAGE-PLAN.md)（历史基线：后端 1240 passed / 行覆盖 97%；前端 vitest 94 passed） |

> v1.1：名单核验的验收标准、测法与追溯由原项目计划文档（§7.5、§18）迁入本文件（§4.7、§8、§10），A0–A20 为本项目验收编号。
> v1.2：补充规则基线实测（§4.8），含 L1/L2/L3 四指标、延迟与 badcase。
> v1.3：底座功能用例（§4.1–4.6）改为引用平台基线；本文只保留 verify 用例、实测与验收。

---

## 1. 测试策略

采用分层测试金字塔 + 接口三路径原则：

| 层级 | 目标 | 载体 |
|---|---|---|
| 单元测试 | 工具函数、校验、权限收集、CRUD 条件、调度分支 | `backend/tests/test_*_unit.py`、`test_*_helpers.py` |
| 集成测试 | 真实 PostgreSQL + Redis 下的控制器/服务/迁移 | `backend/tests/test_integration_*_pg.py`、`test_integration_*_redis.py` |
| 契约测试 | 191 条路由的成功/参数校验/未登录/无权限 | `TestClient` + pg 集成用例 |
| 前端组件测试 | 关键组件与工具函数 | `frontend/web` vitest |
| 端到端/手工 | 登录、菜单权限、AI 对话、画布编排、verify 页面壳 | 手工 + 浏览器巡检 |
| 安全测试 | 越权、令牌、上传、加密、限流 | 专项用例（§6） |

**三路径要求**：每个接口至少验证 ①成功 ②参数校验失败（422/业务码） ③未登录或权限不足（401/403）。

约定：测试先设置 `TESTING`/SQLite 等环境再导入应用，见 [tests/conftest.py](file:///d:/WorkSpace/agent-platform/backend/tests/conftest.py)；`pytest-asyncio` 为 `auto` 模式（[pyproject.toml](file:///d:/WorkSpace/agent-platform/backend/pyproject.toml#L152-L154)）。

---

## 2. 环境与命令

### 2.1 后端

```powershell
cd backend
uv sync --all-extras
uv run pytest -q                                   # 全量
uv run pytest tests/test_integration_ai_controller_pg.py -q   # 单文件
uv run pytest --cov=app --cov-report=term-missing  # 覆盖率
uv run ruff check .                                # 静态检查
```

- 集成用例依赖 PostgreSQL 与 Redis（连接串由测试环境变量/配置注入）。
- 迁移一致性：`uv run alembic upgrade head`，相关用例 `test_migrations.py`、`test_alembic_migrations_unit.py`。

### 2.2 前端

```powershell
cd frontend/web
pnpm install
pnpm test          # vitest run
pnpm lint          # eslint + prettier + stylelint
pnpm build         # vue-tsc --noEmit + vite build
```

### 2.3 联调环境

```powershell
cd backend; uv run main.py run --env=dev     # 8001
cd frontend/web; pnpm dev                     # 5180，base /web，代理 /api/v1
```

默认开发账号：`admin / 123456`（[README.md](file:///d:/WorkSpace/agent-platform/README.md#L373)）。

---

## 3. 测试范围与优先级

底座功能（认证/系统/监控/任务/AI/文件/代码生成/迁移）的测试由平台维护，基线见 [COVERAGE-PLAN](../COVERAGE-PLAN.md)（1240 passed / 行覆盖 97%）。本文只维护 `module_verify` 的用例与验收（§4.7、§4.8、§8）。

---

## 4. 功能测试用例矩阵



### 4.7 名单核验插件（VER）

**现状用例（已实现）**

| 用例 | 现状 | 预期 |
|---|---|---|
| `GET /verify/ping` | 已实现 | 无权限 403；有权限返回 `pong` 与用户名 |

**设计用例（待实现，映射 SRS §3.8 与 A 编号）**

| 用例 | 覆盖 | 预期（判据） |
|---|---|---|
| 导入与建作业 | FR-01 / A2 | 100 行含脏数据导入成功，坏行带原因码 |
| 运行与状态机 | FR-02 / A3 | 202 返回；`PENDING→RUNNING→DONE`；终态幂等 |
| 三档与依据 | FR-02、FR-04 / A3 | 三档齐全；抽 50 行一致率 ≥95%；重跑字段级一致（排除 id/时间戳） |
| 错配红线 | FR-03 / A4 | 注入集错配计数 = 0 |
| 模型补名 | FR-05 / A5 | 模型候选全落 `MULTI`，AUTO 计数 = 0 |
| 时间线 SSE | FR-13 / A6 | 阶段事件 ≤2s 到达；序列完整率 100% |
| 单行 trace | FR-14 / A7 | `step_no/tool/elapsed_ms` 齐全率 100%；UNABLE 必带原因码 |
| metrics | FR-15 / A8 | 调用次数/耗时/P95/成本齐备，与实测误差 ≤5% |
| 改判与回滚 | FR-07 / A9 | 决策表有记录，回滚生效 |
| 导出 | FR-08 / A10 | 列头与契约一致，Excel 不乱码 |
| 筛选分页 | FR-09 / A11 | 1000 行 P95 ≤300ms |
| 权限 | FR-10 / A12 | viewer 直调改判接口 403 |
| 取消 | FR-11、NFR-13 / A13 | 按钮置灰；在途返回后 `model_calls` 不再增长；终态 `CANCELLED` |
| 降级 | FR-06 / A14 | 断网/摘凭证均出 `MODEL_UNAVAILABLE`，作业不中断 |
| 有界环 | FR-17、NFR-11 / A17 | 第 6 步截断；非白名单 0 次执行；越权 `verdict` 0 次生效 |
| replay | FR-18、NFR-12 / A18 | `model_calls=0`；与 fresh 字段级一致 |
| 续跑 | NFR-13 / A19 | kill 重启后已完成行不重算，trace 条数不变 |
| 语义召回对照 | FR-16 / A15 | 开关各跑一次出对比表；关闭时零向量调用 |
| 配置化 | FR-12 / A16 | 改 YAML 调预算，不重启生效 |
| 知识库问答 | FR-19、NFR-14 / A20 | 引用具体行/字段；问答前后结论不变、`verify_trace` 不新增 |

### 4.8 规则基线实测（r1，2026-12-01）

数据与评测集：GLEIF 中国辖区 **1000 条**索引；取前 200 条构造三档劣化样本（固定种子 20261201）。

| 档 | 样本 | AUTO | 准确率 | 召回率 | 错配率 | 无法判断率 | 平均最高分 | P95 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| L1 原名 | 200 | 200 | 100% | 100% | 0 | 0 | 1.000 | 21.9ms |
| L2 去后缀/插空格 | 200 | 200 | 100% | 100% | 0 | 0 | 1.000 | 20.9ms |
| L3 英文别名/词序扰动 | 114 | 0 | N/A | 0% | 0 | 100% | 0.484 | 22.6ms |
| **总体** | **514** | **400** | **100%** | **77.8%** | **0** | **22.2%** | **0.886** | **21.5ms** |

- **成本**：规则基线 `model_calls = 0`、token = 0、成本 = 0；延迟 P50 12.2ms。
- **红线**：错配 0/514，FR-03 满足。
- **结论**：归一化对 L1/L2 有效；L3 全部降级为 `UNABLE / LOW_CONFIDENCE`，平均最高分仅 0.484，说明纯字符相似度无法跨语言——这是 M4 模型补名要解决的档位，也是"模型只补候选、不进 AUTO"的验证场景。
- **口径说明**：L3 仅 114 条，其余 86 条样本无英文别名，未强行生成；因此 L3 不报百分比外推，只作方向证据。
- **badcase 样例**：`(shanghai) e-commerce anton paar` → 真值「安东帕电子商务（上海）有限公司」，top 0.500；`technology crealights` → 真值「北京海光芯正科技股份有限公司」，top 0.511。
- **复现**：`cd backend` 后依次执行 `python -m app.plugin.module_verify.eval.gleif_fetch`、`build_dataset`、`run_eval`，报告落 `eval/data/eval_report.json`。

---

## 5. 接口契约测试清单

对 191 条已实现路由执行统一检查；verify 设计态 11 条（LLD §8.6）在落地后纳入，总数 201。

1. **鉴权**：无 token → 401；有 token 无权限 → 403（公开接口除外）。
2. **参数**：缺失必填/类型错误/越界 → 校验错误结构与统一信封一致。
3. **成功**：返回 `code=200/201`、`success=true`、`data` 符合 schema。
4. **分页**：`page_size>100` 被拒；`order_by` 非法 JSON 被拒。
5. **软删除**：删除后查询口径一致。
6. **写操作审计**：写接口产生操作日志记录（`OperationLogRoute`）。

建议以“控制器 × 三路径”生成参数化用例，按域分组维护。

---

## 6. 安全测试

| 编号 | 场景 | 预期 |
|---|---|---|
| SEC-01 | 篡改/过期 JWT | 401，不泄露内部信息 |
| SEC-02 | refresh 重复使用 | 旧 refresh 失效 |
| SEC-03 | 越权访问（无权限 token） | 403 |
| SEC-04 | WS 无 token / 无 `chat:query` | 关闭码 4001 / 4003 |
| SEC-05 | 普通用户调用 AI 工具 | 工具列表为空，无越权数据 |
| SEC-06 | 上传路径穿越（`../`）、双扩展名、伪造 MIME | 拒绝或安全落盘 |
| SEC-07 | 超大文件（>10MB） | 拒绝 |
| SEC-08 | 密码/令牌类 Redis 键读取 | 返回值脱敏 |
| SEC-09 | AI 密钥落盘 | Redis 中为 Fernet 密文 |
| SEC-10 | 生产 CORS 未配置 | 不下发跨域许可头（严格模式启动失败） |
| SEC-11 | 登录暴力尝试 | 60s/10 次限流生效 |
| SEC-12 | 软删除数据越权读取 | 不可见 |
| SEC-13 | 插件路由冲突/导入失败 | 启动失败并给出明确错误 |
| SEC-14 | AI `base_url` 任意填写（当前） | **风险项**：需白名单后才可验证拦截 |
| SEC-15 | SQL 注入尝试 | ORM 参数化，无注入 |

---

## 7. 性能与稳定性测试

| 项 | 方法 | 观察指标 |
|---|---|---|
| 列表性能 | 大数据量分页查询 | P95 响应时间、SQL 次数 |
| AI 流式 | 多用户并发 WS | 首字节延迟、错误率、断连清理 |
| SSE | 通知/健康流长连接 | 连接数上限、内存增长 |
| 调度稳定性 | 多 worker + 频繁增删任务 | 无重复执行、无任务丢失 |
| 导入/导出 | 用户/工单 Excel 批量 | 内存峰值、超时行为 |
| 启动校验 | 插件/路由异常场景 | 启动耗时与失败信息可读性 |
| verify 批量 | 100 行作业（行级并发 4） | 批次耗时 ≤60s；单行 P95 |
| verify 列表 | 1000 行筛选 + 分页 | P95 ≤300ms |
| verify 问答 | 详情页问答并发 | 响应时间；不影响作业执行 |

---

## 8. 验收与准出标准

| 编号 | 标准 |
|---|---|
| AC-01 | 后端 `uv run pytest` 全绿；无跳过未说明的 P0 用例 |
| AC-02 | 后端行覆盖率不低于既有基线（参考 97%，见 COVERAGE-PLAN）；新增代码有对应用例 |
| AC-03 | `uv run ruff check .` 无新增问题 |
| AC-04 | 前端 `pnpm test`、`pnpm build` 通过；`pnpm lint` 无新增问题 |
| AC-05 | 191 条路由完成三路径抽样（每个域 P0 接口全覆盖） |
| AC-06 | 安全用例 SEC-01~13 全部通过；SEC-14 有明确风险登记与排期 |
| AC-07 | 关键业务流程手工验收通过：登录→菜单权限→定时任务→画布运行→AI 对话 |
| AC-08 | 迁移在空库可一键 `upgrade head`，种子数据初始化成功 |
| AC-09 | verify 主链路 3 分钟点通：导入→运行→时间线→trace→metrics→改判→导出（A1–A10） |
| AC-10 | 错配计数 = 0（注入集）；replay 整批 `model_calls=0` 且字段级一致（A4、A18） |
| AC-11 | viewer 改判接口 403，改判/导出按钮不可见（A12） |
| AC-12 | 知识库问答只读隔离：问答前后行结论与 `verify_trace` 条数不变（A20） |

---

## 9. 缺陷分级与处理时限

| 级别 | 定义 | 处理 |
|---|---|---|
| S1 致命 | 数据丢失/越权/服务不可用 | 立即修复，阻断发布 |
| S2 严重 | 核心功能不可用、权限绕过 | 当版本内修复 |
| S3 一般 | 非核心功能异常、体验问题 | 排期修复 |
| S4 轻微 | 文案、样式、日志 | 可延后 |

---

## 10. 需求追溯示例

| 需求 | 测试用例/文件 |
|---|---|
| VER-01（M1） | `test_module_verify_m1.py` |
| VER-01~09 / FR-01~19 | §4.7 设计用例；`test_module_verify_*`（M3 起） |
| FR-01~04 | §4.8 规则基线 + 端到端用例（A2–A4） |
| FR-17 有界环 | 假模型注入用例（A17） |
| FR-18 replay | `model_calls=0` 断言（A18） |
| FR-19 知识库问答 | 只读隔离用例（A20） |

底座既有需求的追溯见底座仓库与 [COVERAGE-PLAN](../COVERAGE-PLAN.md)。
