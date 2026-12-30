# 系统架构（总览）

> 详细设计见 `docs/architecture/`（system_architecture / database_design / data_dictionary / api_contract / pgvector.sql）。

## 分层
```
Vue3 前端 (mobile-first)
   │ HTTP /api
FastAPI 后端 (backend/)
   api → services → repositories/models
   │                │
   │                └─ PostgreSQL / SQLite (Alembic 迁移)
   └─ 领域服务包（纯逻辑，无 backend 依赖）
      retrieval / ingestion / embedding / llm / rag / organization /
      recommendation / analytics / evaluation / query_understanding / shared
```

## 核心数据流
1. 上传 → 落盘（元数据/内容分离）→ 解析（PDF/DOCX/XLSX/PPTX/TXT）→ 分块 → Embedding（BGE）→ 入库。
2. 搜索 → Query Understanding（规则 + 可选 LLM）→ 多路召回（BM25 + 向量）→ RRF/加权融合 → 可选交叉编码器重排 → 文件级去重 + 来源片段。
3. 助手 → 检索真实 Chunk → 编号证据 → LLM 生成 → 引用校验 → 无证据拒答。
4. 整理 → 分类/标签/重复·相似·版本识别 → 建议生成 → 用户确认 → 执行 → 撤销（审计）。

## 关键决策
- **唯一检索路径** `retrieval/pipeline.py`（后端与 Benchmark 共用）。
- **可配置 LLM Provider** `llm/`（密钥仅环境变量）。
- **Alembic 迁移**（不删除旧库）。
- **诚实能力矩阵** `/status`；AI 能力未配置时明确「不可用」，不伪造。
- **评估体系**：人工标注数据集（assistant 63 条 / classification 24 份）+ 离线指标 + 在线行为指标三者分离。
