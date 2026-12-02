# 参与贡献 🎉

欢迎任何形式的贡献 —— 代码、文档、Bug 反馈、功能建议。

## 快速链接

- 📖 **项目文档**: [service.fastapiadmin.com](https://service.fastapiadmin.com/)
- 🐛 **反馈 Bug**: [GitHub Issues](https://github.com/fastapiadmin/FastapiAdmin/issues) | [Gitee Issues](https://gitee.com/fastapiadmin/FastapiAdmin/issues)
- 💡 **功能建议**: 先提 Issue 讨论，再动手写代码
- 📝 **开发规范**: [代码风格指南](https://service.fastapiadmin.com/guide/guidelines)
- 🎨 **UI 规范（强制）**: [docs/DESIGN-SPEC.md](./docs/DESIGN-SPEC.md)
- 💬 **社区交流**: 见上游 [FastapiAdmin](https://github.com/fastapiadmin/FastapiAdmin)

## 开始之前

1. 先搜索现有 [Issues](https://github.com/fastapiadmin/FastapiAdmin/issues)，避免重复提交
2. 较大改动建议先开 Issue 讨论方案
3. 遵循 [提交信息规范](https://service.fastapiadmin.com/guide/guidelines)

## 本项目协作约定

本项目在 FastapiAdmin 脚手架上以插件方式开发，除上游规则外还需遵守：

- **先任务卡**：按 [TASK-CARD.md](./docs/engineering/TASK-CARD.md) 填满 6 项后再开工；模型、迁移、接口签名、依赖、CI、Docker 属 L2，先给方案并确认。
- **提交信息**：遵循 [Conventional Commits](https://www.conventionalcommits.org/zh-hans/)：`feat|fix|docs|refactor|test|chore|perf|build|ci(scope): 描述`。
- **验收命令**：与 [TESTING.md §3](./docs/engineering/TESTING.md) 一致。
  - 后端：`cd backend; uv run ruff check app/plugin/module_verify/; uv run pytest -q`
  - 前端：`cd frontend/web; pnpm type-check; pnpm test; pnpm build:prod`
  - 迁移：`uv run main.py revision` / `upgrade`，并验证 `downgrade -1`
- **文档真源**：优先级看 PLAN，需求看 SRS，契约看 HLD/LLD，用例看 TEST；不新增第二份计划或规范。
- **脚手架边界**：保留上游默认行为；修改 `app/core/`、认证、RBAC、调度、`app/modules/ai` 前必须先确认。

## 本地开发环境

```bash
# 后端
cd backend && uv sync && uv run main.py run --env=dev

# 前端
cd frontend/web && pnpm install && pnpm run dev

# 小程序（uni-app，微信开发者工具导入 dist/dev/mp-weixin）
cd frontend/app && pnpm install && pnpm dev:mp-weixin
```

## Pull Request 流程

1. Fork 仓库，创建功能分支（`feature/xxx` 或 `bugfix/xxx`）
2. 完成修改，使用约定式提交信息
3. 运行检查：`ruff check`（后端）/ `pnpm lint`（前端）
4. 提交 PR 到 **`dev`** 分支
5. 等待审核 —— 我们会尽快回复

## 贡献者协议

提交贡献即表示你同意将代码以项目的 [MIT 协议](./LICENSE) 开源。

---

**每一点贡献都很重要 —— 从修复错别字到开发新功能。感谢！❤️**
