"""Hand-annotated search benchmark dataset.

Ground truth is authored against the `benchmark/corpus.py` documents (which the
project author wrote), with graded relevance 0–3:
    3 = highly relevant, 2 = partially relevant, 1 = weakly relevant, 0 = irrelevant.

This is NOT LLM-generated self-evaluation: relevance judgments were written
manually by the dataset author based on the known corpus content.
"""

from __future__ import annotations

from dataclasses import dataclass, field

DOC = "CloudDrive产品需求文档.docx"
SEARCH = "搜索策略设计.md"
WEEKLY = "项目周报-2026W51.md"
ML = "机器学习入门指南.pdf"
TRANSFORMER = "transformer架构笔记.md"
VECTOR = "向量检索与Embedding技术.docx"
BUDGET = "2026年度预算.xlsx"
FEEDBACK = "用户反馈统计.xlsx"
REPORT = "季度业务汇报.pptx"
CAKE = "巧克力蛋糕食谱.txt"
CHENGDU = "成都旅行攻略.md"
PYTHON = "Python最佳实践.md"
DB = "数据库设计规范.docx"
LEASE = "租房合同样本.pdf"
FITNESS = "健身计划与饮食.txt"
FUND = "基金投资入门.pdf"
MEETING = "会议纪要-产品评审.txt"
REC = "推荐系统设计.md"


@dataclass(frozen=True)
class Query:
    query: str
    category: str
    rel: dict[str, int] = field(default_factory=dict)


def _q(query: str, category: str, **rel) -> Query:
    return Query(query=query, category=category, rel=rel)


