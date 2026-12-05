# 外部参考索引

> 本目录只保存非规范性外部参考，不属于 OpenSpec 产物，不参与需求审批、实现验收或完成判定。
> 工程全局通过本索引访问外部参考；具体文件不直接链接进工程规格或工程手册。

| 文件 | 用途 | 边界 |
|---|---|---|
| [范围裁决基线](./scope-baseline.md) | 知识点四档裁决、适用域与选做触发条件 | 不复制需求正文，不记录实现进度 |
| [岗位求职意图与能力映射](./job-map.md) | 岗位定位、JD 能力映射、面试表达、展示话术与求职取舍 | 不虚构具体 JD，不作为产品行为或验收依据 |

## 成熟工程接口参考

- [Agno v2.5.8 Agent run路由](https://github.com/agno-agi/agno/blob/v2.5.8/libs/agno/agno/os/routers/agents/router.py)：运行提交/查询分离；许可证Apache-2.0已核实。不引入其会话或业务运行时。
- [OpenAI Agents SDK v0.6.5 Function Schema](https://github.com/openai/openai-agents-python/blob/v0.6.5/src/agents/function_schema.py)：Pydantic严格工具Schema；许可证MIT已核实。
- [OpenAI Agents SDK工具循环说明](https://openai.github.io/openai-agents-python/running_agents/)：工具调用关联、有界循环与失败边界；本项目执行权仍由程序规则控制。

上述材料仅是接口模式参考；具体采纳及不采纳理由由活动变更design记录，不以外部默认行为覆盖项目规格。

## 使用规则

1. 产品行为、当前行为和变更增量只以 `openspec/specs/` 与活动变更规格为准。
2. 外部参考与规格冲突时，以已确认的规格为准。
3. 工程文档不复制外部参考正文，只保留指向本索引的入口。
4. 新增外部参考必须说明用途、来源和边界，并由本索引统一管理。
