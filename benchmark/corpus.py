"""Shared benchmark/seed corpus — 18 real documents across txt/md/docx/xlsx/pptx/pdf.

`render_bytes` produces real files in each format; the ingestion parsers read
them back. The benchmark uses this same corpus (rendered → parsed → chunked →
embedded) so evaluation reflects the real pipeline, not synthetic text blobs.
"""

from __future__ import annotations

import io
from dataclasses import dataclass

_MIME = {
    "md": "text/markdown",
    "txt": "text/plain",
    "docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    "pptx": "application/vnd.openxmlformats-officedocument.presentationml.presentation",
    "pdf": "application/pdf",
}

_ZH_FONT = "C:/Windows/Fonts/simhei.ttf"


@dataclass
class CorpusDoc:
    filename: str
    mime_type: str
    data: bytes


DOCUMENTS: list[dict] = [
    {
        "filename": "CloudDrive产品需求文档.docx", "format": "docx",
        "title": "CloudDrive AI 产品需求文档",
        "paragraphs": [
            "CloudDrive AI 是面向个人云端资产的智能搜索与文件管理产品，核心能力包括 AI 搜索、智能整理与文件推荐。",
            "搜索模块支持关键词检索 BM25、向量检索以及混合检索，通过 Reciprocal Rank Fusion 融合多路召回结果。",
            "混合检索之后接入交叉编码器 Reranker 对候选结果进行精排，提升长尾查询的准确率。",
            "智能整理模块提供文件自动分类、重复文件检测与批量整理，所有操作可撤销并保留审计记录。",
            "评估指标采用 MRR、NDCG@5 与 NDCG@10，通过离线 Benchmark 持续比较各搜索策略的效果。",
        ],
    },
    {
        "filename": "搜索策略设计.md", "format": "md", "title": "搜索策略设计",
        "text": (
            "# 搜索策略设计\n\n"
            "BM25 是关键词检索的强基线，擅长精确匹配文件名与内容词。\n\n"
            "向量检索使用 BGE Embedding 计算余弦相似度，处理语义相近但用词不同的查询。\n\n"
            "混合检索 Hybrid 将 BM25 与向量召回通过 RRF 或加权融合，兼顾精确与语义。\n\n"
            "Reranker 使用交叉编码器对 Top 候选精排，显著提升 NDCG。\n\n"
            "离线评测指标包括 Recall、Precision、MRR 与 NDCG。\n"
        ),
    },
    {
        "filename": "项目周报-2026W51.md", "format": "md", "title": "项目周报 2026W51",
        "text": (
            "# 项目周报（2026 W51）\n\n"
            "本周完成了搜索接口设计与文件管理模块，搜索策略包括 BM25、向量检索与混合检索。\n\n"
            "下一步接入 Embedding 模型，评估向量检索的召回率与延迟。\n\n"
            "风险：向量检索依赖 Embedding 服务，需要评估成本与 P95 延迟。\n"
        ),
    },
    {
        "filename": "机器学习入门指南.pdf", "format": "pdf", "title": "机器学习入门指南",
        "pages": [
            "机器学习入门指南：监督学习与无监督学习。",
            "监督学习使用带标签的数据训练模型，常见任务包括分类与回归。",
            "无监督学习在无标签数据中发现结构，例如聚类与降维。",
            "神经网络由多层神经元构成，深度学习使用更深的网络自动提取特征。",
            "Transformer 是一种基于注意力机制的架构，广泛用于自然语言处理。",
        ],
    },
    {
        "filename": "transformer架构笔记.md", "format": "md", "title": "Transformer 架构笔记",
        "text": (
            "# Transformer 架构笔记\n\n"
            "Transformer 完全基于注意力机制，不依赖循环结构。\n\n"
            "Self-Attention 让每个词都能关注序列中的其他词，捕捉长距离依赖。\n\n"
            "模型分为编码器 Encoder 与解码器 Decoder，BERT 只使用编码器。\n\n"
            "多头注意力 Multi-Head Attention 并行学习不同的表示子空间。\n"
        ),
    },
    {
        "filename": "向量检索与Embedding技术.docx", "format": "docx",
        "title": "向量检索与 Embedding 技术",
        "paragraphs": [
            "Embedding 将文本映射为固定维度的向量，语义相近的文本向量距离更近。",
            "BGE 系列模型对中英文混合文本效果良好，支持 512 维向量。",
            "向量检索通过余弦相似度计算查询与文档的相似程度，返回 Top-K 候选。",
            "生产环境可使用 pgvector 存储向量，配合 HNSW 索引加速近似最近邻搜索。",
            "语义搜索能召回用词不同但含义相近的内容，弥补关键词检索的不足。",
        ],
    },
    {
        "filename": "2026年度预算.xlsx", "format": "xlsx", "title": "2026 年度预算",
        "sheets": [
            [["科目", "预算(万)", "实际(万)"], ["研发", "500", "480"], ["营销", "300", "320"], ["运营", "150", "140"], ["合计", "950", "940"]],
            [["季度", "营收(万)", "利润(万)"], ["Q1", "1200", "260"], ["Q2", "1350", "300"], ["Q3", "1500", "340"], ["Q4", "1700", "400"]],
        ],
    },
    {
        "filename": "用户反馈统计.xlsx", "format": "xlsx", "title": "用户反馈统计",
        "sheets": [
            [["功能", "好评", "差评", "满意度"], ["搜索", "320", "40", "88.9%"], ["推荐", "210", "60", "77.8%"], ["智能整理", "150", "20", "88.2%"]],
        ],
    },
    {
        "filename": "季度业务汇报.pptx", "format": "pptx", "title": "季度业务汇报",
        "slides": [
            ("营收增长", "本季度营收同比增长 35%，达到 1500 万元。"),
            ("活跃用户", "月活跃用户突破 50 万，搜索采用率达到 62%。"),
            ("搜索体验", "零结果率降至 8%，平均检索耗时 120 毫秒。"),
            ("下一步", "上线混合检索与重排序，继续优化搜索相关性。"),
        ],
    },
    {
        "filename": "巧克力蛋糕食谱.txt", "format": "txt", "title": "巧克力蛋糕食谱",
        "text": (
            "Chocolate Cake Recipe\n\n"
            "Ingredients: flour, sugar, cocoa powder, eggs, butter.\n\n"
            "Mix dry ingredients, add wet ingredients, bake at 180C for 35 minutes.\n\n"
            "Let cool before frosting with chocolate ganache.\n"
        ),
    },
    {
        "filename": "成都旅行攻略.md", "format": "md", "title": "成都旅行攻略",
        "text": (
            "# 成都旅行攻略\n\n"
            "目的地：成都。必去景点包括大熊猫基地、都江堰与宽窄巷子。\n\n"
            "美食推荐：火锅、串串香、担担面与龙抄手。\n\n"
            "交通：地铁覆盖主要景点，熊猫基地建议上午前往。\n"
        ),
    },
    {
        "filename": "Python最佳实践.md", "format": "md", "title": "Python 最佳实践",
        "text": (
            "# Python 最佳实践\n\n"
            "使用类型注解 typing 提升代码可读性，配合 mypy 静态检查。\n\n"
            "为关键逻辑编写单元测试，使用 pytest 组织测试用例。\n\n"
            "每个项目使用独立的 virtualenv 或 venv 隔离依赖。\n\n"
            "遵循 PEP8 代码风格，保持命名一致与可维护性。\n"
        ),
    },
    {
        "filename": "数据库设计规范.docx", "format": "docx", "title": "数据库设计规范",
        "paragraphs": [
            "数据库设计应遵循范式化原则，消除冗余并保证数据一致性。",
            "为高频查询字段建立索引，但避免过多索引影响写入性能。",
            "使用外键维护表间关系，重要操作需要审计记录。",
            "多租户系统必须按用户标识进行数据隔离，防止越权访问。",
        ],
    },
    {
        "filename": "租房合同样本.pdf", "format": "pdf", "title": "租房合同样本",
        "pages": [
            "租房合同：甲方出租房屋，乙方承租。",
            "月租金为人民币 5000 元，押金为一个月的租金。",
            "租期为一年，自 2026 年 1 月 1 日至 2026 年 12 月 31 日。",
            "提前解约需提前一个月书面通知，违约方承担违约责任。",
        ],
    },
    {
        "filename": "健身计划与饮食.txt", "format": "txt", "title": "健身计划与饮食",
        "text": (
            "健身计划：每周三次力量训练，包含深蹲、卧推与硬拉。\n\n"
            "搭配两次有氧运动，如跑步或游泳，每次 30 分钟。\n\n"
            "饮食：每公斤体重摄入 1.6 克蛋白质，多吃鸡胸肉与鸡蛋。\n\n"
            "保证充足睡眠，训练后及时补充碳水与蛋白质。\n"
        ),
    },
    {
        "filename": "基金投资入门.pdf", "format": "pdf", "title": "基金投资入门",
        "pages": [
            "基金投资入门：指数基金是被动投资的代表。",
            "投资前评估风险承受能力，避免追涨杀跌。",
            "分散投资降低单一资产波动，长期持有享受复利。",
            "定投可以平摊成本，适合长期稳健增值。",
        ],
    },
    {
        "filename": "会议纪要-产品评审.txt", "format": "txt", "title": "会议纪要-产品评审",
        "text": (
            "会议纪要：产品评审\n\n"
            "讨论 AI 搜索的相关性排序策略，决定优先实现 BM25 关键词检索。\n\n"
            "随后引入向量检索与 Reranker 提升长尾查询效果。\n\n"
            "智能整理先做规则分类基线，再逐步加入语义标签。\n\n"
            "行动项：整理搜索召回与排序的评估指标（MRR、NDCG@K）。\n"
        ),
    },
    {
        "filename": "推荐系统设计.md", "format": "md", "title": "推荐系统设计",
        "text": (
            "# 推荐系统设计\n\n"
            "推荐分为召回与排序两个阶段，召回用协同过滤或内容相似度生成候选。\n\n"
            "协同过滤基于用户行为相似性，内容推荐基于文件向量相似度。\n\n"
            "排序阶段综合考虑点击率 CTR 与多样性，避免重复曝光。\n\n"
            "推荐效果通过 Recall、NDCG 与覆盖率等离线指标评估。\n"
        ),
    },
]


