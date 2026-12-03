# 输入输出与 Web 契约设计

> 对应需求：[requirements.md](../requirements.md) v5.2。本文定义 CLI、文件与脚手架 Web API 的最小运行契约；Web 复用现有认证、RBAC、插件发现和响应信封。

## 1. 契约目标

- 输入可校验；
- 结果可追溯；
- Trace 可回放；
- 报告可复跑；
- 文件格式简单稳定；
- Web 与 CLI 进入同一后端执行链。

## 2. 运行入口

建议提供以下逻辑命令，具体命令名可按项目实现调整：

| 命令 | 用途 |
|---|---|
| `data prepare` | 校验快照并生成数据清单 |
| `data samples` | 构建或校验调试集与留出集 |
| `run baseline` | 仅运行确定性基线 |
| `run agent` | 运行基线 + 困难样本 Agent |
| `trace replay` | 依据已保存 Trace 静态回放 |
| `eval compare` | 对比基线与 Agent |
| `demo run` | 运行面试演示样例 |

不要求实现为子命令，脚本或 notebook 单元均可，但必须能复跑。

## 3. 输入文件

### 3.1 CSV

最小列：

```csv
row_id,name,country,lei
1,示例公司,CN,
2,另一家公司,CN,529900TESTEXAMPLE001
```

### 3.2 JSONL

```jsonl
{"row_id":"1","name":"示例公司","country":"CN","lei":null}
{"row_id":"2","name":"另一家公司","country":"CN","lei":"529900TESTEXAMPLE001"}
```

### 3.3 输入约束

| 字段 | 必填 | 说明 |
|---|---|---|
| `row_id` | 是 | 样本内唯一 |
| `name` | 是 | 原始公司名，缺失时产生明确原因码 |
| `country` | 否 | 可选辖区 |
| `lei` | 否 | 可选 LEI |

约束：

- 文件编码明确；
- 坏行记录原因，不静默丢弃；
- 原始值保留；
- 重复 `row_id` 拒绝或明确报告。

## 4. 运行清单

每次运行生成 `manifest.json`：

```json
{
  "run_id": "run-001",
  "created_at": "2026-12-03T00:00:00Z",
  "data_version": "gleif-2026-12-02",
  "dataset_version": "samples-v1",
  "rule_version": "rule-v1",
  "prompt_version": "prompt-v1",
  "model_version": "model-v1",
  "agent_version": "agent-v1",
  "trace_schema_version": "trace-v1",
  "agent_enabled": true,
  "budget": {
    "max_steps": 6,
    "max_tool_calls": 8,
    "timeout_ms": 20000,
    "max_tokens": 4000
  }
}
```

## 5. 输出文件

### 5.1 基线结果 `baseline_results.jsonl`

```json
{
  "baseline_id":"baseline-1",
  "row_id":"1",
  "candidates":[
    {
      "lei":"529900TESTEXAMPLE001",
      "name":"示例公司",
      "jurisdiction":"CN",
      "score":0.96,
      "source":"lexical",
      "evidence":"normalized_name_exact"
    }
  ],
  "verdict":"AUTO",
  "reason_code": null,
  "score":0.96,
  "margin":0.21,
  "rule_version":"rule-v1",
  "data_version":"gleif-2026-12-02",
  "elapsed_ms":3
}
```

### 5.2 Agent 运行 `agent_runs.jsonl`

```json
{
  "agent_run_id":"agent-1",
  "row_id":"2",
  "baseline_id":"baseline-2",
  "status":"completed",
  "termination_reason":"CANDIDATE_READY",
  "total_tokens":820,
  "total_cost":0.0012,
  "elapsed_ms":2400,
  "tool_calls":[
    {
      "tool_call_id":"tool-1",
      "step_no":1,
      "tool_name":"search_entity",
      "status":"success",
      "args_digest":"sha256:...",
      "result_digest":"sha256:...",
      "elapsed_ms":120
    }
  ]
}
```

### 5.3 最终结果 `final_results.jsonl`

```json
{
  "decision_id":"decision-2",
  "row_id":"2",
  "verdict":"MULTI",
  "reason_code":"LOW_CONFIDENCE",
  "matched_lei":null,
  "matched_name":null,
  "matched_jurisdiction":null,
  "score":0.81,
  "margin":0.02,
  "candidate_source":"lexical,model",
  "rule_version":"rule-v1",
  "data_version":"gleif-2026-12-02",
  "dataset_version":"samples-v1",
  "trace_id":"trace-2",
  "agent_used":true,
  "termination_reason":"CANDIDATE_READY",
  "cost":0.0012,
  "elapsed_ms":2400,
  "decided_at":"2026-12-03T00:00:00Z"
}
```

### 5.4 Trace `traces.jsonl`

```json
{
  "event_id":"event-1",
  "trace_id":"trace-2",
  "row_id":"2",
  "step_no":1,
  "phase":"tool",
  "event_type":"tool.returned",
  "payload":{
    "tool_name":"search_entity",
    "status":"success",
    "candidate_count":2
  },
  "created_at":"2026-12-03T00:00:00Z"
}
```

## 6. 结果不变量

- 每行只有一个最终 `Decision`；
- `AUTO` 必须满足证据门槛；
- `agent_used=false` 时不得出现模型成本；
- Agent 失败行必须保留基线；
- Trace 标识与结果关联；
- 版本字段完整；
- 不静默覆盖旧结果。

