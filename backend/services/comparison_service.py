"""Multi-file comparison (2–5 files), evidence-backed."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.models.file import File, FileChunk
from backend.services import event_service, llm_service


def compare_files(db: Session, user_id: str, file_ids: list[str]) -> dict:
    llm = llm_service.get_llm()
    file_ids = [fid for fid in file_ids if fid][:5]
    if len(file_ids) < 2:
        return {"status": "too_few"}
    if llm is None:
        return {"status": "unavailable", "reason": "LLM 未配置"}

    files = [db.get(File, fid) for fid in file_ids]
    files = [f for f in files if f is not None and f.user_id == user_id]
    if len(files) < 2:
        return {"status": "not_found"}

    excerpts = []
    for i, f in enumerate(files, start=1):
        chunks = list(db.scalars(select(FileChunk).where(FileChunk.file_id == f.id).order_by(FileChunk.chunk_index).limit(6)).all())
        text = "\n".join(c.text for c in chunks)[:2500]
        excerpts.append(f"【文件{i}】《{f.name}》\n{text}")

    prompt = (
        "\n\n".join(excerpts)
        + "\n\n请比较以上文件：核心内容差异、关键数据差异、时间节点差异、目标/计划差异、相同点与不同点。"
        "每个重要结论后用（文件N）标注依据。若某方面证据不足，明确说明。"
    )
    try:
        raw = llm.generate([{"role": "user", "content": prompt}], system="你是文件对比助手，只依据给定文件内容回答，不编造。", max_tokens=1500)
    except Exception as exc:  # noqa: BLE001
        return {"status": "error", "reason": str(exc)}

    event_service.record_event(db, user_id, "assistant.compare.generated", {"file_ids": file_ids, "count": len(files)})
    event_service.record_event(db, user_id, "file_comparison_completed", {"file_ids": file_ids, "count": len(files)})
    return {"status": "generated", "content": raw, "files": [{"file_id": f.id, "name": f.name} for f in files]}
