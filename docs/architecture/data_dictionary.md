# 数据字典（Data Dictionary）

> 与 `backend/models/` 保持一致；所有主键 `id` 为 64 字符字符串（uuid hex 或前缀 + hex）。

## users
| 字段 | 类型 | 说明 |
| --- | --- | --- |
| id | string | 主键 |
| email | string | 唯一 |
| name | string | 显示名 |
| storage_quota_bytes | bigint | 配额（默认 15GB） |
| storage_used_bytes | bigint | 已用 |
| created_at / updated_at | datetime | |

## files
| 字段 | 类型 | 说明 |
| --- | --- | --- |
| id | string | 主键 |
| user_id | string | 外键，隔离键 |
| folder_id | string? | 外键 folders |
| name | string | 文件名（重命名只改此字段） |
| title | string? | 解析抽取的文档标题 |
| mime_type | string | |
| file_type | string | FileType 枚举 |
| size_bytes | bigint | |
| storage_path | text? | 内容位置（与元数据分离） |
| checksum | string? | sha256 内容哈希 |
| version | int | 版本号 |
| status | string | active/trashed/deleted |
| index_status | string | pending/parsing/parsed/indexed/failed/skipped |
| parser | string? | 解析器名 |
| parse_error | text? | 解析失败原因 |
| is_favorite | bool | |
| last_accessed_at / deleted_at | datetime? | |

## file_chunks
| 字段 | 类型 | 说明 |
| --- | --- | --- |
| id | string | 主键 |
| file_id | string | 外键 files |
| chunk_index | int | 文件内序号 |
| text | text | 块文本 |
| token_count | int | 近似 token 数 |
| source | string | page/sheet/slide/document/text |
| source_position | int | 页码/工作表/幻灯片号（1 起） |
| chunking_strategy | string | paragraph/fixed |
| chunk_size / overlap | int | 切分参数（实验可复现） |
| parser_version | string? | 解析器名:版本 |
| text_hash | string? | sha256 文本（增量 Embedding 去重） |
| embedding_model_version_id | string? | 外键 embedding_model_versions |
| embedding | json? | 向量（生产 pgvector vector(512)） |

## search_logs
| 字段 | 说明 |
| --- | --- |
| id / user_id | |
| query | 原始 Query |
| query_type | keyword / natural_language |
| strategy | bm25/vector/hybrid/rrf/reranker/personalized |
| filters | JSON（类型/时间/文件夹/标签） |
| result_count / zero_result | 结果数 / 是否零结果 |
| latency_ms | 端到端耗时 |

## search_results
| 字段 | 说明 |
| --- | --- |
| search_log_id / file_id | 关联 |
| rank_position | 最终排名（1 起） |
| score | 融合/重排后分数 |
| strategy | 策略 |
| hit_type | name/content/tag |
| hit_snippet | 命中片段 |

## 其余表
- `user_events`：`event_name` + `event_properties`(JSON) + `session_id` + `page` + `occurred_at`。
- `embedding_model_versions`：`model_name`/`provider`/`dimension`/`version`/`is_active`。
- `parse_tasks`：`parser`/`status`/`error_message`/`started_at`/`finished_at`。
- `user_feedback`：`feedback_type`(search/recommendation/…)/`rating`(-1/0/1)/`comment`。
- `organization_operations`：`operation_type`/`targets`(JSON)/`payload`(JSON)/`status`/`applied_at`/`undone_at`。
- `assistant_messages`：`role`/`content`/`citations`(JSON)/`refused`。
- `audit_logs`：`action`/`resource_type`/`resource_id`/`before`/`after`。
