# 01 领域模型与数据

> 来源：HLD §7；LLD §4。
> 上位：[architecture.md](../architecture.md)｜相关：[02-job-lifecycle.md](./02-job-lifecycle.md)、[06-api-contract.md](./06-api-contract.md)｜索引：[README.md](./README.md)

---

## 1. 数据架构

| 表 | 关键内容 | 状态 |
|---|---|---|
| `verify_job` | 状态、总数、版本快照（含 data_version/dataset_version/prompt_version）、成本汇总、run_mode、replay_of/retry_of | 本期使用 |
| `verify_row` | 原始字段、三档结论、依据字段（含 data_source/data_version）、status、attempt_no、复核状态 | 本期使用 |
| `verify_trace` | attempt_no、步骤、工具、工具版本、观察摘要、决策、token、终止原因、耗时 | 本期使用 |
| `verify_decision` | 改判/回滚，只追加 | 本期使用 |
| `verify_alias` | 情节记忆：别名、来源、置信度、TTL、状态 | 本期使用 |
| `verify_embedding` | 语义记忆/RAG：实体、向量、模型版本、索引版本 | 本期使用 |
| `verify_document` | 文档 RAG：来源、版本、解析状态、校验和、索引版本 | 本期使用（默认关闭，demo 实例可开） |
| `verify_doc_chunk` | 文档切块：内容、页码/偏移、向量、索引版本 | 本期使用（默认关闭，demo 实例可开） |
| `verify_mcp_call` | MCP 调用：调用方、工具、参数摘要、状态、耗时 | 本期使用 |
| `verify_demo_seed` | 演示种子：版本、数据集、样例作业、评测/迭代报告引用 | 本期使用（默认关闭，demo 实例可开） |
| `verify_dataset` | 数据清单：来源、版本、快照、校验和、记录数、真值来源、标注人、许可 | 本期使用 |
| `verify_eval_report` | 评测报告：数据集版本、指标、消融、失败注入、结论 | 本期使用 |
| `verify_badcase` | badcase：来源、row/trace 引用、期望/实际、归因、状态 | 本期使用 |
| `verify_iteration` | 改动登记：范围、关联 badcase、预期影响、责任人、生效版本 | 本期使用 |
| `verify_iteration_report` | 迭代报告：归因分布、改动清单、回归结果、前后对比、结论 | 本期使用 |
| `verify_review` | 复核队列：状态、领取人、SLA、判定 | 设计预留 |
| `verify_shadow_run` | Shadow 运行与差异指标 | 设计预留 |

数据规则：

- 所有业务表继承底座 `ModelMixin`；
- JSON 列统一 `JSONType`；pgvector 列单独适配；
- 软删除 `is_deleted`；审计只追加；
- 数据分级：公开/商业敏感/PII；外发只发必要字段与公开 LEI；
- 数据保留/删除策略可配；
- 数据清单、评测报告与迭代报告是“数据真实可用”的审计证据，不可无版本覆盖。

---

---

## 2. 数据模型

| 表 | 关键字段 |
|---|---|
| `verify_job` | id, uuid, name, status, total_rows, data_source, data_date, data_version, dataset_version, rule_version, agent_version, prompt_version, prompt_hash, model_version, tool_versions(JSON), index_version, embedding_version, trace_schema_version, config_snapshot(JSON), run_mode, replay_of, retry_of, cancel_requested, model_calls, tool_calls, embedding_calls, prompt_tokens, completion_tokens, total_tokens, estimated_cost, elapsed_ms, created_id, created_time, finished_at |
| `verify_row` | id, job_id, row_no, raw_name, raw_country, verdict, reason_code, status(PENDING/RUNNING/RETRY_WAIT/COMPLETED/FAILED_FINAL/SKIPPED), lei, matched_name, matched_jurisdiction, score, candidate_source, rule_version, data_source, data_version, index_version, dataset_version, trace_id, attempt_no, max_attempts, retry_reason, next_retry_at, evidence(JSON), review_status, decided_at |
| `verify_trace` | id, trace_id, job_id, row_id, attempt_no, step_no, iteration, phase(rule/plan/act/observe/decision), decided_by(rule/model/tool), tool, tool_version, input(JSON), output(JSON), observation_digest(JSON), decision(JSON), verdict_attempt(bool), prompt_tokens, completion_tokens, total_tokens, error_code, termination_reason, elapsed_ms, created_time |
| `verify_decision` | id, row_id, from_verdict, to_verdict, operator_id, reason, created_time（只追加） |
| `verify_alias` | id, raw_name, alias_name, country, lei, source_decision_id, confidence, status(active/revoked), expires_at, created_id, created_time, revoked_at, revoke_reason |
| `verify_embedding` | id, entity_key, name, country, lei, embedding(vector), model_version, index_version, source(gleif/alias), status, created_time |
| `verify_dataset` | id, dataset_id, name, source, version, snapshot_path, checksum, record_count, truth_source, labeler, reviewer, license, status, created_time |
| `verify_eval_report` | id, report_id, dataset_version, baseline_versions(JSON), candidate_versions(JSON), metrics(JSON), ablation(JSON), failure_injection(JSON), conclusion, report_path, created_id, created_time |
| `verify_badcase` | id, source(eval/override/unable/low_score), job_id, row_id, trace_id, expected, actual, attribution(enum), attribution_note, status(open/attributed/fixed/wontfix), created_id, created_time, updated_time |
| `verify_iteration` | id, change_id, change_type(prompt/tool/rule/threshold/model), change_scope(JSON), badcase_ids(JSON), expected_impact, owner_id, baseline_versions(JSON), candidate_versions(JSON), status(draft/regressing/passed/failed/active/rolled_back), experiment_id, variant, assignment_key, sample_size, created_time |
| `verify_iteration_report` | id, report_id, iteration_id, attribution_stats(JSON), change_list(JSON), regression(JSON), comparison(JSON), conclusion, report_path, created_id, created_time |
| `verify_document` | id, doc_id, name, source, version, checksum, parse_status, chunk_count, index_version, status, created_id, created_time |
| `verify_doc_chunk` | id, doc_id, chunk_no, content, page_no, offset, embedding(vector), index_version, status |
| `verify_mcp_call` | id, caller_id, tool, args_digest, result_status, elapsed_ms, trace_id, created_time |
| `verify_demo_seed` | id, seed_version, dataset_id, dataset_version, job_id, eval_report_id, iteration_report_id, status, created_time |

