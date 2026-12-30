# 搜索召回与排序策略

## 1. 策略实现状态

| 策略 | 值 | 实现 | 说明 |
| --- | --- | --- | --- |
| BM25 | `bm25` | ✅ 已实现 | 文件名 + 内容块，纯 Python 倒排 |
| 向量检索 | `vector` | ✅ 已实现 | BGE-small-zh-v1.5 + 余弦相似度 |
| 混合检索 | `hybrid` | ✅ 已实现 | BM25 + 向量归一化加权融合 |
| 混合 + RRF | `rrf` | ✅ 已实现 | Reciprocal Rank Fusion |
| RRF + 重排 | `reranker` | ✅ 已实现 | bge-reranker-base 交叉编码器 |
| 个性化排序 | `personalized` | ⬜ 待实现 | 需用户行为模型 |

## 2. 检索管线（唯一代码路径）
`retrieval/pipeline.py::retrieve` 是后端与 Benchmark 共用的唯一检索实现：

```
查询理解(规则) → 文件过滤(类型/时间/文件夹) → 多路召回 → 融合 → (可选)重排 → 文件级去重
                   ├─ BM25 召回(文件名+内容块)
                   └─ 向量召回(BGE 余弦 Top-K)
                          ├─ hybrid: 加权融合
                          └─ rrf: RRF 融合 → reranker: 交叉编码器精排
```

- 多路召回独立运行，记录各阶段候选数与耗时（`timings`）。
- 文件级去重：每个文件保留最佳 Chunk（片段 + 来源页码/工作表/幻灯片）。
- 命中片段定位首个命中词，前后截取 ~140 字符；相关性解释标明匹配来源（bm25/vector/reranker）。

## 3. 查询理解（规则，无 LLM 也可用）
`query_understanding/parser.py` 解析：
- 精确文件名（引号 / 带扩展名）、关键词、自然语言。
- 文件类型约束（`pdf`/`表格`/`文档`/`演示文稿`…）。
- 时间约束（`最近`/`今年`/`2026年`…）、文件夹约束（`在 X 文件夹`）。
- 原始 Query、标准化 Query、解析结果分别记录（`SearchResponse.query / normalized_query / intent`）。

复杂自然语言查询可注入可选 LLM Provider 提取意图；无 LLM 时降级为规则解析（不调用、不伪造）。

## 4. 真实 Benchmark 结论（离线）
评测数据集与命令见 `docs/analytics/evaluation_design.md`；实测指标见 `benchmark/reports/latest.md`。

核心结论（诚实，未预设优劣）：
- **RRF（混合 + RRF）在 Recall@5 / NDCG@5 与延迟上综合最优**。
- 向量检索零结果率最低（语义召回总能命中），Recall@10 最高。
- BM25 是可靠基线，但对同义词/专业词零结果率更高。
- 交叉编码器重排在 CPU 上延迟显著（秒级），且在本数据集上未超过 RRF——重排只在「候选已足够好」时才有价值，需在更大语料与真实点击数据上再评估。

## 5. 降级策略
- Embedding 模型不可用 → 文件状态 `parsed`，向量/混合/RRF/重排返回 `note` 并仅回退关键词结果。
- Reranker 加载失败/超时 → 保留原顺序并标注 `degraded`，不伪造分数。
- 不支持格式 → `skipped` + 明确错误提示；解析失败记录 `parse_error`，不中断批次。
