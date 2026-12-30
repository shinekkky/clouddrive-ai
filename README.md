# CloudDrive AI

面向个人云端资产的 **AI 智能搜索与文件管理** 系统。基于真实文件解析、语义检索、混合召回与证据化问答，把传统网盘升级为「找得到、理得清、问得懂」的个人知识资产中枢。

移动端优先 · 以文件内容为中心 · 全链路真实模型调用（无 Mock）。

---

## 核心能力

| 能力 | 说明 |
| --- | --- |
| **多策略语义搜索** | BM25 + 向量检索 + 混合（加权 / RRF）+ 交叉编码器重排，命中片段与来源定位 |
| **AI 文件助手** | 基于真实 Chunk 的证据化问答、无证据拒答、分块摘要、多文件对比、引用溯源 |
| **智能文件整理** | LLM 多级分类、六类标签抽取、精确/相似/版本识别、可撤销的整理建议 |
| **可量化评估** | 155 条搜索 Query + 63 条助手问题 + 24 份分类标注，离线指标可复现 |
| **真实文件解析** | PDF / DOCX / XLSX / PPTX / TXT，保留页码 / 工作表 / 幻灯片来源 |

---

## 系统架构

```
Vue 3 前端 (mobile-first)
   │  HTTP /api
FastAPI 后端 (backend/)
   api → services → repositories/models
   │                │
   │                └─ PostgreSQL / SQLite（Alembic 迁移）
   └─ 领域服务包（纯逻辑，无 backend 依赖）
      retrieval / ingestion / embedding / llm / rag / organization /
      recommendation / analytics / evaluation / query_understanding / shared
```

分层清晰，依赖单向：`api → services → {repositories, 领域包}`，领域包可独立单测、可拆微服务。

---

## 技术亮点

### 1. 统一检索管线（Retrieval Pipeline）
`retrieval/pipeline.py::retrieve` 是后端与离线评测共用的**唯一**检索代码路径，避免两套搜索系统。

```
Query Understanding(规则+同义词扩展) → 文件过滤 → 多路召回 → 融合 → 重排 → 文件级去重
    ├─ BM25 召回：纯 Python 倒排 + CJK bigram 分词（文件名 + 内容块）
    ├─ 向量召回：BGE-small-zh-v1.5（512 维，归一化余弦）
    ├─ 融合：Weighted-Sum（min-max 归一化加权） / RRF（Reciprocal Rank Fusion）
    └─ 重排：bge-reranker-base 交叉编码器（超时/异常降级，记录重排前后排名）
```

- 多路召回独立运行，逐阶段记录耗时与候选数（`timings`）。
- 文件级去重：每个文件保留最佳 Chunk + 命中片段 + 页码/工作表来源。
- 重命名不触发重解析/重嵌入；删除同步清理 Chunk 与向量。

### 2. 证据化 RAG 问答（Citation + Refusal）
AI 助手复用同一检索管线召回 Chunk → 编号证据 → LLM 生成 → **引用校验**：

- 每个结论必须标注 `[n]` 对应真实 Chunk（`assistant_citations` 记录 file_id / chunk_id / 页码 / 片段 / 引用编号）。
- **无证据拒答**：检索分数低于可配置阈值或模型判定证据不足时，明确拒答，**不编造引用、不伪造来源**。
- 检索与生成解耦：检索层可独立评测 Recall@K，生成层用 LLM-judge 评估事实一致性。

### 3. 增量文件摄取（Ingestion）
`ingestion/` 纯逻辑管线：`解析 → 分块 → Embedding`。

- 5 种解析器（pypdfium2 / python-docx / openpyxl / python-pptx / text），保留页/工作表/幻灯片来源。
- 双策略分块（固定长度 / 段落结构），记录 chunk_size / overlap / 来源位置 / 解析器版本，支撑实验复现。
- **增量 Embedding**：按 chunk `text_hash` 复用未变化文本的向量，避免重复计算；内容变更才重算。

