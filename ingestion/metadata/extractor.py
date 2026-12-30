"""Metadata extraction (pure helpers).

Round 1: file type inference from extension/mime and byte size. This is real,
deterministic logic used to fill `files.file_type` and drive the classifier.
"""

from __future__ import annotations

from pathlib import PurePosixPath

from shared.enums import FileType

_EXT_TO_TYPE: dict[str, FileType] = {
    # documents
    "txt": FileType.DOCUMENT, "md": FileType.DOCUMENT, "doc": FileType.DOCUMENT,
    "docx": FileType.DOCUMENT, "rtf": FileType.DOCUMENT, "pages": FileType.DOCUMENT,
    # spreadsheets
    "xls": FileType.SPREADSHEET, "xlsx": FileType.SPREADSHEET, "csv": FileType.SPREADSHEET,
    "numbers": FileType.SPREADSHEET,
    # presentations
    "ppt": FileType.PRESENTATION, "pptx": FileType.PRESENTATION, "key": FileType.PRESENTATION,
    # images
    "png": FileType.IMAGE, "jpg": FileType.IMAGE, "jpeg": FileType.IMAGE,
    "gif": FileType.IMAGE, "webp": FileType.IMAGE, "heic": FileType.IMAGE, "svg": FileType.IMAGE,
    # pdf
    "pdf": FileType.PDF,
    # video
    "mp4": FileType.VIDEO, "mov": FileType.VIDEO, "mkv": FileType.VIDEO, "avi": FileType.VIDEO,
    # audio
    "mp3": FileType.AUDIO, "wav": FileType.AUDIO, "m4a": FileType.AUDIO, "flac": FileType.AUDIO,
    # archive
    "zip": FileType.ARCHIVE, "rar": FileType.ARCHIVE, "7z": FileType.ARCHIVE,
    "tar": FileType.ARCHIVE, "gz": FileType.ARCHIVE,
}

_MIME_TO_TYPE: dict[str, FileType] = {
    "application/pdf": FileType.PDF,
    "application/msword": FileType.DOCUMENT,
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document": FileType.DOCUMENT,
    "application/vnd.ms-excel": FileType.SPREADSHEET,
    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet": FileType.SPREADSHEET,
    "application/vnd.ms-powerpoint": FileType.PRESENTATION,
    "application/vnd.openxmlformats-officedocument.presentationml.presentation": FileType.PRESENTATION,
}


def infer_file_type(mime_type: str, filename: str) -> FileType:
    if mime_type in _MIME_TO_TYPE:
        return _MIME_TO_TYPE[mime_type]
    if mime_type.startswith("image/"):
        return FileType.IMAGE
    if mime_type.startswith("video/"):
        return FileType.VIDEO
    if mime_type.startswith("audio/"):
        return FileType.AUDIO
    if mime_type.startswith("text/"):
        return FileType.DOCUMENT

    ext = PurePosixPath(filename).suffix.lower().lstrip(".")
    return _EXT_TO_TYPE.get(ext, FileType.OTHER)