QUERIES: list[Query] = [
    # ---- filename queries ----
    _q("CloudDrive产品需求文档", "filename", **{DOC: 3}),
    _q("搜索策略设计", "filename", **{SEARCH: 3}),
    _q("项目周报", "filename", **{WEEKLY: 3}),
    _q("机器学习入门指南", "filename", **{ML: 3}),
    _q("transformer架构笔记", "filename", **{TRANSFORMER: 3}),
    _q("向量检索与Embedding技术", "filename", **{VECTOR: 3}),
    _q("2026年度预算", "filename", **{BUDGET: 3}),
    _q("用户反馈统计", "filename", **{FEEDBACK: 3}),
    _q("季度业务汇报", "filename", **{REPORT: 3}),
    _q("巧克力蛋糕食谱", "filename", **{CAKE: 3}),
    _q("成都旅行攻略", "filename", **{CHENGDU: 3}),
    _q("Python最佳实践", "filename", **{PYTHON: 3}),
    _q("数据库设计规范", "filename", **{DB: 3}),
    _q("租房合同", "filename", **{LEASE: 3}),
    _q("健身计划", "filename", **{FITNESS: 3}),
    _q("基金投资入门", "filename", **{FUND: 3}),
    _q("会议纪要", "filename", **{MEETING: 3}),
    _q("推荐系统设计", "filename", **{REC: 3}),

    # ---- professional / technical terms ----
    _q("BM25", "professional", **{SEARCH: 3, MEETING: 3, DOC: 2, WEEKLY: 2}),
    _q("向量检索", "professional", **{VECTOR: 3, SEARCH: 3, DOC: 2, WEEKLY: 2, MEETING: 2}),
    _q("混合检索", "professional", **{SEARCH: 3, DOC: 3, WEEKLY: 2}),
    _q("RRF", "professional", **{SEARCH: 3, DOC: 3}),
    _q("Reranker", "professional", **{SEARCH: 3, DOC: 3, MEETING: 2}),
    _q("重排序", "professional", **{SEARCH: 3, DOC: 3, MEETING: 2}),
    _q("Embedding", "professional", **{VECTOR: 3, WEEKLY: 2, DOC: 1}),
    _q("余弦相似度", "professional", **{VECTOR: 3}),
    _q("pgvector", "professional", **{VECTOR: 3}),
    _q("HNSW", "professional", **{VECTOR: 3}),
    _q("MRR", "professional", **{SEARCH: 3, MEETING: 2}),
    _q("NDCG", "professional", **{SEARCH: 3, MEETING: 2, REC: 2}),
    _q("Transformer", "professional", **{TRANSFORMER: 3, ML: 3}),
    _q("注意力机制", "professional", **{TRANSFORMER: 3, ML: 2}),
    _q("Self-Attention", "professional", **{TRANSFORMER: 3}),
    _q("BERT", "professional", **{TRANSFORMER: 3}),
    _q("Encoder Decoder", "professional", **{TRANSFORMER: 3}),
    _q("监督学习", "professional", **{ML: 3}),
    _q("无监督学习", "professional", **{ML: 3}),
    _q("神经网络", "professional", **{ML: 3}),
    _q("深度学习", "professional", **{ML: 3}),
    _q("协同过滤", "professional", **{REC: 3}),
    _q("召回", "professional", **{REC: 3, SEARCH: 2, MEETING: 2}),
    _q("多路召回", "professional", **{REC: 2, SEARCH: 2}),
    _q("交叉编码器", "professional", **{SEARCH: 3, DOC: 3}),
    _q("语义向量", "professional", **{VECTOR: 3}),
    _q("召回排序", "professional", **{REC: 3, SEARCH: 2}),
    _q("CTR", "professional", **{REC: 3}),
    _q("多样性", "professional", **{REC: 3}),
    _q("重复文件检测", "professional", **{DOC: 3}),
    _q("指数基金", "professional", **{FUND: 3}),
    _q("复利", "professional", **{FUND: 3}),
    _q("分散投资", "professional", **{FUND: 3}),
    _q("范式化", "professional", **{DB: 3}),
    _q("数据隔离", "professional", **{DB: 3}),
    _q("外键", "professional", **{DB: 3}),
    _q("PEP8", "professional", **{PYTHON: 3}),
    _q("单元测试", "professional", **{PYTHON: 3}),
    _q("typing", "professional", **{PYTHON: 3}),
    _q("虚拟环境", "professional", **{PYTHON: 3}),

    # ---- natural language ----
    _q("如何制作巧克力蛋糕", "natural_language", **{CAKE: 3}),
    _q("机器学习有哪些算法", "natural_language", **{ML: 3}),
    _q("成都有什么好玩的", "natural_language", **{CHENGDU: 3}),
    _q("怎么优化Python代码", "natural_language", **{PYTHON: 3}),
    _q("数据库应该如何设计", "natural_language", **{DB: 3}),
    _q("租房需要注意什么", "natural_language", **{LEASE: 3}),
    _q("如何制定健身计划", "natural_language", **{FITNESS: 3}),
    _q("基金怎么投资", "natural_language", **{FUND: 3}),
    _q("推荐系统怎么做", "natural_language", **{REC: 3}),
    _q("Transformer 的原理是什么", "natural_language", **{TRANSFORMER: 3, ML: 2}),
    _q("什么是向量检索", "natural_language", **{VECTOR: 3, SEARCH: 2}),
    _q("混合搜索和关键词搜索的区别", "natural_language", **{SEARCH: 3, DOC: 2}),
    _q("本季度的营收情况", "natural_language", **{REPORT: 3, BUDGET: 2}),
    _q("用户对搜索的满意度如何", "natural_language", **{FEEDBACK: 3}),
    _q("明年的预算分配", "natural_language", **{BUDGET: 3}),
    _q("搜索的评估指标有哪些", "natural_language", **{SEARCH: 3, MEETING: 2}),
    _q("Embedding 模型选型", "natural_language", **{VECTOR: 3}),
    _q("巧克力蛋糕需要哪些原料", "natural_language", **{CAKE: 3}),
    _q("成都的交通方便吗", "natural_language", **{CHENGDU: 2}),
    _q("健身要吃什么", "natural_language", **{FITNESS: 3}),
    _q("投资基金有风险吗", "natural_language", **{FUND: 3}),
    _q("怎么写单元测试", "natural_language", **{PYTHON: 3}),
    _q("数据库索引怎么加", "natural_language", **{DB: 3}),
    _q("租房的押金是多少", "natural_language", **{LEASE: 3}),
    _q("本项目周报写了什么", "natural_language", **{WEEKLY: 3}),
    _q("产品评审会议结论", "natural_language", **{MEETING: 3}),
    _q("推荐结果如何避免重复", "natural_language", **{REC: 3}),
    _q("什么是自注意力机制", "natural_language", **{TRANSFORMER: 3}),
    _q("预算里研发投入多少", "natural_language", **{BUDGET: 3}),
    _q("季度活跃用户数据", "natural_language", **{REPORT: 3}),
    _q("蛋糕要烤多久", "natural_language", **{CAKE: 3}),
    _q("成都必去的景点", "natural_language", **{CHENGDU: 3}),
    _q("如何投资基金", "natural_language", **{FUND: 3}),
    _q("Python 怎么管理依赖", "natural_language", **{PYTHON: 3}),
    _q("数据库为什么需要索引", "natural_language", **{DB: 3}),
    _q("租期一般多久", "natural_language", **{LEASE: 3}),
    _q("推荐系统如何做多样性", "natural_language", **{REC: 3}),
    _q("本季度营收增长多少", "natural_language", **{REPORT: 3}),

    # ---- synonyms / semantic ----
    _q("关键词搜索", "synonym", **{SEARCH: 3, DOC: 2, MEETING: 2}),
    _q("语义搜索", "synonym", **{VECTOR: 3, SEARCH: 2}),
    _q("全文检索", "synonym", **{SEARCH: 2, VECTOR: 2}),
    _q("近似最近邻", "synonym", **{VECTOR: 2}),
    _q("词向量", "synonym", **{VECTOR: 2}),
    _q("深度学习模型", "synonym", **{ML: 3}),
    _q("自然语言处理", "synonym", **{ML: 2, TRANSFORMER: 2}),
    _q("蛋糕", "synonym", **{CAKE: 3}),
    _q("甜点", "synonym", **{CAKE: 2}),
    _q("烘焙", "synonym", **{CAKE: 2}),
    _q("大熊猫", "synonym", **{CHENGDU: 3}),
    _q("熊猫", "synonym", **{CHENGDU: 3}),
    _q("蜀地", "synonym", **{CHENGDU: 2}),
    _q("财务预算", "synonym", **{BUDGET: 3}),
    _q("资金规划", "synonym", **{BUDGET: 3, FUND: 2}),
    _q("资金", "synonym", **{BUDGET: 2, FUND: 2}),
    _q("客户反馈", "synonym", **{FEEDBACK: 3}),
    _q("用户评价", "synonym", **{FEEDBACK: 3}),
    _q("满意度", "synonym", **{FEEDBACK: 3}),
    _q("编程规范", "synonym", **{PYTHON: 3}),
    _q("代码风格", "synonym", **{PYTHON: 3}),
    _q("规范性", "synonym", **{PYTHON: 2, DB: 2}),
    _q("数据存储", "synonym", **{DB: 3, VECTOR: 1}),
    _q("租赁", "synonym", **{LEASE: 3}),
    _q("锻炼", "synonym", **{FITNESS: 3}),
    _q("运动计划", "synonym", **{FITNESS: 3}),
    _q("理财", "synonym", **{FUND: 3}),
    _q("投资组合", "synonym", **{FUND: 2}),
    _q("汇报", "synonym", **{REPORT: 3}),
    _q("会议记录", "synonym", **{MEETING: 3}),

    # ---- combined filters ----
    _q("pdf 机器学习", "filter", **{ML: 3}),
    _q("表格 预算", "filter", **{BUDGET: 3}),
    _q("演示文稿 季度汇报", "filter", **{REPORT: 3}),
    _q("pdf 基金投资", "filter", **{FUND: 3}),
    _q("pdf 租房合同", "filter", **{LEASE: 3}),
    _q("表格 用户反馈", "filter", **{FEEDBACK: 3}),
    _q("docx 数据库设计", "filter", **{DB: 3}),
    _q("docx 向量检索", "filter", **{VECTOR: 3}),
    _q("markdown 推荐系统", "filter", **{REC: 3}),
    _q("markdown 搜索策略", "filter", **{SEARCH: 3}),
    _q("txt 巧克力蛋糕", "filter", **{CAKE: 3}),
    _q("markdown 成都", "filter", **{CHENGDU: 3}),
    _q("pdf transformer", "filter", **{ML: 2}),
    _q("docx 产品需求", "filter", **{DOC: 3}),
    _q("演示文稿 活跃用户", "filter", **{REPORT: 3}),
    _q("txt 健身", "filter", **{FITNESS: 3}),

    # ---- no-result ----
    _q("量子计算", "no_result"),
    _q("区块链技术", "no_result"),
    _q("养猫攻略", "no_result"),
    _q("股票短线技巧", "no_result"),
    _q("如何种花", "no_result"),
    _q("汽车维修手册", "no_result"),
    _q("西班牙语学习", "no_result"),
    _q("小提琴教程", "no_result"),
    _q("登山装备清单", "no_result"),
    _q("如何做面包", "no_result"),
    _q("卫星通信原理", "no_result"),
    _q("核聚变技术", "no_result"),
    _q("倒排索引", "no_result"),
]

DATASET_VERSION = "1.0"


def iter_queries() -> list[Query]:
    return list(QUERIES)


def count() -> int:
    return len(QUERIES)
