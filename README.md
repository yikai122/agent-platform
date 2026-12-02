# Agent Platform · module_verify

基于 FastapiAdmin 脚手架的插件式名单核验模块：导入数据 → 归一化/匹配 → Agent 候选 → 规则判定 → trace/改判/回滚 → 导出/评测。

## 能力范围

- 三档判定 `AUTO / MULTI / UNABLE`，原因码闭集
- 单 Agent 受控环、工具白名单、预算与终止矩阵
- trace / replay，改判与回滚留痕
- 离线评测、badcase 归因、回归对比
- 只读旁路：文档 RAG 问答、MCP 只读工具

## 快速开始

### 后端

```bash
cd backend
uv sync
uv run main.py run --env=dev
```

首次运行前按 [backend/README.md](backend/README.md) 准备 `.env.dev` 与环境变量；迁移与种子数据随启动执行。

### 前端

```bash
cd frontend/web
pnpm install
pnpm dev
```

> 默认种子账号：`super` / `admin` / `user`，密码均为 `123456`；首次登录后立即修改。
>
> 端口、环境变量与演示种子见 [backend/README.md](backend/README.md) 与 [frontend/web/README.md](frontend/web/README.md)。

## 文档

- [docs/README.md](docs/README.md)：文档索引与唯一真源
- [docs/architecture.md](docs/architecture.md)：架构速览
- [docs/requirements.md](docs/requirements.md)：需求与验收口径
- [docs/PLAN.md](docs/PLAN.md)：里程碑、门禁与回滚
- [docs/engineering/TESTING.md](docs/engineering/TESTING.md)：测试与验收方案
- [AGENTS.md](AGENTS.md)：AI 协作规则
- [PATCH.md](PATCH.md)：与上游脚手架的偏离记录

## 质量门禁

```bash
cd backend
uv run ruff check app/plugin/module_verify/
uv run pytest -q

cd frontend/web
pnpm type-check
pnpm test
pnpm build:prod
```

## 部署

部署流程、密钥轮换、巡检与回滚见 [docs/engineering/DEPLOYMENT.md](docs/engineering/DEPLOYMENT.md)；故障处置见 [docs/engineering/RUNBOOK.md](docs/engineering/RUNBOOK.md)。

## 与上游关系

本项目基于 [FastapiAdmin](https://github.com/fastapiadmin/FastapiAdmin) 脚手架，以插件方式接入 `module_verify`，不修改脚手架核心。上游能力、社区与支持渠道见上游项目。

## License

MIT，见 [LICENSE](LICENSE)。
