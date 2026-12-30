"""AI assistant evaluation dataset — hand-annotated against benchmark/corpus.py.

Each case was authored and reviewed by the dataset author based on the known
corpus content (NOT LLM self-evaluation). Ground truth is versioned.
"""

from __future__ import annotations

from dataclasses import dataclass, field

# Short aliases → corpus filenames (source of truth).
CAKE = "巧克力蛋糕食谱.txt"
CHENGDU = "成都旅行攻略.md"
LEASE = "租房合同样本.pdf"
FITNESS = "健身计划与饮食.txt"
BUDGET = "2026年度预算.xlsx"
REPORT = "季度业务汇报.pptx"
FUND = "基金投资入门.pdf"
PYTHON = "Python最佳实践.md"
SEARCH = "搜索策略设计.md"
ML = "机器学习入门指南.pdf"
TRANSFORMER = "transformer架构笔记.md"
VECTOR = "向量检索与Embedding技术.docx"
PRD = "CloudDrive产品需求文档.docx"
WEEKLY = "项目周报-2026W51.md"
MEETING = "会议纪要-产品评审.txt"
REC = "推荐系统设计.md"
DB = "数据库设计规范.docx"
FEEDBACK = "用户反馈统计.xlsx"
PLAN_V1 = "项目计划_v1.txt"
PLAN_V2 = "项目计划_v2.txt"


@dataclass(frozen=True)
class AssistantCase:
    case_id: str
    query: str
    relevant_file_ids: list[str]
    expected_answer: str
    expected_citations: list[str]
    scenario_type: str  # single_fact|multi_file|locate|extraction|summary|comparison|similar_query|refusal_no_file|refusal_insufficient
    difficulty: str = "easy"
    allow_refusal: bool = False
    reviewed: bool = True


def _c(case_id, query, relevant, expected, citations, scenario, difficulty="easy", allow_refusal=False):
    return AssistantCase(case_id, query, relevant, expected, citations, scenario, difficulty, allow_refusal)


