"""Duplicate / similar / version detection.

- duplicate: content hash (reuse Round-1 hash dedup).
- similar:   file-level vector (mean of chunk embeddings) → cosine.
- version:   filename-base + content similarity + mtime heuristic.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.core.ids import new_id
from backend.models.enums import FileStatus
from backend.models.file import File, FileChunk
from backend.models.organization import FileRelation, SimilarityGroup
from backend.services import event_service

_VERSION_TOKENS = re.compile(
    r"(v|ver|version|rev)?\s*\d+(\.\d+)*|final|draft|初稿|终稿|定稿|修订|副本|copy|_?\d+$",
    re.IGNORECASE,
)


@dataclass
class _FileVec:
    file: File
    vector: list[float] | None


def _file_vectors(db: Session, user_id: str) -> list[_FileVec]:
    files = list(
        db.scalars(
            select(File).where(File.user_id == user_id, File.status == FileStatus.ACTIVE.value)
        ).all()
    )
    out: list[_FileVec] = []
    for f in files:
        chunks = list(db.scalars(select(FileChunk).where(FileChunk.file_id == f.id)).all())
        embs = [c.embedding for c in chunks if c.embedding]
        if not embs:
            out.append(_FileVec(f, None))
            continue
        dim = len(embs[0])
        vec = [0.0] * dim
        for e in embs:
            for i in range(dim):
                vec[i] += e[i]
        n = len(embs)
        vec = [v / n for v in vec]
        norm = (sum(v * v for v in vec)) ** 0.5 or 1.0
        out.append(_FileVec(f, [v / norm for v in vec]))
    return out


def _cosine(a: list[float], b: list[float]) -> float:
    if not a or not b or len(a) != len(b):
        return 0.0
    return sum(x * y for x, y in zip(a, b))


def detect_duplicates(db: Session, user_id: str) -> list[SimilarityGroup]:
    files = list(
        db.scalars(
            select(File).where(
                File.user_id == user_id, File.status == FileStatus.ACTIVE.value, File.checksum.isnot(None)
            )
        ).all()
    )
    by_hash: dict[str, list[File]] = {}
    for f in files:
        if f.size_bytes <= 0:
            continue
        by_hash.setdefault(f.checksum, []).append(f)

    groups: list[SimilarityGroup] = []
    for checksum, fl in by_hash.items():
        if len(fl) < 2:
            continue
        g = SimilarityGroup(
            id=new_id("sg_"),
            user_id=user_id,
            group_type="duplicate",
            file_ids=[f.id for f in fl],
            score=1.0,
            reason=f"内容哈希一致（{checksum[:12]}…）",
            confidence=1.0,
        )
        db.add(g)
        groups.append(g)
    db.commit()
    if groups:
        event_service.record_event(db, user_id, "file.duplicate.detected", {"count": len(groups)})
    return groups


def detect_similar(db: Session, user_id: str, threshold: float = 0.82) -> list[SimilarityGroup]:
    vecs = [v for v in _file_vectors(db, user_id) if v.vector is not None]
    seen: set[tuple[str, str]] = set()
    groups: list[SimilarityGroup] = []
    for i in range(len(vecs)):
        for j in range(i + 1, len(vecs)):
            a, b = vecs[i], vecs[j]
            if a.file.checksum and a.file.checksum == b.file.checksum:
                continue  # already exact duplicates
            score = _cosine(a.vector, b.vector)
            if score >= threshold:
                pair = tuple(sorted([a.file.id, b.file.id]))
                if pair in seen:
                    continue
                seen.add(pair)
                groups.append(
                    SimilarityGroup(
                        id=new_id("sg_"),
                        user_id=user_id,
                        group_type="similar",
                        file_ids=[a.file.id, b.file.id],
                        score=round(score, 4),
                        reason="文件级向量相似（内容语义相近）",
                        confidence=round(score, 4),
                    )
                )
    db.add_all(groups)
    db.commit()
    if groups:
        event_service.record_event(db, user_id, "file.similarity.detected", {"count": len(groups)})
    return groups


def _base_name(name: str) -> str:
    stem = re.sub(r"\.\w+$", "", name)
    return re.sub(_VERSION_TOKENS, "", stem).strip().rstrip("_- ").lower()


def detect_versions(db: Session, user_id: str) -> list[SimilarityGroup]:
    files = list(
        db.scalars(select(File).where(File.user_id == user_id, File.status == FileStatus.ACTIVE.value)).all()
    )
    vec_by_id = {fv.file.id: fv.vector for fv in _file_vectors(db, user_id) if fv.vector is not None}

    by_base: dict[str, list[File]] = {}
    for f in files:
        base = _base_name(f.name)
        if len(base) >= 2:
            by_base.setdefault(base, []).append(f)

    groups: list[SimilarityGroup] = []
    for base, fl in by_base.items():
        if len(fl) < 2:
            continue
        # Order by modification time (fall back to creation time).
        fl_sorted = sorted(fl, key=lambda f: f.updated_at or f.created_at)

        # Content similarity within the group confirms/weakens the version claim.
        sims = [
            _cosine(vec_by_id[a.id], vec_by_id[b.id])
            for i, a in enumerate(fl_sorted)
            for b in fl_sorted[i + 1 :]
            if a.id in vec_by_id and b.id in vec_by_id
        ]
        avg_sim = (sum(sims) / len(sims)) if sims else None

        if avg_sim is not None and avg_sim >= 0.70:
            confidence = round(min(0.92, 0.5 + avg_sim * 0.5), 3)
            reason = f"文件名基础「{base}」相同 + 内容相似度 {avg_sim:.2f} + 修改时间递进，疑似同一文档多版本"
            status = "confirmed"
        else:
            confidence = 0.4
            reason = f"文件名基础「{base}」相同，但内容相似度不足，仅标记为「疑似版本」（待确认）"
            status = "pending"

        groups.append(
            SimilarityGroup(
                id=new_id("sg_"),
                user_id=user_id,
                group_type="version",
                file_ids=[f.id for f in fl_sorted],
                score=round(avg_sim, 4) if avg_sim is not None else None,
                reason=reason,
                confidence=confidence,
                status=status,
            )
        )
    db.add_all(groups)
    db.commit()
    return groups


def detect_all(db: Session, user_id: str) -> dict:
    return {
        "duplicates": detect_duplicates(db, user_id),
        "similar": detect_similar(db, user_id),
        "versions": detect_versions(db, user_id),
    }


def list_groups(db: Session, user_id: str, group_type: str | None = None) -> list[SimilarityGroup]:
    stmt = select(SimilarityGroup).where(SimilarityGroup.user_id == user_id)
    if group_type:
        stmt = stmt.where(SimilarityGroup.group_type == group_type)
    return list(db.scalars(stmt.order_by(SimilarityGroup.created_at.desc())).all())
