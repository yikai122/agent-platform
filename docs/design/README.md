# 设计文档索引（v5.2 冻结范围）

> 上位需求：[requirements.md](../requirements.md) v5.2。本文档体系设计“最小可运行闭环 + 脚手架演示网站 + 现有链路上线”，不设计生产级 Agent 平台。
>
> 文件名已按 Agent 项目文档规范调整；文档编号保持稳定，避免破坏需求与测试引用。

| 文档 | 当前主题 | 对应需求 |
|---|---|---|
| [00-architecture.md](./00-architecture.md) | 最小闭环架构、脚手架集成、模块边界、数据流、运行形态、安全与可复现 | 项目定位、冻结范围、非功能需求 |
| [01-domain-and-artifacts.md](./01-domain-and-artifacts.md) | 逻辑实体、文件产物、标识、版本与生命周期 | 数据与真值、依据字段、Trace |
| [02-execution-flow.md](./02-execution-flow.md) | 批次执行流程、基线、规则判定、失败降级 | 确定性基线、业务定义、执行顺序 |
| [03-agent-runtime.md](./03-agent-runtime.md) | 最小受控 Agent、工具契约、终止、Trace/Replay | 最小 Agent、Agent 能力边界 |
| [04-scope-and-evolution.md](./04-scope-and-evolution.md) | 当前范围、Web/上线边界、非目标、未来演进触发条件 | 明确不做、范围变更管理 |
| [05-evaluation-and-iteration.md](./05-evaluation-and-iteration.md) | 数据集、指标、对照评测、badcase 归因与回归 | 评测、效果迭代、证据真实性 |
| [06-io-contracts.md](./06-io-contracts.md) | CLI、CSV/JSONL、Web API、结果文件、Trace 与报告契约 | 输入输出、Web、权限、可复现 |
| [07-demo-and-repro.md](./07-demo-and-repro.md) | 演示网站、自助测试、上线验收、复跑步骤与面试证据 | 展示材料、Web、上线、完成定义 |

## 阅读顺序

1. 先读 [00-architecture.md](./00-architecture.md) 建立最小闭环与脚手架集成全貌；
2. 数据与样本读 [01-domain-and-artifacts.md](./01-domain-and-artifacts.md) 和 [05-evaluation-and-iteration.md](./05-evaluation-and-iteration.md)；
3. 基线与判定读 [02-execution-flow.md](./02-execution-flow.md)；
4. Agent 与 Trace 读 [03-agent-runtime.md](./03-agent-runtime.md)；
5. 运行与 Web 契约读 [06-io-contracts.md](./06-io-contracts.md)；
6. 演示站与上线读 [07-demo-and-repro.md](./07-demo-and-repro.md)；
7. 范围边界与未来演进读 [04-scope-and-evolution.md](./04-scope-and-evolution.md)。

## 设计原则

- 需求是唯一范围真源，设计不得自行扩大范围；
- CLI 用于复跑，Web 用于面试官自助演示；
- Web 不承载判定逻辑，所有入口进入同一后端执行链；
- 复用 FastapiAdmin 的认证、RBAC、菜单、插件发现、响应信封和部署链路；
- 先基线、后 Agent；Agent 无收益也是有效实验结论；
- 最终判定权属于规则内核；
- 所有关键结论必须落到文件、Trace、版本化报告和可回滚的部署记录；
- 文档完成不代表工程完成，未实现能力不得伪装成当前设计的一部分。
