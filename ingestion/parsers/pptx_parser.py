"""PPTX parser using python-pptx (one section per slide)."""

from __future__ import annotations

import io

from pptx import Presentation

from ingestion.parsers.base import ParsedDocument, Parser, SourceSection


class PptxParser(Parser):
    name = "pptx-parser"
    version = "1"

    def can_parse(self, mime_type: str, filename: str) -> bool:
        return (
            mime_type
            == "application/vnd.openxmlformats-officedocument.presentationml.presentation"
            or filename.lower().endswith(".pptx")
        )

    def parse(self, data: bytes, filename: str) -> ParsedDocument:
        prs = Presentation(io.BytesIO(data))
        sections: list[SourceSection] = []
        for idx, slide in enumerate(prs.slides, start=1):
            parts: list[str] = []
            for shape in slide.shapes:
                if shape.has_text_frame:
                    for para in shape.text_frame.paragraphs:
                        text = "".join(run.text for run in para.runs).strip()
                        if text:
                            parts.append(text)
                if shape.has_table:
                    for row in shape.table.rows:
                        cells = [c.text.strip() for c in row.cells if c.text.strip()]
                        if cells:
                            parts.append(" | ".join(cells))
            if parts:
                sections.append(SourceSection(source="slide", position=idx, text="\n".join(parts)))

        return ParsedDocument(
            sections=sections,
            title=filename,
            metadata={"slide_count": len(prs.slides._sldIdLst)},
            parser=f"{self.name}:{self.version}",
        )
