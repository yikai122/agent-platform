# 设计文档索引

> 由 HLD / LLD 拆分并合并而来；每篇文档已按主题连续编号，HLD/LLD 原章节号仅保留在文首“来源”行用于溯源。
> 上位：[architecture.md](../architecture.md)｜决策：[decisions/README.md](../decisions/README.md)

| 文档 | 主题 | 来源 |
|---|---|---|
| [00-architecture.md](./00-architecture.md) | 架构原则、上下文、选型、模块、部署、安全架构、风险、工程约定 | HLD §1-§5、§8、§11；LLD §1、§19、§20-§21 |
| [01-domain-model.md](./01-domain-model.md) | 领域模型、数据表、迁移与回填 | HLD §7；LLD §4 |
| [02-job-lifecycle.md](./02-job-lifecycle.md) | 作业状态机、执行器、规则内核、人机协同、SSE | HLD §4.2、§6.1、§6.6；LLD §6、§7.8、§12、§15 |
| [03-agent-runtime.md](./03-agent-runtime.md) | Agent 环、工具、模型网关、Trace/Replay、可观测 | HLD §6.2、§9；LLD §7、§10、§11、§13 |
| [04-rag-memory.md](./04-rag-memory.md) | 记忆与 RAG 入库、索引、检索、问答 | HLD §6.4-§6.5；LLD §8、§9 |
| [05-eval-iteration.md](./05-eval-iteration.md) | 数据与评测、效果迭代、Shadow 预留 | HLD §6.3、§6.7、§6.9；LLD §14 |
| [06-api-contract.md](./06-api-contract.md) | 统一契约、认证、接口清单、配置、MCP | HLD §6.8；LLD §2、§3、§5、§18 |
| [07-frontend.md](./07-frontend.md) | 前端架构、页面、组件、演示种子 | HLD §4.4；LLD §16、§17 |

## 阅读顺序

1. 先读 [architecture.md](../architecture.md) 建立边界与模块概念；
2. 按任务选主题：数据 → 01，作业/判定 → 02，Agent/Trace → 03，RAG → 04，评测 → 05，接口 → 06，前端 → 07；
3. 决策背景查 [decisions/README.md](../decisions/README.md)。
