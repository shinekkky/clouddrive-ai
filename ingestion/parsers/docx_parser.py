"""DOCX parser using python-docx (paragraphs + tables)."""

from __future__ import annotations

import io

from docx import Document

from ingestion.parsers.base import ParsedDocument, Parser, SourceSection


class DocxParser(Parser):
    name = "docx-parser"
    version = "1"

    def can_parse(self, mime_type: str, filename: str) -> bool:
        return (
            mime_type
            == "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
            or filename.lower().endswith(".docx")
        )

    def parse(self, data: bytes, filename: str) -> ParsedDocument:
        doc = Document(io.BytesIO(data))
        parts: list[str] = []
        for para in doc.paragraphs:
            text = para.text.strip()
            if text:
                parts.append(text)
        for table in doc.tables:
            for row in table.rows:
                cells = [c.text.strip() for c in row.cells if c.text.strip()]
                if cells:
                    parts.append(" | ".join(cells))

        title = filename
        if doc.paragraphs and doc.paragraphs[0].text.strip():
            title = doc.paragraphs[0].text.strip()[:200]

        metadata: dict = {}
        core = doc.core_properties
        if core:
            metadata["author"] = core.author or ""
            metadata["title"] = core.title or ""

        return ParsedDocument(
            sections=[SourceSection(source="document", position=1, text="\n\n".join(parts))],
            title=title,
            metadata=metadata,
            parser=f"{self.name}:{self.version}",
        )
