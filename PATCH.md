# PATCH.md

> 记录本项目对上游脚手架的有意偏离，供上游升级时保留、适配或退役。
> 上游：FastapiAdmin（脚手架模板）。
> 约定参考 [PatchMD Draft 0.2.1](https://github.com/ElliotDrel/PATCH-md/blob/HEAD/SPEC.md)。

不记录：格式化、生成文件、锁文件、普通依赖升级、本地环境与密钥。

## agents-md-tracked

- **Status:** active
- **Intent:** 让 `AGENTS.md` 作为项目 AI 入口随仓库分发。
- **Why:** 上游 `.gitignore` 忽略 `AGENTS.md`，与本项目需要版本化协作规则冲突。
- **Behavior:** 根目录 `AGENTS.md` 被 Git 跟踪；本地学习资料目录继续忽略。
- **Scope:** `.gitignore`
- **Reconstruction:** 删除 `.gitignore` 中单独忽略 `AGENTS.md` 的行，保留本地学习资料目录的忽略规则；不要把上行规则整段覆盖。
- **Retire when:** 上游不再忽略 `AGENTS.md`。

## scaffold-migration-typing

- **Status:** active
- **Intent:** 脚手架迁移脚本使用 Python 3.11+ 类型写法。
- **Why:** 与项目类型检查基线一致，避免历史 `Union` 写法扩散。
- **Behavior:** 仅改类型注解；`revision` / `down_revision` 链与 `upgrade` / `downgrade` 行为不变。
- **Scope:** `backend/app/alembic/versions/2026_11_03_0900_a1b2c3d4e5f6.py`
- **Reconstruction:** 将 `Union[...]` 改为 `str | None` / `Sequence[...] | None`，导入改为 `collections.abc.Sequence`；不要改迁移逻辑。
- **Retire when:** 上游采用同等写法。

## project-plan-replaces-upstream-plan

- **Status:** active
- **Intent:** 全项目只保留一份计划真源。
- **Why:** 上游 `docs/PROJECT-PLAN.md` 与本项目 `docs/PLAN.md` 并存会造成优先级与门禁双份。
- **Behavior:** 只维护 `docs/PLAN.md`；`docs/PROJECT-PLAN.md` 不再恢复。
- **Scope:** `docs/`
- **Reconstruction:** 新增计划条目写入 `docs/PLAN.md`；不要从上游恢复 `PROJECT-PLAN.md`。
- **Retire when:** 不适用（长期约定）。

## remove-frontend-docs

- **Status:** active
- **Intent:** 删除与官网重复的 VitePress 文档站，减少维护面。
- **Why:** `frontend/docs/` 是独立子工程，不参与 CI、`deploy.sh` 或前端应用构建；站内有既有失效链接，内容与官网重复。
- **Behavior:** 仓库不再包含 `frontend/docs/`；品牌同步与一致性检查只覆盖 web / app / backend；`SKILL.md` 与 `CONTRIBUTING.md` 不再提供文档站启动命令。
- **Scope:** `frontend/docs/`、`scripts/sync-brand-assets.mjs`、`scripts/check-brand-consistency.mjs`、`scripts/design-tokens/generate.mjs`、`SKILL.md`、`CONTRIBUTING.md`、`.gitignore`
- **Reconstruction:** 如需恢复，应从上游重新引入完整的 docs 工程，并同步恢复三处脚本目标、`.gitignore` 规则与文档链接；不要只恢复目录。
- **Retire when:** 不适用（项目裁剪决定）。

## project-readme

- **Status:** active
- **Intent:** 根 README 作为本项目入口，不再照搬上游营销页。
- **Why:** 上游 README 描述 FastapiAdmin 全栈底座，与本项目 `module_verify` 定位不符。
- **Behavior:** `README.md` 只保留项目简介、快速开始、文档链接、质量门禁与上游致谢；`README.en.md` 不再存在；部署手册位于 `docs/engineering/DEPLOYMENT.md`。
- **Scope:** `README.md`、`README.en.md`、`docs/engineering/DEPLOYMENT.md`
- **Reconstruction:** 上游 README 不作为项目入口；升级时不要把上游营销页覆盖回来，部署内容写入 DEPLOYMENT.md。
- **Retire when:** 不适用（项目长期入口）。

## verify-plugin

- **Status:** active
- **Intent:** 以插件增量交付 `module_verify`，不改脚手架核心。
- **Why:** 保证上游升级安全；核心路由、认证、RBAC、调度与 `app/modules/ai` 保持原样。
- **Behavior:** 自研代码只落在 `backend/app/plugin/module_verify/**`、`frontend/web/src/{api,views}/module_verify/**` 与新增 `verify_*` 迁移；脚手架核心文件无业务改动。
- **Scope:** `backend/app/plugin/module_verify/`、`frontend/web/src/api/module_verify/`、`frontend/web/src/views/module_verify/`、`backend/app/alembic/versions/`
- **Reconstruction:** 上游升级时保留上述目录与迁移；若发现核心文件被改动，按 `AGENTS.md` §4 处理。
- **Retire when:** 不适用（项目主体）。

## ui-spec-aligned-to-implementation

- **Status:** active
- **Intent:** 让前端工程契约与本仓库实现、UI 验收入口保持一致。
- **Why:** 上游 `UI-ENGINEERING-SPEC.md` §2.3 写字典左栏 380，实际 `dict` 页为 300；`TESTING.md` 与 `design/07-frontend.md` 曾把 UI 验收指向视觉文档 `DESIGN-SPEC.md`；`docs/README.md` 承诺的 `ux/` 迁移未落地。
- **Behavior:** 字典左栏口径改为 300；UI 验收统一指向 `UI-ENGINEERING-SPEC.md`（视觉气质以 `DESIGN-SPEC.md` 为准）；文档索引去掉 `ux/` 迁移标注。
- **Scope:** `docs/UI-ENGINEERING-SPEC.md`、`docs/engineering/TESTING.md`、`docs/design/07-frontend.md`、`docs/README.md`
- **Reconstruction:** 上游升级时保留这几处修正，不要用上游原文覆盖；若上游已同步修正可删除本条。
- **Retire when:** 上游文档与本仓库实现一致且 UI 验收引用正确。

## web-verify-command-naming

- **Status:** active
- **Intent:** 统一项目自有的前端验收命令口径。
- **Why:** 上游 `SKILL.md` 用 `pnpm ts:check` / `pnpm build`，项目 `AGENTS.md` §7 用 `pnpm type-check` / `pnpm test` / `pnpm build:prod`，口径分散易误判。
- **Behavior:** 项目自有文档统一写 `pnpm type-check`、`pnpm test`、`pnpm build:prod`；`SKILL.md` 保持上游原文不改（上述脚本在 `package.json` 中均存在）；`UI-ENGINEERING-SPEC.md` §10 的 `pnpm build` 保留，该脚本自带 `vue-tsc --noEmit`。
- **Scope:** `docs/engineering/TESTING.md`（口径来源 `AGENTS.md` §7）
- **Reconstruction:** 新增验收命令以 `AGENTS.md` §7 为准；不要修改 `SKILL.md` 中的上游命令。
- **Retire when:** 上游 `SKILL.md` 与项目验收命令一致。
