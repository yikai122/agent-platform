# AI 任务卡模板

> 用法：复制下方模板到任务开头，填满 6 项后再让 AI 开工。缺项由人补齐，不得由 AI 自行假设。
> 规则依据：[AGENTS.md](../../AGENTS.md) §2；工程规范依据：[TEST.md §3](../design/TEST.md)。

## 模板

```markdown
### 任务：<一句话标题>

**目标**
<可观察的结果，不写"优化一下"这类无法验收的描述>

**契约依据**
- PLAN：<里程碑/条目>
- SRS/LLD：<章节或条款>
- TEST：<用例编号或 §3 规范项>

**允许改动**
- <文件或目录，尽量精确>

**禁止改动**
- <核心路由/认证/RBAC/调度/ai 模块/Docker/迁移历史等>

**验收命令**
```bash
<可复制执行，附通过标准>
```

**回滚点**
<撤销方式：revert 哪个提交、降级哪个开关、保留哪些数据>

**授权级别**
L0 / L1 / L2（L2 先给方案，确认后实施）
```

## 示例：verify 判定阈值调整

```markdown
### 任务：调整 AUTO 判定的最小 margin 并补边界测试

**目标**
margin 低于 0.10 时不再输出 AUTO，改为 MULTI 候选；同版本评测集错配数保持 0。

**契约依据**
- PLAN：M2 规则内核
- LLD：§判定与原因码
- TEST：§4.2 边界值、§10.2 离线评测

**允许改动**
- backend/app/plugin/module_verify/kernel/decide.py
- backend/app/plugin/module_verify/config.py
- backend/tests/test_module_verify_kernel.py

**禁止改动**
- docs/design/*（如需改契约先单独提任务）
- eval/data/* 真值与样本
- Docker、核心路由、迁移历史

**验收命令**
```bash
cd backend
uv run pytest -q tests/test_module_verify_kernel.py
uv run ruff check
uv run python -m app.plugin.module_verify.eval.run_eval
```

通过标准：单测全绿；评测错配 0；报告样本范围与数据版本未变。

**回滚点**
revert 本次提交；阈值常量回到 r1 基线值。

**授权级别**
L1（涉及阈值，合并前人工复核边界用例）
```

## 使用提示

- 允许改动清单越窄，审查成本越低；不要写"相关文件"。
- 验收命令必须能独立跑通，不依赖 AI 会话里的临时状态。
- L2 任务先要方案，不接受"边写边看"。
- 评测类任务必须写明样本范围、数据版本与复跑命令。
