"""File classification: AI (LLM) with honest rule fallback."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.core.ids import new_id
from backend.models.file import File, FileChunk
from backend.models.organization import ClassificationResult
from backend.services import event_service, llm_service, taxonomy
from backend.services.taxonomy import TAXONOMY

_RULE_KEYWORDS: list[tuple[tuple[str, str | None], list[str]]] = [
    (("工作办公", "会议记录"), ["会议", "纪要", "评审"]),
    (("财务资料", "财务报表"), ["预算", "财务", "报表", "基金", "投资", "营收", "利润"]),
    (("财务资料", "报销"), ["报销"]),
    (("财务资料", "账单"), ["账单", "发票"]),
    (("工作办公", "合同"), ["合同", "租赁", "租房"]),
    (("工作办公", "工作报告"), ["报告", "汇报", "周报", "季报"]),
    (("工作办公", "项目文档"), ["项目", "产品", "需求", "PRD"]),
    (("学习资料", "学术论文"), ["论文"]),
    (("学习资料", "考试资料"), ["考试", "试题", "题库"]),
    (("学习资料", "课程资料"), ["课程", "教程", "指南", "入门"]),
    (("学习资料", "笔记"), ["笔记"]),
    (("个人生活", "旅行"), ["旅行", "攻略", "旅游"]),
    (("个人生活", "个人记录"), ["食谱", "健身", "计划", "生活"]),
    (("技术资料", "技术教程"), ["python", "数据库", "机器学习", "transformer", "向量", "推荐", "搜索", "架构", "编程", "代码"]),
    (("技术资料", "API 文档"), ["api", "接口"]),
]


def rule_classify(name: str, file_type: str, text: str = "") -> dict:
    hay = f"{name} {text}".lower()
    for (top, sub), kws in _RULE_KEYWORDS:
        for kw in kws:
            if kw in hay:
                return {"category": top, "subcategory": sub, "confidence": 0.7, "reason": f"规则命中关键词「{kw}」"}
    # fallback by file type
    from shared.enums import FileType
    mapping = {
        FileType.SPREADSHEET: ("财务资料", "财务报表"),
        FileType.PRESENTATION: ("工作办公", "工作报告"),
        FileType.PDF: ("工作办公", "项目文档"),
        FileType.DOCUMENT: ("工作办公", "项目文档"),
    }
    top, sub = mapping.get(file_type, ("其他", None))
    return {"category": top, "subcategory": sub, "confidence": 0.4, "reason": f"按文件类型「{file_type}」归类"}


def _content_sample(db: Session, file_id: str, max_chars: int = 1500) -> str:
    chunks = list(
        db.scalars(
            select(FileChunk).where(FileChunk.file_id == file_id).order_by(FileChunk.chunk_index).limit(8)
        ).all()
    )
    text = "\n".join(c.text for c in chunks)
    return text[:max_chars]


def ai_classify(name: str, file_type: str, text: str) -> dict | None:
    llm = llm_service.get_llm()
    if llm is None:
        return None
    prompt = (
        f"文件名：{name}\n文件类型：{file_type}\n内容摘要：\n{text[:1500]}\n\n"
        f"分类体系（顶级-子类）：\n{taxonomy.taxonomy_as_text()}\n\n"
        "请从分类体系中为这个文件选择最合适的顶级类别与子类别，并给出置信度(0-1)、一句理由、以及 2-4 个补充标签。"
    )
    try:
        result = llm.generate_json(
            [{"role": "user", "content": prompt}],
            system="你是个人网盘文件分类助手，只输出 JSON：{\"category\": 顶级类别, \"subcategory\": 子类别或null, \"confidence\": 0-1, \"reason\": 理由, \"labels\": [标签]}",
            max_tokens=600,
        )
    except Exception as exc:  # noqa: BLE001 — degrade to rule
        return {"error": str(exc)}

    category = str(result.get("category", "")).strip()
    sub = result.get("subcategory")
    sub = str(sub).strip() if sub else None
    if not taxonomy.valid_category(category, sub):
        return {"error": f"模型输出非法分类 {category}/{sub}"}
    return {
        "category": category,
        "subcategory": sub,
        "confidence": float(result.get("confidence", 0.6)),
        "reason": str(result.get("reason", "")),
        "labels": [str(x) for x in result.get("labels", [])][:5],
    }


def classify_file(db: Session, user_id: str, file: File) -> ClassificationResult:
    text = _content_sample(db, file.id)
    result = ai_classify(file.name, file.file_type, text)
    if result is None or "error" in result:
        source = "rule"
        rule = rule_classify(file.name, file.file_type, text)
        cls = ClassificationResult(
            id=new_id("cl_"),
            file_id=file.id,
            category=rule["category"],
            subcategory=rule["subcategory"],
            confidence=rule["confidence"],
            source="rule",
            reason=result.get("error") if result else rule["reason"],
            model_version="rule-v1" if result is None else f"rule-fallback:{result.get('error', '')[:40]}",
        )
    else:
        source = "ai"
        cls = ClassificationResult(
            id=new_id("cl_"),
            file_id=file.id,
            category=result["category"],
            subcategory=result["subcategory"],
            labels=result.get("labels") or [],
            confidence=result["confidence"],
            source="ai",
            reason=result["reason"],
            model_version=llm_service.status()["model"],
        )
    db.add(cls)
    db.commit()
    event_service.record_event(db, user_id, "file.classification.generated", {"file_id": file.id, "source": source})
    return cls


def list_classifications(db: Session, user_id: str) -> list[ClassificationResult]:
    return list(
        db.scalars(
            select(ClassificationResult)
            .join(File, File.id == ClassificationResult.file_id)
            .where(File.user_id == user_id)
            .order_by(ClassificationResult.created_at.desc())
        ).all()
    )


def set_status(db: Session, user_id: str, classification_id: str, status: str) -> ClassificationResult | None:
    cls = db.get(ClassificationResult, classification_id)
    if cls is None:
        return None
    cls.status = status
    db.commit()
    event_service.record_event(
        db, user_id,
        "file.classification.accepted" if status == "accepted" else "file.classification.rejected",
        {"classification_id": classification_id, "file_id": cls.file_id},
    )
    return cls
