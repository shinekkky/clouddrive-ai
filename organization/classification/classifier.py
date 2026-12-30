"""Rule-based file classifier (real baseline).

Maps a file's type to a suggested category (folder name). Deterministic and
explainable — the honest baseline that a model-based classifier will later
replace (same contract, higher accuracy).
"""

from __future__ import annotations

from dataclasses import dataclass

from ingestion.metadata.extractor import infer_file_type
from shared.enums import FileType

_CATEGORY_LABELS: dict[FileType, str] = {
    FileType.DOCUMENT: "Documents",
    FileType.SPREADSHEET: "Spreadsheets",
    FileType.PRESENTATION: "Presentations",
    FileType.IMAGE: "Images",
    FileType.PDF: "PDFs",
    FileType.VIDEO: "Videos",
    FileType.AUDIO: "Audio",
    FileType.ARCHIVE: "Archives",
    FileType.OTHER: "Others",
}


@dataclass
class Classification:
    category: str
    confidence: float
    source: str  # e.g. "rule:mime", "rule:extension"


def classify(filename: str, mime_type: str) -> Classification:
    ft = infer_file_type(mime_type, filename)
    # MIME-derived classification is more trustworthy than extension-only.
    if mime_type and not mime_type.startswith("application/octet-stream"):
        confidence, source = 0.9, "rule:mime"
    else:
        confidence, source = 0.7, "rule:extension"
    return Classification(category=_CATEGORY_LABELS[ft], confidence=confidence, source=source)
