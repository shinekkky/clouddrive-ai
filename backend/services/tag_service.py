"""File tag extraction (AI) + normalization + user tag management."""

from __future__ import annotations

import re

from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.core.ids import new_id
from backend.models.file import File, FileChunk
from backend.models.tag import FileTag, Tag
from backend.services import event_service, llm_service

TAG_TYPES = {"topic", "entity", "time", "project", "document_type", "keyword"}

_TYPE_ALIASES = {
    "主题": "topic", "话题": "topic",
    "人物": "entity", "实体": "entity", "组织": "entity", "产品": "entity", "地点": "entity", "景点": "entity", "地方": "entity",
    "时间": "time", "日期": "time",
    "项目": "project",
    "文档类型": "document_type", "类型": "document_type",
    "关键词": "keyword", "关键字": "keyword", "美食": "keyword",
}


def _canonical_type(t: str) -> str:
    t = t.strip()
    if t in TAG_TYPES:
        return t
    return _TYPE_ALIASES.get(t, "keyword")


def normalize_name(name: str) -> str:
    return re.sub(r"\s+", " ", name.strip()).lower()


def _content_sample(db: Session, file_id: str, max_chars: int = 1500) -> str:
    chunks = list(
        db.scalars(select(FileChunk).where(FileChunk.file_id == file_id).order_by(FileChunk.chunk_index).limit(8)).all()
    )
    return "\n".join(c.text for c in chunks)[:max_chars]


def ai_extract_tags(name: str, file_type: str, text: str) -> list[dict]:
    llm = llm_service.get_llm()
    if llm is None:
        return []
    prompt = (
        f"文件名：{name}\n文件类型：{file_type}\n内容摘要：\n{text[:1500]}\n\n"
        "请从文件真实内容中提取标签，标签类型限：topic(主题)、entity(人物/组织/产品/地点)、time(时间)、"
        "project(项目)、document_type(文档类型)、keyword(关键词)。不要用文件名直接当作标签。"
    )
    try:
        result = llm.generate_json(
            [{"role": "user", "content": prompt}],
            system='只输出 JSON，标签类型为 topic/entity/time/project/document_type/keyword：{"tags": [{"name": 标签, "type": 类型, "confidence": 0-1}]}',
            max_tokens=700,
        )
    except Exception:  # noqa: BLE001
        return []
    out = []
    # Format A: {"tags": [{name, type, confidence}]}
    tags = result.get("tags")
    if isinstance(tags, list):
        for t in tags:
            if not isinstance(t, dict):
                continue
            nm = str(t.get("name", "")).strip()
            typ = _canonical_type(str(t.get("type", "keyword")))
            if nm:
                out.append({"name": nm, "type": typ, "confidence": _conf(t)})
    # Format B: {"topic": [...], "entity": [...], ...} grouped by type
    for key in ("topic", "entity", "time", "project", "document_type", "keyword"):
        vals = result.get(key)
        if isinstance(vals, list):
            for v in vals:
                nm = str(v).strip() if isinstance(v, str) else str(v.get("name", "")).strip() if isinstance(v, dict) else ""
                if nm:
                    out.append({"name": nm, "type": key, "confidence": 0.8})
    return out[:10]


def _conf(t: dict) -> float:
    try:
        return float(t.get("confidence", 0.6))
    except (TypeError, ValueError):
        return 0.6


def get_or_create_tag(db: Session, user_id: str, name: str, tag_type: str = "keyword") -> Tag:
    norm = normalize_name(name)
    existing = db.scalar(
        select(Tag).where(Tag.user_id == user_id, Tag.normalized_name == norm, Tag.tag_type == tag_type)
    )
    if existing:
        return existing
    tag = Tag(id=new_id("t_"), user_id=user_id, name=name, normalized_name=norm, tag_type=tag_type, is_ai_generated=True)
    db.add(tag)
    db.commit()
    return tag


def extract_and_attach(db: Session, user_id: str, file: File) -> list[Tag]:
    text = _content_sample(db, file.id)
    results = ai_extract_tags(file.name, file.file_type, text)
    model = llm_service.status()["model"]
    attached: list[Tag] = []
    for r in results:
        tag = get_or_create_tag(db, user_id, r["name"], r["type"])
        existing = db.get(FileTag, (file.id, tag.id))
        if existing is None:
            db.add(FileTag(file_id=file.id, tag_id=tag.id, source="ai", confidence=r["confidence"], model_version=model))
            attached.append(tag)
    db.commit()
    if attached:
        event_service.record_event(db, user_id, "file.tag.generated", {"file_id": file.id, "count": len(attached)})
    return attached


def list_tags(db: Session, user_id: str) -> list[Tag]:
    return list(db.scalars(select(Tag).where(Tag.user_id == user_id).order_by(Tag.name)).all())


def files_by_tag(db: Session, user_id: str, tag_id: str) -> list[File]:
    return list(
        db.scalars(
            select(File).join(FileTag, FileTag.file_id == File.id).where(File.user_id == user_id, FileTag.tag_id == tag_id)
        ).all()
    )


def add_user_tag(db: Session, user_id: str, file: File, name: str, tag_type: str = "keyword") -> Tag:
    tag = get_or_create_tag(db, user_id, name, tag_type)
    if db.get(FileTag, (file.id, tag.id)) is None:
        db.add(FileTag(file_id=file.id, tag_id=tag.id, source="manual"))
        db.commit()
    return tag


def remove_tag(db: Session, user_id: str, file_id: str, tag_id: str) -> None:
    ft = db.get(FileTag, (file_id, tag_id))
    if ft is not None:
        db.delete(ft)
        db.commit()