## 7. 退出码

| 退出码 | 含义 |
|---|---|
| `0` | 运行完成，结果已输出 |
| `2` | 输入或配置错误 |
| `3` | 数据源不可用 |
| `4` | 运行失败，未形成完整结果 |
| `5` | 结果或 Trace 校验失败 |

退出码用于复跑自动化，不替代结果文件中的原因码。

## 8. 错误输出

错误至少包含：

- 阶段；
- 原因码；
- `row_id`（可定位时）；
- 是否可重试；
- 是否保留基线；
- 详细日志位置。

敏感信息不得进入错误输出。

## 9. 静态回放契约

输入：

- 原 Trace；
- 对应规则版本；
- 原结果文件。

输出：

- 回放结果；
- 不一致字段；
- 是否通过。

回放不得发起模型、工具或数据源调用。

## 10. 报告契约

评测报告至少包含：

- 版本信息；
- 样本量；
- 指标；
- 收益/退化样本；
- 成本与时延；
- 失败注入；
- 结论与限制。

报告格式可为 JSON 或 Markdown，但必须版本化保存。

## 11. Web API 逻辑契约

### 11.1 边界

- 只支持预置样例和单条自定义输入；
- 不支持 CSV/文件上传、批量作业、匿名调用或 SSE；
- 最终路径与字段命名按脚手架现有 API 风格确定，但下列逻辑能力不得缺失；
- 复用现有响应信封、认证、RBAC 和错误处理，不新建第二套协议；
- Web 只创建和查询作业，不直接调用模型或工具。

### 11.2 逻辑接口

| 能力 | 逻辑路径 | 说明 |
|---|---|---|
| 查询预置样例 | `GET /verify/demo/samples` | 返回样例标识、类型和说明 |
| 创建核验作业 | `POST /verify/jobs` | 接收预置样例或单条输入，返回 `job_id` |
| 查询作业状态 | `GET /verify/jobs/{job_id}` | 返回状态、进度摘要和错误信息 |
| 查询结果详情 | `GET /verify/jobs/{job_id}/result` | 返回基线、Agent、最终判定和版本 |
| 查询 Trace | `GET /verify/jobs/{job_id}/trace` | 返回关键事件，不暴露敏感参数 |
| 查询评测摘要 | `GET /verify/eval/summary` | 返回同集对照、收益/退化与限制 |
| 查询 badcase | `GET /verify/badcases/{badcase_id}` | 返回归因、改动和回归证据 |

### 11.3 创建作业请求

预置样例：

```json
{
  "sample_id": "demo-agent-effective-001"
}
```

单条自定义输入：

```json
{
  "input": {
    "name": "示例公司",
    "country": "CN",
    "lei": null
  }
}
```

约束：

- `sample_id` 与 `input` 必须二选一；
- `input.name` 必填且有长度限制；
- `country`、`lei` 可选，格式错误返回输入错误；
- 重复提交使用幂等键或明确提示，避免重复计费；
- 请求不包含规则、阈值、工具名或模型动作字段。

### 11.4 作业状态

| 状态 | 含义 | 前端行为 |
|---|---|---|
| `queued` | 已创建，等待执行 | 展示等待状态 |
| `running` | 后端执行中 | 轮询或刷新状态 |
| `completed` | 已形成最终结果 | 展示结果、Trace 和证据 |
| `failed` | 未形成有效结果 | 展示原因、是否可重试和日志定位信息 |

Agent 失败但基线有效时，作业通常为 `completed`，最终结果保留基线并记录 Agent 终止原因；只有未形成任何有效结果时才为 `failed`。

### 11.5 Web 结果映射

Web 结果复用现有逻辑实体：

- `BaselineResult`：基线候选、分数、分差和判定；
- `AgentRun`：是否调用、工具、用量、终止原因和降级；
- `Decision`：最终三档结论、原因码和依据；
- `TraceEvent`：模型、工具、候选、规则和终止事件；
- `EvalReport`：同集对照、收益/退化和成本时延；
- `Badcase`：期望、实际、归因、改动和回归。

不得为 Web 新建一套与文件结果不一致的判定模型。

### 11.6 错误与安全

| 情况 | 返回原则 |
|---|---|
| 未登录 | 复用现有未认证错误，不执行作业 |
| 无权限 | 复用现有权限错误，不泄露作业存在性 |
| 输入非法 | 返回字段级错误，不创建作业 |
| 数据源不可用 | 返回可理解错误，不伪造候选 |
| 模型不可用 | 有基线则完成并降级，无基线则失败 |
| 超时/超预算 | 终止作业，保留有效基线并记录原因 |
| Trace 缺失 | 结果可展示但必须标记证据不完整 |
| 密钥或敏感配置 | 任何响应、日志和页面均不得返回 |

## 12. 需求追溯

| 需求 | 设计落点 |
|---|---|
| 输入输出 | CSV/JSONL 输入、三档结论、依据字段 |
| FR-BASE | 基线结果文件 |
| FR-AGT | Agent 运行与工具调用文件 |
| FR-TRACE | Trace 事件与静态回放 |
| FR-EVAL/ITER | 报告、badcase、回归文件 |
| NFR-REPRO | manifest、版本、退出码、复跑入口 |
| FR-WEB | Web API、作业状态、结果/Trace/评测展示 |
| FR-OPS | 错误可定位、权限、预算与敏感信息边界 |
