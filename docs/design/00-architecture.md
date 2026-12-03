# 最小闭环架构设计

> 对应需求：[requirements.md](../requirements.md) v5.2。本文定义支撑冻结范围的最小架构，不代表生产级平台实现。

## 1. 架构目标

本架构需要支撑一条端到端证据链：

```text
公开数据 → 固定样本 → 确定性基线 → 困难样本 Agent 增强
        → 规则判定 → Trace → 对照评测 → badcase 回归
        → 脚手架演示网站 → 现有链路上线
```

架构目标：

1. **可运行**：不依赖完整平台也能执行；
2. **可复现**：数据、样本、规则、Prompt 和模型版本可定位；
3. **可解释**：任一结论可回到候选、证据和规则；
4. **可对照**：基线与 Agent 使用同一数据集和指标；
5. **可降级**：Agent 失败不劣化有效基线；
6. **可演示**：面试官可通过脚手架网站自助运行并查看证据；
7. **最小够用**：不引入与闭环无关的基础设施。

## 2. 非目标

本架构不提供：

- 生产级 Agent 平台；
- 多用户、多租户、权限中心；
- 在线服务 SLA、容灾和灰度；
- 复杂管理后台；
- CSV 批量上传和公开匿名执行；
- 文档 RAG、MCP、长期记忆；
- 通用工作流引擎和 Multi-Agent；
- 大规模分布式执行。

## 3. 运行形态

项目采用以下组合形态：

| 形态 | 适用情况 | 约束 |
|---|---|---|
| 命令行脚本 | 固定数据集离线实验与复跑 | 必须保留，关键实验可脚本化 |
| 脚手架演示网站 | 面试官自助测试与证据展示 | 复用 `frontend/web`、认证、RBAC、菜单和响应信封 |
| 现有链路部署 | 演示环境发布与回滚 | 复用 Nginx、后端服务和 `deploy.sh` |

不论采用哪种入口，都必须进入同一后端执行链，并产出可持久化的结果、Trace 和评测报告。

## 4. 逻辑模块

```text
verify/
├── data/               # 数据获取、快照、质量检查、样本构建
├── baseline/           # 归一化、召回、排序、三档判定
├── agent/              # 受控循环、工具、输出校验、预算
├── decision/           # 最终判定与 AUTO 证据门槛
├── trace/              # 执行事件、静态回放
├── eval/               # 指标、对照报告、失败注入
├── iteration/          # badcase、归因、变更、回归
├── demo/               # 预置样例、报告展示、复跑入口
├── web/                # 单条输入、作业状态、结果/Trace/评测展示
└── ops/                # 现有链路部署、健康检查、日志、备份与回滚
```

模块名可按现有代码结构调整，但职责不得合并到模型层。

## 5. 核心数据流

### 5.1 基线路径

```text
InputRow
  → normalize
  → recall candidates
  → rank candidates
  → rule decision
  → BaselineResult
```

### 5.2 Agent 增强路径

```text
BaselineResult（未达 AUTO）
  → build context
  → controlled Act/Observe loop
  → tool observations
  → merged candidates
  → rule decision(recompute)
  → FinalResult
```

### 5.3 证据路径

```text
InputRow + BaselineResult + AgentRun + RuleDecision
  → Trace
  → EvalReport
  → Badcase
  → ChangeRecord
  → RegressionReport
```

### 5.4 Web 演示路径

```text
预置样例或单条输入
  → 创建验证作业
  → 同一后端基线/Agent/规则执行链
  → 作业状态与结果查询
  → Trace、评测和 badcase 展示
```

Web 层不得复制规则、阈值或 Agent 编排，也不得直接调用模型或工具服务。

## 6. 关键边界

### 6.1 模型与规则

- 模型只产候选、搜索建议和不确定性说明；
- 模型不能直接产出有效最终 verdict；
- 规则内核独占最终判定权；
- Agent 新增候选必须重新经过规则判定。

### 6.2 Agent 与基线

- 基线已 AUTO 的行不进入 Agent；
- Agent 启动前的有效结果必须保留；
- Agent 失败、超时或非法输出时回到基线；
- 不得为了展示 Agent 而强制所有行走 Agent。

### 6.3 数据与指令

- 工具结果、名称字段和外部内容一律视为数据；
- 外部内容不能修改系统 Prompt、工具白名单或判定规则；
- 模型上下文只包含当前样本所需字段。

### 6.4 调试与留出

- 调试集用于规则、Prompt 和阈值调整；
- 留出集只用于最终对照和回归；
- 留出集结果不得反向用于调参。

## 7. 版本与配置

最小版本信息包括：

| 版本 | 作用 |
|---|---|
| `data_version` | 固定 GLEIF 快照 |
| `dataset_version` | 固定样本集与划分 |
| `rule_version` | 固定归一化、召回和判定规则 |
| `prompt_version` | 固定 Agent Prompt |
| `model_version` | 固定模型标识与关键参数 |
| `agent_version` | 固定 Agent 流程与工具集合 |
| `trace_schema_version` | 固定 Trace 结构 |

版本信息必须进入结果、Trace 和评测报告。

## 8. 错误处理

| 失败 | 处理原则 |
|---|---|
| 输入缺名称 | 直接 `UNABLE + INPUT_NAME_MISSING` |
| 基线无候选 | 保留结果，可进入 Agent 尝试补全 |
| 模型不可用 | 保留基线，记录 `MODEL_UNAVAILABLE` |
| 工具超时/错误 | 记录原因，继续有限重试或终止 |
| 输出不合法 | 拒绝该输出，必要时终止 |
| 超预算/超步数 | 立即终止，保留基线 |
| 数据源不可用 | 不伪造结果，明确失败 |
| Trace 写入失败 | 标记证据不完整，不得宣称可回放 |

## 9. 安全设计

- 工具只读，不提供 Shell、SQL、任意 HTTP；
- 工具白名单在运行前确定；
- 模型输入最小化；
- 密钥只从环境变量或本地安全配置读取；
- 日志和 Trace 不记录密钥、完整请求头；
- 公开数据许可和再分发限制可查；
- 演示网站复用现有认证与 RBAC，不提供匿名执行；
- Web 接口不得绕过工具白名单、Schema、预算或规则判定；
- 页面、日志和 Trace 不展示密钥、数据库地址或完整环境变量。

## 10. 可复现设计

一次可复现实验必须固定：

1. 数据快照与校验和；
2. 样本集版本与划分；
3. 规则和阈值；
4. Prompt 和模型；
5. Agent 工具集合与预算；
6. 随机种子（模型支持时）；
7. 执行环境与依赖版本。

复跑结果允许存在模型非确定性，但必须报告差异，不得静默覆盖。

## 11. 需求追溯

| 需求域 | 架构落点 |
|---|---|
| FR-DEF | 项目目标、冻结范围、完成标准 |
| FR-DATA | data 模块、版本与样本契约 |
| FR-BASE | baseline 与 decision 模块 |
| FR-AGT | agent 模块、受控循环与降级 |
| FR-TRACE | trace 模块、执行事件与回放 |
| FR-EVAL | eval 模块、同集对照与失败注入 |
| FR-ITER | iteration 模块、badcase 与回归 |
| FR-SHOW | demo 模块、样例与复跑材料 |
| FR-WEB | web 模块、脚手架集成、结果/Trace/评测展示 |
| FR-OPS | ops 模块、现有链路部署、健康检查与回滚 |
| NFR-EXPL/REPRO/SEC | 版本、Trace、文件契约、安全边界 |