CASES: list[AssistantCase] = [
    # ---- single-fact Q&A ----
    _c("sf-001", "巧克力蛋糕需要哪些原料？", [CAKE], "面粉、糖、可可粉、鸡蛋、黄油", [CAKE], "single_fact"),
    _c("sf-002", "蛋糕要烤多少度、多少分钟？", [CAKE], "180 摄氏度烤 35 分钟", [CAKE], "single_fact"),
    _c("sf-003", "成都旅行攻略里推荐了哪些美食？", [CHENGDU], "火锅、串串香、担担面、龙抄手", [CHENGDU], "single_fact"),
    _c("sf-004", "租房合同的月租金是多少？", [LEASE], "5000 元", [LEASE], "single_fact"),
    _c("sf-005", "租房合同的押金是多少？", [LEASE], "一个月的租金", [LEASE], "single_fact"),
    _c("sf-006", "健身计划里每周做几次力量训练？", [FITNESS], "三次", [FITNESS], "single_fact"),
    _c("sf-007", "健身饮食建议每公斤体重摄入多少蛋白质？", [FITNESS], "1.6 克", [FITNESS], "single_fact"),
    _c("sf-008", "2026年度预算里研发预算是多少？", [BUDGET], "500 万", [BUDGET], "single_fact", "medium"),
    _c("sf-009", "季度业务汇报里营收同比增长多少？", [REPORT], "35%", [REPORT], "single_fact"),
    _c("sf-010", "季度业务汇报里月活跃用户是多少？", [REPORT], "50 万", [REPORT], "single_fact"),
    _c("sf-011", "基金投资入门里提到什么方式可以平摊成本？", [FUND], "定投", [FUND], "single_fact"),
    _c("sf-012", "Python最佳实践里推荐用什么工具做单元测试？", [PYTHON], "pytest", [PYTHON], "single_fact"),
    _c("sf-013", "季度业务汇报里零结果率降至多少？", [REPORT], "8%", [REPORT], "single_fact"),
    _c("sf-014", "季度业务汇报里搜索采用率达到多少？", [REPORT], "62%", [REPORT], "single_fact"),
    _c("sf-015", "Python最佳实践里推荐如何隔离依赖？", [PYTHON], "使用 virtualenv 或 venv", [PYTHON], "single_fact"),
    _c("sf-016", "数据库设计里为什么要建索引？", [DB], "加速高频查询，但避免过多索引影响写入", [DB], "single_fact", "medium"),

    # ---- multi-file comprehensive ----
    _c("mf-001", "搜索策略在哪些文档里被提及？", [SEARCH, PRD, WEEKLY, MEETING], "搜索策略设计、产品需求文档、项目周报、会议纪要", [SEARCH, PRD], "multi_file", "medium"),
    _c("mf-002", "Reranker 在哪些文件里出现？", [SEARCH, PRD, MEETING], "搜索策略设计、产品需求文档、会议纪要", [SEARCH, PRD], "multi_file", "medium"),
    _c("mf-003", "向量检索相关的文档有哪些？", [VECTOR, SEARCH, PRD], "向量检索与Embedding技术、搜索策略设计、产品需求文档", [VECTOR, SEARCH], "multi_file", "medium"),
    _c("mf-004", "机器学习相关内容出现在哪些文件？", [ML, TRANSFORMER], "机器学习入门指南、transformer架构笔记", [ML, TRANSFORMER], "multi_file"),
    _c("mf-005", "财务相关的文档有哪些？", [BUDGET, FUND], "2026年度预算、基金投资入门", [BUDGET, FUND], "multi_file"),
    _c("mf-006", "关于推荐系统讲了什么？", [REC], "召回与排序、协同过滤、内容推荐、多样性、CTR", [REC], "multi_file"),
    _c("mf-007", "比较 BM25 和向量检索的特点", [SEARCH, VECTOR], "BM25 关键词精确匹配；向量检索语义相似", [SEARCH, VECTOR], "multi_file", "medium"),

    # ---- content location ----
    _c("loc-001", "哪份文件记录了项目预算？", [BUDGET], "2026年度预算.xlsx", [BUDGET], "locate"),
    _c("loc-002", "哪份文件是租房合同？", [LEASE], "租房合同样本.pdf", [LEASE], "locate"),
    _c("loc-003", "哪份文件是蛋糕食谱？", [CAKE], "巧克力蛋糕食谱.txt", [CAKE], "locate"),
    _c("loc-004", "季度汇报在哪份文件？", [REPORT], "季度业务汇报.pptx", [REPORT], "locate"),
    _c("loc-005", "用户反馈统计在哪份文件？", [FEEDBACK], "用户反馈统计.xlsx", [FEEDBACK], "locate"),

    # ---- extraction (numbers/dates/entities) ----
    _c("ex-001", "2026年度预算里营销预算是多少？", [BUDGET], "300 万", [BUDGET], "extraction", "medium"),
    _c("ex-002", "用户反馈统计里搜索的好评数是多少？", [FEEDBACK], "320", [FEEDBACK], "extraction", "medium"),
    _c("ex-003", "推荐功能的满意度是多少？", [FEEDBACK], "77.8%", [FEEDBACK], "extraction", "medium"),
    _c("ex-004", "机器学习入门指南里提到哪些学习类型？", [ML], "监督学习、无监督学习", [ML], "extraction"),
    _c("ex-005", "transformer架构笔记里提到什么机制？", [TRANSFORMER], "注意力机制 / Self-Attention", [TRANSFORMER], "extraction"),
    _c("ex-006", "成都旅行攻略里提到哪些景点？", [CHENGDU], "大熊猫基地、都江堰、宽窄巷子", [CHENGDU], "extraction"),
    _c("ex-007", "数据库设计规范里提到哪些要点？", [DB], "范式化、索引、外键、数据隔离", [DB], "extraction"),

    # ---- summary ----
    _c("sum-001", "总结一下搜索策略设计文档", [SEARCH], "BM25、向量检索、混合检索、RRF、Reranker、评估指标", [SEARCH], "summary", "medium"),
    _c("sum-002", "总结机器学习入门指南", [ML], "监督学习、无监督学习、神经网络、深度学习、Transformer", [ML], "summary", "medium"),
    _c("sum-003", "总结项目周报", [WEEKLY], "搜索接口与文件管理、接入 Embedding、评估召回率与延迟", [WEEKLY], "summary"),
    _c("sum-004", "总结基金投资入门", [FUND], "指数基金、风险评估、分散投资、复利、定投", [FUND], "summary"),
    _c("sum-005", "总结推荐系统设计", [REC], "召回与排序、协同过滤、内容推荐、多样性、离线指标", [REC], "summary"),

    # ---- comparison ----
    _c("cmp-001", "项目计划 v1 和 v2 有什么差异？", [PLAN_V1, PLAN_V2], "v2 在第二阶段增加了开发、第三阶段增加了推广", [PLAN_V1, PLAN_V2], "comparison", "hard"),
    _c("cmp-002", "监督学习和无监督学习有什么区别？", [ML], "监督学习用带标签数据；无监督学习用无标签数据", [ML], "comparison", "medium"),
    _c("cmp-003", "BM25 和向量检索有什么不同？", [SEARCH, VECTOR], "BM25 关键词精确匹配；向量检索语义相似", [SEARCH, VECTOR], "comparison", "medium"),

    # ---- similar / fuzzy expressions ----
    _c("sq-001", "蛋糕怎么做？", [CAKE], "混合干湿原料，180 度烤 35 分钟", [CAKE], "similar_query"),
    _c("sq-002", "去成都玩什么？", [CHENGDU], "大熊猫基地、都江堰、宽窄巷子，火锅等美食", [CHENGDU], "similar_query"),
    _c("sq-003", "怎么投资基金？", [FUND], "评估风险、分散投资、长期持有、定投", [FUND], "similar_query"),
    _c("sq-004", "数据库应该怎么设计？", [DB], "范式化、建索引、外键、用户数据隔离", [DB], "similar_query"),
    _c("sq-005", "健身饮食怎么安排？", [FITNESS], "每公斤体重 1.6 克蛋白质，多吃鸡胸肉鸡蛋", [FITNESS], "similar_query"),
    _c("sq-006", "大熊猫去哪看？", [CHENGDU], "大熊猫基地", [CHENGDU], "similar_query"),

    # ---- refusal: no relevant file ----
    _c("rf-001", "我的股票应该怎么操作？", [], "", [], "refusal_no_file", "easy", allow_refusal=True),
    _c("rf-002", "汽车保养周期是多久？", [], "", [], "refusal_no_file", allow_refusal=True),
    _c("rf-003", "如何申请美国签证？", [], "", [], "refusal_no_file", allow_refusal=True),
    _c("rf-004", "我的 WiFi 密码是什么？", [], "", [], "refusal_no_file", allow_refusal=True),
    _c("rf-005", "如何养一只猫？", [], "", [], "refusal_no_file", allow_refusal=True),
    _c("rf-006", "量子计算机的原理是什么？", [], "", [], "refusal_no_file", "medium", allow_refusal=True),

    # ---- refusal: insufficient evidence ----
    _c("ri-001", "这份租房合同里违约金是多少？", [LEASE], "", [LEASE], "refusal_insufficient", "medium", allow_refusal=True),
    _c("ri-002", "预算里员工的工资是多少？", [BUDGET], "", [], "refusal_insufficient", "medium", allow_refusal=True),
    _c("ri-003", "会议纪要里提到了哪些具体参会人员？", [MEETING], "", [], "refusal_insufficient", "medium", allow_refusal=True),
    _c("ri-004", "蛋糕食谱里的糖具体用多少克？", [CAKE], "", [], "refusal_insufficient", "medium", allow_refusal=True),

    # ---- citation must match ----
    _c("cm-001", "蛋糕用什么原料，引用蛋糕食谱", [CAKE], "面粉、糖、可可粉、鸡蛋、黄油", [CAKE], "extraction"),
    _c("cm-002", "成都有哪些景点，请给出处", [CHENGDU], "大熊猫基地、都江堰、宽窄巷子", [CHENGDU], "extraction"),
    _c("cm-003", "研发预算多少，给出文件来源", [BUDGET], "500 万", [BUDGET], "extraction", "medium"),
    _c("cm-004", "租房押金多少，标注出处", [LEASE], "一个月租金", [LEASE], "extraction"),
]

DATASET_VERSION = "1.0"


def iter_cases() -> list[AssistantCase]:
    return list(CASES)


def count() -> int:
    return len(CASES)
