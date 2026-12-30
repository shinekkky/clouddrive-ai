"""Rule-based query intent & constraint extraction (pure, no backend import)."""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from shared.enums import FileType

_TYPE_KEYWORDS: dict[str, FileType] = {
    "pdf": FileType.PDF,
    "ppt": FileType.PRESENTATION, "pptx": FileType.PRESENTATION,
    "演示": FileType.PRESENTATION, "幻灯片": FileType.PRESENTATION,
    "文档": FileType.DOCUMENT, "word": FileType.DOCUMENT, "doc": FileType.DOCUMENT,
    "docx": FileType.DOCUMENT, "文本": FileType.DOCUMENT, "txt": FileType.DOCUMENT,
    "表格": FileType.SPREADSHEET, "excel": FileType.SPREADSHEET, "xls": FileType.SPREADSHEET,
    "xlsx": FileType.SPREADSHEET, "csv": FileType.SPREADSHEET,
    "图片": FileType.IMAGE, "image": FileType.IMAGE, "照片": FileType.IMAGE,
    "png": FileType.IMAGE, "jpg": FileType.IMAGE, "jpeg": FileType.IMAGE,
    "视频": FileType.VIDEO, "video": FileType.VIDEO, "音频": FileType.AUDIO, "audio": FileType.AUDIO,
    "压缩": FileType.ARCHIVE, "zip": FileType.ARCHIVE, "rar": FileType.ARCHIVE,
}

_EXTENSION_RE = re.compile(r"\.(pdf|docx?|xlsx?|pptx?|txt|md|csv|png|jpe?g|zip|rar)\b", re.IGNORECASE)

_TIME_KEYWORDS = ["最近", "今天", "昨天", "本周", "本月", "上个月", "今年", "去年", "近期"]
_YEAR_RE = re.compile(r"(20\d{2})\s*年")


@dataclass
class QueryIntent:
    original_query: str
    normalized_query: str
    query_type: str  # exact_filename | keyword | natural_language
    file_type: FileType | None = None
    time_constraint: str | None = None
    folder_constraint: str | None = None
    raw: dict = field(default_factory=dict)


def parse_query(query: str, llm=None) -> QueryIntent:
    original = query.strip()
    q = original

    # Folder constraint: "在 X 文件夹里/中"
    folder = None
    m = re.search(r"在[「“\"]?([^」”\"]{1,30})[」”\"]?文件夹", q)
    if m:
        folder = m.group(1).strip()
        q = q.replace(m.group(0), " ")

    # Time constraint
    time_constraint = None
    for kw in _TIME_KEYWORDS:
        if kw in q:
            time_constraint = kw
            break
    ym = _YEAR_RE.search(q)
    if ym:
        time_constraint = f"{ym.group(1)}年"
        q = q.replace(ym.group(0), " ")

    # File-type constraint
    file_type = None
    for kw, ft in _TYPE_KEYWORDS.items():
        if kw in q.lower():
            file_type = ft
            break
    if file_type is None:
        em = _EXTENSION_RE.search(q)
        if em:
            ext = em.group(1).lower()
            file_type = _TYPE_KEYWORDS.get(ext)

    # Exact filename detection: quoted text, or a bare filename with an extension.
    query_type = "keyword"
    normalized = q.strip()
    if original.startswith('"') and original.endswith('"'):
        query_type = "exact_filename"
        normalized = original[1:-1]
    elif _EXTENSION_RE.search(original) and len(original.split()) <= 4:
        query_type = "exact_filename"
    elif len(original) >= 8 and ("什么" in original or "哪些" in original or "怎么" in original or "如何" in original or original.rstrip("？?").count(" ") >= 3):
        query_type = "natural_language"

    # LLM refinement for complex natural-language queries (optional, not required).
    if llm is not None and query_type == "natural_language":
        try:
            extra = llm.extract_intent(original)
            if extra:
                file_type = extra.get("file_type") or file_type
                time_constraint = extra.get("time") or time_constraint
                folder = extra.get("folder") or folder
        except Exception:  # noqa: BLE001 — LLM is best-effort
            pass

    return QueryIntent(
        original_query=original,
        normalized_query=normalized or original,
        query_type=query_type,
        file_type=file_type,
        time_constraint=time_constraint,
        folder_constraint=folder,
        raw={"had_type_keyword": file_type is not None},
    )
