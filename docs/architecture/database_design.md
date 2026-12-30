# 数据库设计

> 模型实现：`backend/models/`（SQLAlchemy，单一事实来源）。默认 SQLite，生产 PostgreSQL + pgvector。

## 1. 核心表

| 表 | 说明 | 关键字段 |
| --- | --- | --- |
| `users` | 用户 | id, email, name, storage_quota_bytes, storage_used_bytes |
| `files` | 文件元数据（与内容分离） | + `title`(抽取标题), `parser`, `parse_error`；原 index_status 扩展 `parsed` 状态 |
| `folders` | 文件夹 | id, user_id, parent_id, name |
| `file_versions` | 文件版本 | file_id, version, size_bytes, checksum, storage_path |
| `file_chunks` | 文本块（索引/向量载体） | + `source`, `source_position`, `chunking_strategy`, `chunk_size`, `overlap`, `parser_version`, `text_hash`；`embedding`(JSON，生产 pgvector) |
| `embedding_model_versions` | 向量模型版本 | model_name, provider, dimension, version, is_active |
| `parse_tasks` | 解析任务 | file_id, parser, status, error_message, started_at, finished_at |
| `tags` / `file_tags` | 标签与文件标签 | name, is_ai_generated / source, confidence |
| `search_logs` | 搜索日志 | query, query_type, strategy, filters(JSON), result_count, zero_result, latency_ms |
| `search_results` | 搜索结果排序快照 | search_log_id, file_id, rank_position, score, strategy, hit_type, hit_snippet |
| `user_events` | 产品事件 | event_name, event_properties(JSON), session_id, page, occurred_at |
| `recommendations` | 推荐 | file_id, recommendation_type, score, reason, context(JSON) |
| `experiments` / `experiment_events` | 实验 | variants(JSON), metric / variant, event_name |
| `classification_results` | 分类结果 | file_id, category, confidence, model_version |
| `organization_operations` | 整理操作（可撤销） | operation_type, targets, payload, status |
| `assistant_conversations` / `assistant_messages` | 问答 | title / role, content, citations(JSON), refused |
| `user_feedback` | 反馈 | feedback_type, target_type, target_id, rating, comment |
| `audit_logs` | 审计 | action, resource_type, resource_id, before/after(JSON) |

## 2. 索引状态机
`pending → parsing → parsed → indexed`；异常分支 `failed`（解析失败）、`skipped`（不支持格式）。
- `parsed`：文本已抽取+分块，但 Embedding 未完成（模型不可用）。
- `indexed`：分块 + 向量均完成，可参与向量/混合检索。

## 3. 设计约束（逐条）
| 需求 | 实现 |
| --- | --- |
| 用户数据隔离 | 所有查询按 `user_id` 过滤 |
| 元数据/内容分离 | `files.storage_path` 指向内容 |
| 重命名不重解析 | `PATCH` 只改 `name`，不触发解析/Embedding |
| 内容变化重新索引 | 每次上传重新解析；chunk `text_hash` 复用未变化文本的向量 |
| 删除清理索引 | 删除时同步 `DELETE file_chunks`（含向量） |
| 解析失败不中断批次 | 逐文件捕获，记录 `parse_error`，状态 `failed` |
| 审计 | `audit_logs` 记录上传/更新/删除/整理 |

## 4. 索引与向量
- 索引：`files(user_id,status)`、`files(user_id,file_type)`、`file_chunks(file_id)`、`file_chunks(text_hash)`、`search_logs(user_id)`、`user_events(user_id,event_name)`。
- 向量：SQLite 用 `file_chunks.embedding`(JSON) + 内存余弦；PostgreSQL 用 pgvector（迁移 `docs/architecture/pgvector.sql`）。

## 5. 枚举
`FileType`、`FileStatus`、`IndexStatus`、`ParseStatus`、`QueryType`、`SearchStrategy`、`RecommendationType`、`FeedbackType`、`OrgOperationType/Status`。见 `shared/enums.py` 与 `backend/models/enums.py`。
