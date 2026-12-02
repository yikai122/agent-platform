# 更新日志

记录 FastapiAdmin 脚手架与本项目的显著变更。格式参考 [Keep a Changelog](https://keepachangelog.com/zh-CN/1.1.0/)，分类使用 Added / Changed / Deprecated / Removed / Fixed / Security；版本号遵循 [SemVer](https://semver.org/lang/zh-CN/)。

## [Unreleased]

### Added

- **2026-12-02** `module_verify` 插件基线：插件发现、`GET /verify/ping`、`module_verify:*` 权限码、菜单幂等迁移、前端占位页
- **2026-12-02** `verify_job / verify_row / verify_trace / verify_decision` 四张核心表与 Alembic 迁移
- **2026-08-19** 存储模块（文件浏览 / 传输 / 工作流）、内部聊天与工作流功能增强

### Changed

- **2026-12-02** 协作与文档基线：AGENTS 对齐 agents.md 标准、任务卡模板、Diátaxis 文档导航、ADR 改用 MADR 模板、OpenAPI 唯一真源说明
- **2026-12-02** 文档结构批次 1：单一索引、architecture 速览、PATCH.md；SRS → `requirements.md`，TEST → `engineering/TESTING.md`，任务卡 / runbook / 覆盖率基线归位
- **2026-12-02** 根 README 重写为项目入口，部署手册迁至 `docs/engineering/DEPLOYMENT.md`，删除英文 README
- **2026-12-02** 设计文档批次 2：HLD/LLD 拆为 `docs/design/00-07`（8 篇），25 条 ADR 收敛为 `decisions/README.md` 索引，删除过渡单体
- **2026-12-02** 远程比对回补：PLAN 增加分阶段效果目标
- **2026-09-06** 全线 README 校正（根 / backend / web / 小程序 / 文档工程）
- **2026-09-06** 定时任务与存储路由重构：`app/api/v1/routers.py` 表驱动挂载，新增存储域控制器
- **2026-09-06** 后端模块结构调整：业务模块从 `api/v1` 下沉至 `app/modules/`；调度器优雅停机逻辑合并至 `SchedulerUtil.shutdown()`；健康检查路由调整
- **2026-09-03** 存储与工作流模块重构，调整目录结构与初始化逻辑
- **2026-08-16** Auth IP 归属地处理优化，缓存与展示调整
- **2026-08-13** 前端统一使用设计令牌替换硬编码颜色值
- **2026-08-11** 小程序统一 `wd-text` 组件，优化页面配置

## [3.0.0] - 2026-08-10

### Added

- 项目初始基础结构与配置
- 控制台启动状态显示数据库类型
