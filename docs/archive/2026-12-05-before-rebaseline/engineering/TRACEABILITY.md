# 需求输入与交付证据追溯

> 归档快照（2026-12-05）：仅保留重编排前的历史文本，不作为当前实施依据。正文中的状态与命令仅代表归档时记录。
> [归档索引](../../README.md) · [当前入口](../../../engineering/TRACEABILITY.md)

> 当前起点：需求已接收，业务规格尚未建立，开发与验收未开始。本文件不依据现有代码或旧任务继承进度。
> 下表保留 [需求输入](../requirements.md) 到设计参考、验收要求的初始映射，不新增需求，也不表示已经编写或运行了测试。
> 活动变更开始后按 [WORKFLOW](../../../engineering/WORKFLOW.md) 补充 OpenSpec 链路；未产生真实证据前不得标记已完成。

## 0. OpenSpec 追溯链

`需求输入编号 → change/proposal → capability/Requirement/Scenario → tasks → 测试与真实输出 → 独立审查 → 主规格与归档`

初始 `specs/`、活动 changes 和 archive 均无业务产物，因此不预填 change 名称、测试文件或完成记录。创建实际变更后，在对应需求行补充规格/变更链接；归档后更新为稳定归档路径。

下列“原设计参考”只保留历史编号；原 design/00—07 已按新结构移除，对应列待首个 OpenSpec 变更替换为规格链接。“验收要求”指 TESTING 中的计划覆盖；二者均不能替代批准后的 Scenario 与测试证据。

## 1. 功能需求追溯