### 4. AI 智能整理
- **多级分类**：LLM 分类 + 规则降级，来源标识（rule/ai/user）、置信度、理由，支持多标签。
- **标签**：Topic/Entity/Time/Project/DocumentType/Keyword 六类，归一化去重，中英类型映射。
- **重复 / 相似 / 版本**：SHA-256 精确去重；文件级向量（chunk 均值）余弦相似；版本识别**融合文件名 + 内容相似度 + 修改时间**，低置信标「疑似版本」。
- **可撤销操作**：所有移动/去重经用户确认，写入审计记录，支持撤销回滚。

### 5. 离线评估体系（Evaluation）
区分三类数据：**人工标注（Ground Truth） / 离线评测（Benchmark） / 在线行为（Analytics）**，互不混同。

- 搜索 Benchmark：155 条 Query（中英混合，相关性 0–3）+ 18 篇真实文档。
- 助手评估集：63 条人工审核问题（10 类场景，含拒答 / 引用一致性）。
- 分类评估集：24 份文件标注，规则 vs LLM 对比 Accuracy / Macro-F1 / 混淆矩阵。
- 指标：Recall@5/10、MRR、NDCG@5/10、Citation Precision/Coverage、Correct/False Refusal Rate、LLM-judged Answer Accuracy。

---

## 实测指标（离线，真实运行）

**搜索（155 Query × 18 文档）**

| 策略 | Recall@5 | MRR | NDCG@5 | 零结果率 | 平均耗时 |
| --- | --- | --- | --- | --- | --- |
| BM25 | 0.832 | 0.820 | 0.806 | 9.7% | 47ms |
| Vector | 0.856 | 0.793 | 0.787 | **0%** | 47ms |
| Hybrid | 0.889 | **0.877** | 0.861 | 0% | 45ms |
| **RRF** | **0.898** | 0.871 | **0.862** | 0% | 50ms |
| Reranker | 0.885 | 0.846 | 0.838 | 0% | 3.9s |

> 结论：**RRF 综合最优**；向量零结果率最低；交叉编码器在 CPU 上延迟高且未超 RRF（诚实结论，见 `benchmark/reports/latest.md`）。

**助手问答（63 条人工标注）**：Retrieval Recall@5 **0.876** · Citation Precision **0.971** · Correct Refusal **1.0** · Answer Accuracy（LLM-judged）**0.870**。

**分类（24 份标注）**：规则 Accuracy 0.75 / Macro-F1 0.662；LLM Accuracy 0.75 / Macro-F1 **0.701**。

---

## 技术栈

| 层 | 技术 |
| --- | --- |
| 前端 | Vue 3 · TypeScript · Vite · Pinia · Vue Router（移动端优先） |
| 后端 | Python · FastAPI · SQLAlchemy 2.0 · Pydantic v2 · Alembic |
| 数据库 | PostgreSQL（生产，pgvector 迁移就绪）/ SQLite（本地零依赖） |
| 检索 | 自研 BM25 · BGE Embedding · 余弦 · RRF · Weighted-Sum · Cross-Encoder |
| 模型 | `BAAI/bge-small-zh-v1.5`（Embedding）· `BAAI/bge-reranker-base`（Reranker）· 可配置 LLM |

---

## 快速开始

### 环境要求
- Python 3.12+（含 torch / sentence-transformers，或可联网下载）
- Node.js 18+

### 1. 后端
```bash
pip install -r backend/requirements.txt
# 模型与解析依赖（如已全局安装可跳过）
pip install sentence-transformers pypdfium2 python-docx openpyxl python-pptx

uvicorn backend.main:app --reload --port 8000
```
首次启动自动建表并写入 24 个真实种子文档，上传即走「解析 → 分块 → Embedding」管线。

- Swagger：http://localhost:8000/docs · 能力矩阵：`GET /status`

