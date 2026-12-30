# 系统架构

## 1. 总体架构

```
┌──────────────┐     ┌───────────────────────────────────────┐
│  Vue 3 前端   │────▶│  FastAPI 后端 (backend/)               │
│  mobile-first │     │  api → services → repositories         │
└──────────────┘     └───────┬──────────────┬─────────────────┘
                             │              │
                    ┌────────▼───────┐  ┌───▼───────────────────────────┐
                    │ PostgreSQL     │  │ 领域服务包（纯逻辑，无 backend 依赖）│
                    │ (SQLite dev)   │  │ retrieval / ingestion / embedding│
                    └────────────────┘  │ rag / organization / recommendation│
                                        │ analytics / evaluation / benchmark │
                                        │ query_understanding / shared        │
                                        └────────────────────────────────────┘
```

## 2. 分层与依赖
- **backend/api** → **backend/services** → **{backend/repositories, 领域包}**。
- **领域包**纯逻辑，不 import backend；枚举经 `shared/enums.py` 共享。
- **retrieval/pipeline.py::retrieve** 是唯一检索代码路径：后端（DB 行 → SearchDoc）与 Benchmark（语料 → SearchDoc）共用，**不存在平行搜索系统**。

## 3. 数据流（上传 → 检索）
1. 上传字节 → 落盘（内容与元数据分离）。
2. 解析：PDF(pypdfium2)/DOCX(python-docx)/XLSX(openpyxl)/PPTX(python-pptx)/TXT，保留来源（页/工作表/幻灯片）。
3. 分块：paragraph / fixed 两种策略，记录 chunk_size、overlap、来源位置、parser 版本。
4. Embedding：BGE-small-zh-v1.5（512 维，归一化），增量（按 chunk text_hash 复用已有向量）。
5. 检索：BM25 + 向量双路召回 → 加权/RRF 融合 → 可选交叉编码器重排 → 文件级去重。

## 4. 关键决策
- **唯一检索路径**：`retrieval/pipeline.py` 保证后端与 Benchmark 一致。
- **SQLite 默认 / pgvector 生产**：向量默认存 `file_chunks.embedding`(JSON) + 内存余弦；生产迁移见 `docs/architecture/pgvector.sql`。
- **增量索引**：chunk `text_hash` 去重 Embedding；重命名不重解析（只改 name）；删除同步清理 chunks + 向量。
- **诚实降级**：模型不可用 → `parsed` 状态 + 诚实 `note`；Reranker 失败 → 原顺序 + `degraded`。
- **能力矩阵**：`GET /status` 与 `backend/core/capabilities.py` 一致。

## 5. 模型与依赖选择
| 用途 | 选择 | 理由 |
| --- | --- | --- |
| Embedding | `BAAI/bge-small-zh-v1.5` | 中英混合、512 维、CPU 友好、本地已缓存 |
| Reranker | `BAAI/bge-reranker-base` | 中英交叉编码器、质量好，经 hf-mirror 下载 |
| PDF | pypdfium2 | 已有、保页码、真实抽取 |
| DOCX/XLSX/PPTX | python-docx / openpyxl / python-pptx | 官方格式库 |

> 模型走 HuggingFace；国内网络设 `HF_ENDPOINT=https://hf-mirror.com`。Reranker 在 CPU 上为秒级延迟（实测见 Benchmark）。

## 6. 部署
- 本地：`uvicorn backend.main:app` + `npm run dev`（SQLite）。
- 容器：`docker compose up -d`。
- 索引重建：`python scripts/reindex.py`。
