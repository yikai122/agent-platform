# 04 RAG 与记忆

> 来源：HLD §6.4-§6.5；LLD §8、§9。
> 上位：[architecture.md](../architecture.md)｜相关：[03-agent-runtime.md](./03-agent-runtime.md)、[05-eval-iteration.md](./05-eval-iteration.md)｜索引：[README.md](./README.md)

---

## 1. RAG 召回与问答

```text
离线：GLEIF/别名 → 实体级记录 → embedding → pgvector 索引（带版本）
在线：semantic_search_entity（默认关）→ 过滤/rerank/去重 → 候选（source=semantic）
问答：规则条款 + 当前作业 trace 摘要 → 检索 → 回答 + 结构化引用
```

- 语义召回只产候选，最高 MULTI；
- 来源标识与存储来源分开：`verify_embedding.source=gleif` 的实体 RAG 候选用 `semantic`，`source=alias` 的语义记忆候选用 `memory`；别名/语义记忆即使通过向量检索也不得标为 `semantic`；
- 关闭时零嵌入/零查询；
- 索引不可用回退词法；
- 问答只读，不写 trace、不改判定；
- 文档 RAG 为独立旁路：真实文档集 → 解析/切块/去重 → 独立索引版本 → 只读问答与引用；
- 文档 RAG 默认关闭，关闭时零嵌入/零查询；不得参与 `BLOCK/DECIDE`，不得导致任何 AUTO；
- 文档索引重建期间旧索引可查，切换原子；失败回退为“未命中”。

---

## 2. 记忆（能力边界）

```text
工作记忆：单行步骤摘要/预算（内存）
情节记忆：verify_alias（人工确认，带来源/TTL/撤销）
语义记忆：verify_embedding（别名/实体向量）
```

- 记忆只产候选（`source=memory`），最高 MULTI；
- 禁止模型自动写；错误记忆可撤销；
- 作业记录记忆版本；replay 用 trace 快照，不重新检索。

---

## 3. 记忆（存储与回放）

| 层 | 存储 | 写入 | 读取 | 回放 |
|---|---|---|---|---|
| 工作记忆 | 环内状态 | 自动 | 每步 | trace 重放 |
| 情节记忆 | `verify_alias` | 人工确认/审批 | BLOCK/PLAN | trace 快照 |
| 语义记忆 | `verify_embedding` | 离线/审批 | 语义召回 | trace 快照 |

规则：

- 只产候选，`source=memory`，最高 MULTI；
- 禁止模型自动写；
- 别名必须有来源、置信度、TTL、状态；
- 错误别名可撤销；冲突按 LEI/辖区；
- 作业记录记忆版本；replay 不重新检索。

---

---

## 4. RAG

### 4.1 入库

- 源：GLEIF 规范名、别名、翻译名；首期不接第二实时数据源；
- 实体级一条记录，不做文本 chunk；
- embedding 默认 `text-embedding-3-small`（1536 维），私有化可换 `bge-m3`（1024 维）；模型名与维度随 `embedding_version/index_version` 固定，换模型必须重建索引；离线预计算；
- 写入 `verify_embedding`，带 `index_version`、`model_version`、`source`；
- 实体 RAG 不做文本 chunk；文档级切块与问答见 §4.5。

### 4.2 索引

- pgvector `vector(1536)`（默认）；换 1024 维模型时新建独立索引版本，不与旧索引混查；
- HNSW：`m=16`、`ef_construction=64`、`ef_search=40`；数据量 <10 万也可用 IVFFlat `lists=100`，按索引版本二选一，不混用；
- 按 `country/status` 过滤；
- 全量重建 + 增量别名更新；
- 版本化：`index_version`；支持回滚；
- 扩展缺失/索引失败：回退词法 + 告警。

### 4.3 检索

1. 词法召回先执行；
2. 语义 Top-K（默认 5）+ `country/status` 过滤；
3. RRF 融合（`k=60`）词法与向量结果，再按名称/辖区/来源规则重排；独立 rerank 模型为可选增强，默认关闭；
4. 去重后按候选实际来源标注：实体 RAG 语义召回为 `source=semantic`，别名/语义记忆为 `source=memory`，不得由融合或去重步骤覆盖；
5. 合并进 BLOCK，按 [02-job-lifecycle.md §7](./02-job-lifecycle.md) 最高 MULTI。
6. L3 跨语言：依赖多语言 embedding（见 §4.1），默认不做机器翻译；L3 评测不达标时按 `recall` 归因，查询改写/翻译作为改动登记，不进入默认路径。

### 4.4 问答

`POST /verify/job/{id}/qa`：

```jsonc
{
  "answer": "……",
  "citations": [
    { "type": "rule", "id": "FR-AGT-03", "field": "candidate_source" },
    { "type": "row", "id": "123", "field": "reason_code" },
    { "type": "doc", "id": "doc-01#chunk-3", "field": "page" }
  ],
  "hit": true
}
```

规则：知识源为规则条款 + 当前作业 trace 摘要 + 文档切块（开启时）；必须带引用；无引用返回 `hit=false`；只读；viewer 可用；不写 trace、不改判定。

### 4.5 文档 RAG 旁路

```text
入库：真实文档（PDF/Word/Markdown）→ 校验和/版本 → 解析 → 结构优先切块 → 去重
      → embedding（同 §4.1 模型/维度）→ verify_doc_chunk（独立 index_version）
检索：query → 向量/词法混合召回 → RRF 融合（可选 rerank）→ Top-K
问答：检索结果 + 规则条款 → 回答 + 引用（doc_id/chunk_id/页码/摘要）
```

约束：

- 默认关闭；关闭时零嵌入、零查询、零召回；
- 不参与 `BLOCK/DECIDE`，不得产生任何 AUTO；
- 不做 OCR 与父子块，首期只支持文本型文档；
- 切块优先按标题/段落边界，超长再按 800 字符/100 重叠切；表格按行转文本；
- 索引重建期间旧索引可查，切换原子；失败回退“未命中”；
- 文档与切块带来源、版本、校验和；无来源文档不得入库；
- 问答不写 trace、不改判定；引用可定位到文档片段。

---
