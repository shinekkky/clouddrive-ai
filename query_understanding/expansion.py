"""Lightweight query expansion (synonyms + CN/EN mapping + abbreviations).

Traceable: the original query is always preserved; expansion only appends
candidate terms. Exact-filename queries are never expanded (to avoid distortion).
"""

from __future__ import annotations

_SYNONYMS: dict[str, list[str]] = {
    "向量检索": ["语义检索", "embedding", "相似度检索"],
    "关键词检索": ["全文检索", "bm25"],
    "语义搜索": ["向量搜索", "embedding 检索"],
    "机器学习": ["深度学习", "神经网络", "machine learning"],
    "深度学习": ["神经网络", "机器学习"],
    "自然语言处理": ["nlp", "文本处理"],
    "数据库": ["数据存储", "database"],
    "推荐": ["推荐系统", "个性化"],
    "预算": ["财务", "资金"],
    "合同": ["租赁", "租房"],
    "健身": ["锻炼", "运动"],
    "基金": ["投资", "理财"],
    "食谱": ["蛋糕", "烘焙", "菜谱"],
    "成都": ["蜀地", "四川"],
    "熊猫": ["大熊猫"],
}

_ABBREVIATIONS: dict[str, str] = {
    "rrf": "reciprocal rank fusion",
    "ndcg": "normalized discounted cumulative gain",
    "mrr": "mean reciprocal rank",
    "nlp": "自然语言处理",
    "ml": "machine learning",
    "ai": "人工智能",
}


def expand(query: str) -> list[str]:
    """Return extra query terms (excluding the original)."""
    q = query.strip()
    if not q:
        return []
    terms: list[str] = []
    ql = q.lower()
    for src, targets in _SYNONYMS.items():
        if src in q or src.lower() in ql:
            terms.extend(t for t in targets if t not in q and t.lower() not in ql)
    for abbr, full in _ABBREVIATIONS.items():
        if re_match_word(ql, abbr) and full not in q:
            terms.append(full)
    # de-dup, keep order
    seen: set[str] = set()
    out: list[str] = []
    for t in terms:
        if t.lower() not in seen:
            seen.add(t.lower())
            out.append(t)
    return out[:6]


def expanded_query(query: str) -> str:
    extra = expand(query)
    if not extra:
        return query
    return f"{query} {' '.join(extra)}"


def re_match_word(lower_text: str, word: str) -> bool:
    import re

    return bool(re.search(rf"\b{re.escape(word)}\b", lower_text))