| 需求输入 | 原设计参考（文档已移除） | 验收要求 | 预期证据 | 证据状态 |
|---|---|---|---|---|
| FR-DEF-01 | requirements §5.1 | TESTING §16 | JD 映射表 | 待补 |
| FR-DEF-02 | requirements §1.2/§5.1 | TESTING §1/§16 | 假设与验证结果 | 待补 |
| FR-DEF-03 | requirements §2 | TESTING §16 | 冻结范围说明 | 待补 |
| FR-DEF-04 | requirements §9.2 | TESTING §16 | 完成定义核对 | 待补 |
| FR-DATA-01 | design/01 | TESTING §4 | 数据清单 | 待补 |
| FR-DATA-02 | design/01 | TESTING §4 | 质量报告 | 待补 |
| FR-DATA-03 | design/05 | TESTING §4 | 分层样本说明 | 待补 |
| FR-DATA-04 | design/05 | TESTING §4 | 样本划分与哈希 | 待补 |
| FR-DATA-05 | design/01/05 | TESTING §4 | 真值说明 | 待补 |
| FR-DATA-06 | design/05 | TESTING §4 | 合成样本标记 | 待补 |
| FR-DATA-07 | design/01/06 | TESTING §4 | manifest 与校验和 | 待补 |
| FR-BASE-01 | design/02 | TESTING §5 | 归一化测试 | 待补 |
| FR-BASE-02 | design/02 | TESTING §5 | 候选召回结果 | 待补 |
| FR-BASE-03 | design/02 | TESTING §5 | 排序与分差结果 | 待补 |
| FR-BASE-04 | design/02 | TESTING §5 | 三档结果与原因码 | 待补 |
| FR-BASE-05 | design/06 | TESTING §5 | 基线结果文件 | 待补 |
| FR-BASE-06 | design/05 | TESTING §5/§8 | 同集对照报告 | 待补 |
| FR-AGT-01 | design/02/03 | TESTING §6 | 零调用证明 | 待补 |
| FR-AGT-02 | design/03 | TESTING §6 | 受控循环 Trace | 待补 |
| FR-AGT-03 | design/03 | TESTING §6 | 工具失败模式说明 | 待补 |
| FR-AGT-04 | design/03 | TESTING §6 | Schema 测试 | 待补 |
| FR-AGT-05 | design/02/03 | TESTING §6/§15 | 判定隔离测试 | 待补 |
| FR-AGT-06 | design/03 | TESTING §6/§14 | 预算与终止记录 | 待补 |
| FR-AGT-07 | design/03 | TESTING §6/§14 | 降级结果 | 待补 |
| FR-AGT-08 | design/03 | TESTING §6/§15 | 注入测试 | 待补 |
| FR-AGT-09 | design/03/06 | TESTING §6/§7 | 工具调用记录 | 待补 |
| FR-AGT-10 | design/03 | TESTING §6 | 终止原因分布 | 待补 |
| FR-TRACE-01 | design/01/06 | TESTING §7 | Trace 关联关系 | 待补 |
| FR-TRACE-02 | design/03/06 | TESTING §7 | 完整 Trace | 待补 |
| FR-TRACE-03 | design/01/02 | TESTING §7 | 判定依据 | 待补 |
| FR-TRACE-04 | design/03 | TESTING §7 | 回放报告 | 待补 |
| FR-TRACE-05 | design/03/06 | TESTING §7/§15 | 脱敏检查 | 待补 |
| FR-EVAL-01 | design/05 | TESTING §8 | 指标口径说明 | 待补 |
| FR-EVAL-02 | design/05 | TESTING §8 | 质量报告 | 待补 |
| FR-EVAL-03 | design/05 | TESTING §8 | 效率报告 | 待补 |
| FR-EVAL-04 | design/05 | TESTING §8 | 分组报告 | 待补 |
| FR-EVAL-05 | design/05 | TESTING §8 | 收益/退化清单 | 待补 |
| FR-EVAL-06 | design/05 | TESTING §8/§14 | 失败注入报告 | 待补 |
| FR-EVAL-07 | design/05/06 | TESTING §8 | 版本化报告 | 待补 |
| FR-EVAL-08 | design/05 | TESTING §8 | 限制说明 | 待补 |
| FR-ITER-01 | design/05 | TESTING §9 | badcase 清单 | 待补 |
| FR-ITER-02 | design/05 | TESTING §9 | 归因记录 | 待补 |
| FR-ITER-03 | design/05 | TESTING §9 | 改动假设 | 待补 |
| FR-ITER-04 | design/05 | TESTING §9 | 回归报告 | 待补 |
| FR-ITER-05 | design/05 | TESTING §9 | 前后对比 | 待补 |
| FR-ITER-06 | design/05 | TESTING §9 | 防过拟合说明 | 待补 |
| FR-ITER-07 | design/05 | TESTING §9 | 无效迭代记录 | 待补 |
| FR-SHOW-01 | design/07 | TESTING §10 | 三档样例 | 待补 |
| FR-SHOW-02 | design/07 | TESTING §10 | Agent 增量样例 | 待补 |
| FR-SHOW-03 | design/07 | TESTING §10 | badcase 展示材料 | 待补 |
| FR-SHOW-04 | design/07 | RUNBOOK §2—§8 | 复跑记录 | 待补 |
| FR-SHOW-05 | design/07 | TESTING §10 | 边界说明 | 待补 |
| FR-WEB-01 | design/07 | TESTING §11 | 演示首页走查 | 待补 |
| FR-WEB-02 | design/07 | TESTING §11 | 预置样例记录 | 待补 |
| FR-WEB-03 | design/06/07 | TESTING §11 | 单条输入记录 | 待补 |
| FR-WEB-04 | design/06/07 | TESTING §11 | 作业状态记录 | 待补 |
| FR-WEB-05 | design/06/07 | TESTING §11/§12 | 结果详情与一致性记录 | 待补 |
| FR-WEB-06 | design/06/07 | TESTING §11/§12 | Trace 展示记录 | 待补 |
| FR-WEB-07 | design/07 | TESTING §11/§12 | 评测/badcase 展示记录 | 待补 |
| FR-WEB-08 | design/00/06/07 | TESTING §11 | 脚手架复用与权限检查 | 待补 |
| FR-WEB-09 | design/00/06/07 | TESTING §11/§12 | 同链路与无前端判定检查 | 待补 |
| FR-WEB-10 | design/07 | TESTING §11 | 五态走查 | 待补 |
| FR-OPS-01 | design/00/07 | TESTING §13 | 现有链路发布记录 | 待补 |
| FR-OPS-02 | design/07 | TESTING §13 | 环境配置核对 | 待补 |
| FR-OPS-03 | design/07 | TESTING §11/§13 | 演示账号与权限记录 | 待补 |
| FR-OPS-04 | design/07 | TESTING §13 | 健康检查记录 | 待补 |
| FR-OPS-05 | design/07 | TESTING §13 | 日志排障记录 | 待补 |
| FR-OPS-06 | design/06/07 | TESTING §11/§13/§14 | 预算与重复提交测试 | 待补 |
| FR-OPS-07 | design/07 | TESTING §13 | 备份与回滚记录 | 待补 |
| FR-OPS-08 | design/07 | TESTING §13 | 部署证据包 | 待补 |
| FR-OPS-09 | design/06/07 | TESTING §11/§13 | 公网访问白名单与权限检查记录 | 待补 |
| FR-OPS-10 | design/06/07 | TESTING §11/§13 | 仓库发布卫生、脱敏与数据暴露检查记录 | 待补 |