def render_bytes(spec: dict) -> bytes:
    fmt = spec["format"]
    if fmt in ("md", "txt"):
        return spec["text"].encode("utf-8")
    if fmt == "docx":
        from docx import Document

        d = Document()
        d.add_heading(spec["title"], 0)
        for p in spec["paragraphs"]:
            d.add_paragraph(p)
        buf = io.BytesIO()
        d.save(buf)
        return buf.getvalue()
    if fmt == "xlsx":
        import openpyxl

        wb = openpyxl.Workbook()
        for i, sheet_rows in enumerate(spec["sheets"]):
            ws = wb.active if i == 0 else wb.create_sheet()
            for row in sheet_rows:
                ws.append(row)
        buf = io.BytesIO()
        wb.save(buf)
        return buf.getvalue()
    if fmt == "pptx":
        from pptx import Presentation

        prs = Presentation()
        for title, body in spec["slides"]:
            slide = prs.slides.add_slide(prs.slide_layouts[1])
            slide.shapes.title.text = title
            slide.placeholders[1].text = body
        buf = io.BytesIO()
        prs.save(buf)
        return buf.getvalue()
    if fmt == "pdf":
        from fpdf import FPDF

        pdf = FPDF()
        pdf.add_font("SimHei", "", _ZH_FONT)
        pdf.add_page()
        pdf.set_font("SimHei", size=12)
        for i, page in enumerate(spec["pages"]):
            if i > 0:
                pdf.add_page()
            pdf.multi_cell(0, 8, page)
        return pdf.output()
    raise ValueError(f"unknown format {fmt}")


def iter_documents() -> list[CorpusDoc]:
    out: list[CorpusDoc] = []
    for spec in DOCUMENTS:
        out.append(
            CorpusDoc(
                filename=spec["filename"],
                mime_type=_MIME[spec["format"]],
                data=render_bytes(spec),
            )
        )
    return out


def filename_set() -> set[str]:
    return {spec["filename"] for spec in DOCUMENTS}
