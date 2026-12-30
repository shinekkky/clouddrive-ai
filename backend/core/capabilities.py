"""Capability manifest — the single, honest implementation-status matrix.

Exposed via `GET /api/status` and mirrored in docs/roadmap.md. Keep in sync when
a feature moves from not_implemented → interface_established → implemented.
"""

from __future__ import annotations

from backend.core.status import FeatureStatus
from backend.schemas.common import FeatureStatusOut

CAPABILITIES: list[FeatureStatusOut] = [
    FeatureStatusOut(feature="files.crud", status=FeatureStatus.IMPLEMENTED, note="上传/列表/详情/更新/删除/下载"),
    FeatureStatusOut(feature="files.folders", status=FeatureStatus.IMPLEMENTED, note="文件夹创建与归档"),
    FeatureStatusOut(feature="ingestion.text", status=FeatureStatus.IMPLEMENTED, note="txt/md/json/csv/代码等文本解析"),
    FeatureStatusOut(feature="ingestion.pdf", status=FeatureStatus.IMPLEMENTED, note="pypdfium2 抽取，保留页码"),
    FeatureStatusOut(feature="ingestion.docx", status=FeatureStatus.IMPLEMENTED, note="python-docx 抽取段落与表格"),
    FeatureStatusOut(feature="ingestion.xlsx", status=FeatureStatus.IMPLEMENTED, note="openpyxl 抽取，保留工作表"),
    FeatureStatusOut(feature="ingestion.pptx", status=FeatureStatus.IMPLEMENTED, note="python-pptx 抽取，保留幻灯片"),
    FeatureStatusOut(feature="ingestion.ocr", status=FeatureStatus.NOT_IMPLEMENTED, note="扫描件/图片 OCR 待实现"),
    FeatureStatusOut(feature="chunking", status=FeatureStatus.IMPLEMENTED, note="固定长度 + 段落结构两种策略"),
    FeatureStatusOut(feature="embedding", status=FeatureStatus.IMPLEMENTED, note="BAAI/bge-small-zh-v1.5（sentence-transformers）"),
    FeatureStatusOut(feature="search.bm25", status=FeatureStatus.IMPLEMENTED, note="关键词检索（文件名+内容）"),
    FeatureStatusOut(feature="search.vector", status=FeatureStatus.IMPLEMENTED, note="BGE 向量 + 余弦相似度"),
    FeatureStatusOut(feature="search.hybrid", status=FeatureStatus.IMPLEMENTED, note="BM25+向量加权融合"),
    FeatureStatusOut(feature="search.rrf", status=FeatureStatus.IMPLEMENTED, note="BM25+向量 Reciprocal Rank Fusion"),
    FeatureStatusOut(feature="search.reranker", status=FeatureStatus.IMPLEMENTED, note="BAAI/bge-reranker-base 交叉编码器重排"),
    FeatureStatusOut(feature="search.personalized", status=FeatureStatus.NOT_IMPLEMENTED),
    FeatureStatusOut(feature="search.query_understanding", status=FeatureStatus.IMPLEMENTED, note="规则解析文件名/类型/时间/文件夹约束"),
    FeatureStatusOut(feature="search.natural_language", status=FeatureStatus.IMPLEMENTED, note="规则意图解析 + 语义检索；LLM 可选"),
    FeatureStatusOut(feature="organization.classification", status=FeatureStatus.IMPLEMENTED, note="规则基线分类"),
    FeatureStatusOut(feature="organization.duplicate_detection", status=FeatureStatus.IMPLEMENTED, note="内容哈希重复检测"),
    FeatureStatusOut(feature="organization.tagging", status=FeatureStatus.NOT_IMPLEMENTED),
    FeatureStatusOut(feature="organization.summarization", status=FeatureStatus.NOT_IMPLEMENTED),
    FeatureStatusOut(feature="recommendation.recent", status=FeatureStatus.IMPLEMENTED, note="最近使用推荐"),
    FeatureStatusOut(feature="recommendation.similar", status=FeatureStatus.NOT_IMPLEMENTED),
    FeatureStatusOut(feature="recommendation.related", status=FeatureStatus.NOT_IMPLEMENTED),
    FeatureStatusOut(feature="recommendation.behavioral", status=FeatureStatus.NOT_IMPLEMENTED),
    FeatureStatusOut(feature="assistant.rag", status=FeatureStatus.INTERFACE_ONLY, note="接口已建立，模型未接入"),
    FeatureStatusOut(feature="analytics.events", status=FeatureStatus.IMPLEMENTED, note="事件采集与落库"),
    FeatureStatusOut(feature="analytics.metrics", status=FeatureStatus.IMPLEMENTED, note="指标与漏斗实时聚合"),
    FeatureStatusOut(feature="search.benchmark", status=FeatureStatus.IMPLEMENTED, note="离线评测数据集 + 指标报告"),
    FeatureStatusOut(feature="search.query_expansion", status=FeatureStatus.IMPLEMENTED, note="同义词/中英映射/缩写扩展，可追溯"),
    FeatureStatusOut(feature="experiments.bucketing", status=FeatureStatus.IMPLEMENTED, note="哈希分桶，A/B 全流程待实现"),
    FeatureStatusOut(feature="organization.classification.ai", status=FeatureStatus.IMPLEMENTED, note="LLM 多级分类，规则降级"),
    FeatureStatusOut(feature="organization.tags", status=FeatureStatus.IMPLEMENTED, note="LLM 六类标签抽取 + 归一化"),
    FeatureStatusOut(feature="organization.similarity", status=FeatureStatus.IMPLEMENTED, note="文件级向量相似识别"),
    FeatureStatusOut(feature="organization.version", status=FeatureStatus.IMPLEMENTED, note="文件名+内容+时间版本识别（低置信待确认）"),
    FeatureStatusOut(feature="organization.suggestions", status=FeatureStatus.IMPLEMENTED, note="整理建议生成 + 执行 + 撤销"),
    FeatureStatusOut(feature="assistant.qa", status=FeatureStatus.IMPLEMENTED, note="文件问答 + 证据引用 + 无证据拒答（需 LLM）"),
    FeatureStatusOut(feature="assistant.summary", status=FeatureStatus.IMPLEMENTED, note="单文件分块摘要（需 LLM）"),
    FeatureStatusOut(feature="assistant.compare", status=FeatureStatus.IMPLEMENTED, note="多文件对比（需 LLM）"),
    FeatureStatusOut(feature="evaluation.assistant", status=FeatureStatus.IMPLEMENTED, note="63 条人工标注助手评估集 + 指标"),
    FeatureStatusOut(feature="evaluation.classification", status=FeatureStatus.IMPLEMENTED, note="24 份分类标注集 + Macro-F1/混淆矩阵"),
    FeatureStatusOut(feature="database.migrations", status=FeatureStatus.IMPLEMENTED, note="Alembic 迁移链 + 数据保留验证"),
]