## 2. 非功能需求追溯

| 需求输入 | 原设计参考（文档已移除） | 验证方式 | 证据状态 |
|---|---|---|---|
| 可解释性 | design/00/01/03 | Trace 与判定依据检查 | 待补 |
| 可复现性 | design/00/05/06 | 同版本复跑与差异报告 | 待补 |
| 安全与合规 | design/00/03/06/07 | 注入、脱敏、工具白名单、权限检查 | 待补 |
| 公网暴露面 | design/06/07 | TESTING §11/§13、RUNBOOK §10 | 待补 |
| 成本与复杂度 | design/03/05/07 | 预算测试与成本报告 | 待补 |
| 证据真实性 | design/05/07 | 报告、网站与原始产物核对 | 待补 |
| Web 一致性 | design/06/07 | TESTING §12 | 待补 |
| 部署可回滚 | design/07 | TESTING §13、RUNBOOK §10 | 待补 |

## 3. 完成定义追溯

| 完成条件 | 对应需求 | 必要证据 |
|---|---|---|
| JD 映射完整 | FR-DEF-01 | JD 映射表 |
| 数据可查 | FR-DATA-01/02/07 | 数据清单、质量报告、校验和 |
| 样本分离 | FR-DATA-03/04/05 | 样本说明、真值说明 |
| 基线可运行 | FR-BASE-01~05 | 命令、结果、复跑记录 |
| Agent 可运行 | FR-AGT-01~10 | 命令、Trace、失败注入 |
| 判定隔离 | FR-AGT-05、FR-BASE-04 | 越权输出与规则测试 |
| Trace 完整 | FR-TRACE-01~05 | 至少一条完整 Trace |
| 对照评测 | FR-EVAL-01~07 | 同集对照报告 |
| badcase 回归 | FR-ITER-01~07 | badcase 与回归报告 |
| 如实记录失败 | FR-EVAL-05/08、FR-ITER-07 | 退化与无效迭代记录 |
| 关键实验可复跑 | FR-SHOW-04 | RUNBOOK 与复跑日志 |
| 展示闭环 | FR-SHOW-01~05 | 展示材料与走查记录 |
| 网站自助测试 | FR-WEB-01~10 | 预置样例、单条输入、结果/Trace/评测记录 |
| 网站结果一致 | FR-WEB-05~07 | Web 与后端产物对照记录 |
| 公网暴露面合规 | FR-OPS-03/09/10 | 权限、秘密扫描、脱敏与发布检查记录 |
| 演示环境可回滚 | FR-OPS-01~08 | 发布、健康检查、备份与回滚记录 |

## 4. 证据状态更新规则

- `待补`：本轮没有采集到该项验收证据，不对未经检查的代码或数据作存在性判断；
- `部分具备`：有部分产物，但未覆盖全部验收要点；
- `已具备`：产物存在，且可按 RUNBOOK 复核；
- `不适用`：只允许用于明确不在冻结范围的能力，并记录原因。

不得仅因为文档存在、tasks 已勾选或 change 已归档而把运行证据标记为“已具备”。证据至少注明适用版本、对应场景、实际命令/操作、结果与可复核位置；原始日志和敏感数据不直接放入公开仓库。
