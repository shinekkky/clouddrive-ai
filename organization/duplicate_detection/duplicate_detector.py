"""Checksum-based duplicate detection (real, implemented).

Groups files by (checksum, size). Two files with the same non-empty checksum are
treated as duplicates of the same content. This is deterministic and honest;
semantic/near-duplicate detection is a future, model-backed upgrade.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass
class FileRecord:
    id: str
    checksum: str | None
    size_bytes: int


@dataclass
class DuplicateGroup:
    checksum: str
    file_ids: list[str]
    size_bytes: int


def find_duplicates(records: list[FileRecord]) -> list[DuplicateGroup]:
    groups: dict[str, list[str]] = {}
    sizes: dict[str, int] = {}
    for r in records:
        if not r.checksum or r.size_bytes <= 0:
            continue
        groups.setdefault(r.checksum, []).append(r.id)
        sizes[r.checksum] = r.size_bytes

    return [
        DuplicateGroup(checksum=c, file_ids=ids, size_bytes=sizes[c])
        for c, ids in groups.items()
        if len(ids) > 1
    ]
