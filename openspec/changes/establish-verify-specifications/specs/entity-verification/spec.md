# Spec Delta

## Purpose

定义从输入名称到候选匹配、风险判定与结果保存的确定性基线，确保核验结论有证据、可解释且不会越过自动放行门槛。

## ADDED Requirements

### Requirement: 名称归一化

系统 SHALL 在候选召回前对输入名称和参考名称执行一致的归一化，并保留原始输入以便追溯。

#### Scenario: 输入包含大小写或多余空白
- **WHEN** 输入名称存在大小写、首尾空白或常见格式差异
- **THEN** 系统使用归一化名称进行匹配，同时保留原始输入

### Requirement: 候选召回

系统 SHALL 根据归一化名称与识别信息召回可能匹配的参考实体，不得在无候选证据时直接给出身份结论。

#### Scenario: 未找到候选实体
- **WHEN** 参考数据中不存在满足召回条件的候选
- **THEN** 系统不得声称输入名称与某个实体确定匹配，并记录未召回原因

### Requirement: 候选排序

系统 SHALL 按可解释的相似度、识别信息和辖区一致性对候选排序，并保留排序依据。

#### Scenario: 多个候选名称相似
- **WHEN** 多个候选与输入具有相近相似度
- **THEN** 系统按照既定排序规则输出候选顺序及对应证据，不只给出单一结论

### Requirement: 三档风险判定

系统 SHALL 为每次核验输出 `AUTO`、`MULTI` 或 `UNABLE` 之一，并给出与该档位一致的原因。

#### Scenario: 证据不足以自动放行
- **WHEN** 证据不足但存在需要人工进一步区分的候选
- **THEN** 系统输出 `MULTI`，并列出需要人工关注的原因

#### Scenario: 无法形成可靠结论
- **WHEN** 输入或参考数据无法支持可靠核验
- **THEN** 系统输出 `UNABLE`，并说明阻塞条件

### Requirement: 原因码契约

系统 SHALL 为每行结果至少记录一个主要原因码。最小原因码集合 SHALL 包含 `INPUT_NAME_MISSING`、`NO_CANDIDATE`、`LOW_CONFIDENCE`、`CANDIDATE_OVERFLOW`、`COUNTRY_MISMATCH`、`MODEL_UNAVAILABLE`、`AGENT_TIMEOUT`、`AGENT_STEP_LIMIT_REACHED`、`AGENT_LOOP_DETECTED`、`AGENT_OUTPUT_INVALID`、`AGENT_BUDGET_EXHAUSTED`、`TOOL_TIMEOUT`、`TOOL_ERROR`、`DATA_SOURCE_UNAVAILABLE` 和 `DATA_QUALITY_CONFLICT`；新增原因码 SHALL 记录触发条件、分类和验收方式。

#### Scenario: 原因码扩展验收
- **WHEN** 本轮新增成功、缺证据或增强终止原因
- **THEN** 按以下触发条件记录并以对应测试验收：`AUTO_EVIDENCE_SATISFIED`（全部门槛通过）、`MULTIPLE_CANDIDATES`（多候选）、`EVIDENCE_INCOMPLETE`（缺少辖区/LEI/必要证据），均属确定性判定；`MODEL_NOT_CONFIGURED`（未配置）、`USAGE_UNAVAILABLE`（用量未知）、`AGENT_SECURITY_REJECTED`（越权请求）属增强终止；`EXECUTOR_CRASH`、`TRACE_WRITE_FAILED`、`TRACE_MISSING`、`REPLAY_MISMATCH`分别表示租约失效、Trace写入失败、回放资料缺失与差异。各码以对应正常/失败注入测试验收，不把增强失败码替换成基线结论。

#### Scenario: 输入缺少公司名称
- **WHEN** 输入行缺少公司名称
- **THEN** 系统输出 `INPUT_NAME_MISSING`，不得伪造候选或自动放行

#### Scenario: 新增原因码
- **WHEN** 现有原因码无法表达一种已确认失败类别
- **THEN** 变更说明记录新原因码的触发条件、分类和验收方式后再启用

### Requirement: 基线结果保存

系统 SHALL 保存每次基线核验的输入行标识、原始与归一化名称、候选及来源、匹配 LEI/名称/辖区、分数与分差、最终结论与原因码、规则版本、数据快照版本、样本集版本、Trace 标识、是否使用 Agent、成本、时延与终止原因，以支持复跑与审计。

#### Scenario: 完成一次基线核验
- **WHEN** 系统生成核验结果
- **THEN** 系统保存足以复现该次核验的最小结果集，且包含规格列出的全部字段

### Requirement: 同集基线对照

系统 SHALL 在相同样本集和相同统计口径下比较人工、基线与增强 Agent 的结果，禁止混用不同样本集得出优劣结论。

#### Scenario: 对比多种核验方式
- **WHEN** 报告比较人工、基线或 Agent 的准确率与覆盖率
- **THEN** 报告使用相同样本集、相同真值和相同统计口径

### Requirement: AUTO 证据门槛

基线 SHALL 仅在候选唯一、LEI 明确、辖区一致、必要字段完整、数据源状态可用且达到阈值与分差要求时输出 `AUTO`。

#### Scenario: 尝试自动放行
- **WHEN** 任一 AUTO 证据条件不满足
- **THEN** 基线不得输出 `AUTO`，并记录对应的 `MULTI` 或 `UNABLE` 原因码

#### Scenario: 辖区证据缺失
- **WHEN** 名称相似但输入或候选缺少可比较的有效辖区
- **THEN** 不假定辖区一致，输出非AUTO结论及EVIDENCE_INCOMPLETE

#### Scenario: 所有门槛满足
- **WHEN** 唯一有效候选及全部AUTO证据条件满足
- **THEN** 输出AUTO及AUTO_EVIDENCE_SATISFIED，保留全部判定证据
