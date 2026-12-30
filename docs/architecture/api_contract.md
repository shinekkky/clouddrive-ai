# API 契约

> Schema：`backend/schemas/`（Pydantic）；前端类型：`frontend/src/types/api.ts`。
> 鉴权：`Authorization: Bearer <DEV_AUTH_TOKEN>`（开发）；生产替换 OAuth2/JWT。

## 搜索
| 方法 | 路径 | 请求 | 响应 |
| --- | --- | --- | --- |
| POST | `/api/search` | `SearchRequest{query, query_type, strategy, filters?, page, page_size}` | `SearchResponse` |
| GET | `/api/search/history` | `limit` | `SearchHistoryResponse` |
| POST | `/api/search/feedback` | `{search_log_id?, file_id?, rating(-1/0/1), comment?}` | `{status}` |

`SearchResponse`：
```jsonc
{
  "query": "Transformer 原理",
  "normalized_query": "Transformer 原理",
  "intent": {"query_type": "natural_language", "file_type": null, "time_constraint": null, "folder_constraint": null},
  "strategy": "reranker",
  "status": "implemented",
  "total": 18,
  "hits": [{
    "file": {FileOut},
    "score": 0.995, "hit_type": "content",
    "snippet": "…基于注意力机制…",
    "source_label": "第5页", "source_position": 5, "rank": 1,
    "relevance_explanation": "内容匹配（bm25+vector+reranker）",
    "rerank_score": 0.995
  }],
  "latency_ms": 3580,
  "timings": {"bm25_ms": 1, "vector_ms": 9, "rerank_ms": 3500},
  "search_log_id": "s_…", "note": null
}
```

**策略**：`bm25` / `vector` / `hybrid` / `rrf` / `reranker`（均已实现）；`personalized` 待实现（诚实返回降级说明）。

`SearchFilters`：`{file_types[], folder_id?, tags[], created_after?, created_before?}`。
`FileOut` 增加 `title`（抽取的文档标题）。

## 文件（不变 + 增强）
- 上传返回 `index_status`：`indexed`（已向量化）/`parsed`（已解析未向量化）/`skipped`/`failed`。
- 下载使用 RFC 5987 文件名编码，支持中文文件名。

## 分析（新增）
| 方法 | 路径 | 说明 |
| --- | --- | --- |
| GET | `/api/analytics/strategy-comparison` | 各策略：总数/成功率/零结果率/平均与 P95 耗时 |
| GET | `/api/analytics/file-types` | 不同文件类型搜索命中 |
| GET | `/api/analytics/query-types` | Query 类型分析 |
| GET | `/api/analytics/feedback` | 搜索反馈分布 |

其余 `/api/analytics/*`（overview、search-funnel、recommendation、search-terms、zero-result）保持不变。

## 系统
| 方法 | 路径 | 响应 |
| --- | --- | --- |
| GET | `/health` | HealthOut |
| GET | `/status` | 能力矩阵（含解析/Embedding/各策略/Benchmark 状态） |

## 错误约定
- 401 无效 token；404 不存在；未实现能力返回 `status=not_implemented` + `note`（不返回伪造内容）。