### 2. 前端
```bash
cd frontend && npm install && npm run dev   # http://localhost:5173
```

### 3. 容器化
```bash
docker compose up -d   # postgres + backend + frontend
```

---

## 环境变量

| 变量 | 默认 | 说明 |
| --- | --- | --- |
| `DATABASE_URL` | `sqlite:///./clouddrive.db` | 生产切换 PostgreSQL |
| `EMBEDDING_MODEL` | `BAAI/bge-small-zh-v1.5` | 512 维，中英混合 |
| `RERANKER_MODEL` | `BAAI/bge-reranker-base` | 交叉编码器 |
| `CHUNK_STRATEGY` / `CHUNK_SIZE` / `CHUNK_OVERLAP` | `paragraph` / 500 / 50 | 分块策略 |
| `LLM_API_KEY` | 回退 `ANTHROPIC_AUTH_TOKEN` | LLM 密钥（仅环境变量，不落盘） |
| `LLM_BASE_URL` | 回退 `ANTHROPIC_BASE_URL` | Anthropic 兼容网关 |
| `LLM_MODEL` | `deepreasoning-ds-v4pro` | LLM 模型名 |

> 国内网络可设 `HF_ENDPOINT=https://hf-mirror.com` 下载模型。未配置 LLM 时：规则分类/哈希去重/Embedding 相似与版本识别仍可用；问答/摘要/对比明确返回「不可用」，绝不伪造。

---

## 测试 / 评测 / 迁移

```bash
# 单元与集成测试（58 项）
python -m pytest tests/ -q

# 搜索 Benchmark
python -m benchmark.run --output benchmark/reports/latest.md

# AI 效果评估（前端 Analytics「AI Evaluation」可运行）
POST /api/evaluation/assistant/run
POST /api/evaluation/classification/run

# 数据库迁移（Alembic，不删除旧库）
alembic -c alembic.ini upgrade head
```

---

## 目录结构

```
backend/            # FastAPI：api / services / repositories / models / schemas / migrations
retrieval/          # BM25 · 向量 · RRF · Weighted-Sum · 交叉编码器 · 统一 pipeline
ingestion/          # 5 种解析器 · 双策略分块 · 增量索引管线
embedding/          # Embedding Provider 接口 + BGE 实现 + 模型注册
llm/                # 可配置 LLM Provider（结构化输出 + 降级）
rag/                # 上下文构建 · 引用校验 · 查询引擎
organization/       # 分类 · 标签 · 重复/相似/版本识别
recommendation/     # 最近使用 + 多样性重排
analytics/          # 事件 schema · 指标计算 · 实验分桶
evaluation/         # 助手/分类评估集 + 指标 + 运行器
benchmark/          # 搜索语料 + 155 条标注 Query + 评测 harness
query_understanding/# 规则查询理解 + 同义词扩展
frontend/           # Vue 3 移动端
docs/               # 架构 / 数据库 / 评估 / 迁移 / 演示 / 限制
```

---

## 已知限制

- LLM / Embedding 依赖外部模型与 API Key；引用定位到「文件名 + 页码/工作表 + 片段」，未实现 PDF 页面级渲染跳转。
- 向量检索为内存余弦（O(N²)），规模化需 pgvector/HNSW（迁移 SQL 已备）。
- Answer Accuracy 为 LLM-judge（可人工复核），非客观事实校验器。
- 静态 Dev Token 仅限开发环境，非生产认证方案。

详见 [docs/limitations.md](docs/limitations.md)。

---

## 文档

- [系统架构](docs/architecture.md) · [数据库设计](docs/architecture/database_design.md) · [API 契约](docs/architecture/api_contract.md)
- [评估体系](docs/evaluation.md) · [指标口径](docs/analytics-metrics.md) · [搜索策略](docs/strategy/search_strategy.md)
- [数据库迁移](docs/database-migrations.md) · [演示指南](docs/demo-guide.md) · [已知限制](docs/limitations.md)