**核心表 ER 图（当前已实现）**

```mermaid
erDiagram
    verify_job ||--o{ verify_row : "1:N (job_id)"
    verify_job ||--o{ verify_trace : "1:N (job_id)"
    verify_row ||--o{ verify_trace : "1:N (row_id)"
    verify_row ||--o{ verify_decision : "1:N (row_id)"

    verify_job {
        int id PK
        string uuid UK
        string name
        string status
        int total_rows
        string run_mode
        int created_id
        datetime created_time
        datetime finished_at
    }

    verify_row {
        int id PK
        int job_id FK
        int row_no
        string raw_name
        string raw_country
        string verdict "AUTO/MULTI/UNABLE"
        string reason_code
        string status
        string lei
        float score
        string candidate_source
        int attempt_no
        datetime decided_at
    }

    verify_trace {
        int id PK
        string trace_id
        int job_id FK
        int row_id FK
        int attempt_no
        int step_no
        string phase
        string decided_by
        string tool
        string tool_version
        int total_tokens
        string termination_reason
        datetime created_time
    }

    verify_decision {
        int id PK
        int row_id FK
        string from_verdict
        string to_verdict
        int operator_id
        string reason
        datetime created_time
    }
```

> 图中只画已建表的 4 张核心表；其余 11 张设计表见上表，待对应里程碑落地后再补关系。`verify_trace` 是 replay 唯一真源，`verify_decision` 只追加。
> 图中 `FK` 表示逻辑引用；当前 4 张表未建物理外键约束，是否落库在 M3/M4 迁移评审时决定。`verify_row.next_retry_at` 为 M4 行级重试的计划字段，M2 最小字段集尚未落库。

设计预留表（本期不建或建表但明确未使用）：`verify_review`、`verify_shadow_run`。

规则：

- 所有业务表继承底座 `ModelMixin`；需要创建人/更新人审计时继承 `UserMixin`（自动提供 `created_id/updated_id/deleted_id` 与关系属性），也可按需显式声明 `created_id`；JSON 列用 `JSONType`；向量列用 pgvector 类型；
- 公共审计列以脚手架为准：`ModelMixin` 提供 `created_time / updated_time / deleted_time`；`UserMixin` 提供 `created_id / updated_id / deleted_id` 及对应关系属性；`created_by / updated_by / deleted_by` 不是数据库列名；
- 表结构设计参考 Agno 的 `traces/spans/evals/knowledge` 拆分，但不使用 `agno_*` 表；verify 表自持，运行时不依赖 Agno（[ADR-25](../decisions/README.md)）；
- 软删除 `is_deleted`；审计只追加；
- `verify_trace` 是 replay 唯一真源；唯一键为 `(job_id, row_id, attempt_no, step_no)`；外部调用先写意图再补结果，`output.usage_status=unknown` 表示调用结果或用量待对账；
- `verify_embedding` 的 `index_version` 必须与作业快照一致；
- `verify_dataset` 是数据真实性证据；作业/行/导出的 `data_version/dataset_version` 必须能回指到它；
- `verify_eval_report` 必须绑定数据集、规则、模型、prompt、tool、索引版本；
- `verify_badcase` 的归因是闭集，必须能回指 `row_id/trace_id`；`verify_iteration` 未通过回归不得置为 `active`；
- `verify_iteration_report` 必须绑定改动前后版本与数据集版本，且可一键复跑；
- `verify_document/verify_doc_chunk` 只在文档 RAG 开启时使用；索引版本独立，重建期间旧索引可查；
- 文档切块不得进入 `BLOCK/DECIDE`；问答引用必须能回指 `doc_id/chunk_id`；
- `verify_mcp_call` 只记录调用，不参与判定；MCP 失败不影响作业状态；
- `verify_demo_seed` 只记录演示种子，不参与业务判定；种子必须可回指真实数据/版本，禁止伪造；
- 时间字段统一存 UTC，接口与页面按 `settings.TIMEZONE` 展示；Excel 导出前把 aware datetime 转为 naive；
- pgvector 列仅在 PostgreSQL 生效；SQLite 单测使用替身列或跳过向量用例，集成测试使用 PostgreSQL 16 + pgvector；
- 设计预留表不得以半成品出现在菜单/接口/页面；
- `FAILED_FINAL` 行即隔离列表，只读展示，可人工改判或新作业处理；不自动重试。

### 2.1 迁移与回填

所有 `verify_*` 变更走 Alembic，按 expand → backfill → switch → contract：

1. **expand**：新增列可空或带 `server_default`，不改旧列类型；
2. **backfill**：分批回填，记录批次、行数与校验和；
3. **switch**：代码双读/双写过渡后再切主路径；
4. **contract**：确认无旧代码依赖后再收紧非空或删除旧列。

要求：必须提供 downgrade；升级后校验行数、关键字段空值率、`attempt_no/retry_of` 默认值；业务迁移中禁止夹带删除历史数据的 DDL。

---
