"""PDF parser using pypdfium2 (real text extraction, page-preserving)."""

from __future__ import annotations

import os
import tempfile

import pypdfium2 as pdfium

from ingestion.parsers.base import ParsedDocument, Parser, SourceSection


class PdfParser(Parser):
    name = "pdf-parser"
    version = "1"

    def can_parse(self, mime_type: str, filename: str) -> bool:
        return mime_type == "application/pdf" or filename.lower().endswith(".pdf")

    def parse(self, data: bytes, filename: str) -> ParsedDocument:
        # pypdfium2 accepts a path; write bytes to a temp file for reliable open.
        with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as tmp:
            tmp.write(data)
            tmp_path = tmp.name

        sections: list[SourceSection] = []
        metadata: dict = {}
        try:
            pdf = pdfium.PdfDocument(tmp_path)
            for i in range(len(pdf)):
                page = pdf[i]
                textpage = page.get_textpage()
                text = textpage.get_text_range()
                textpage.close()
                if text.strip():
                    sections.append(SourceSection(source="page", position=i + 1, text=text))
            # Best-effort title from the first page's first line.
            title = filename
            if sections:
                first_line = sections[0].text.strip().splitlines()
                if first_line:
                    title = first_line[0].strip()[:200] or filename
            metadata = {"page_count": len(pdf)}
            pdf.close()
        finally:
            try:
                os.unlink(tmp_path)
            except OSError:
                pass

        return ParsedDocument(
            sections=sections,
            title=title,
            metadata=metadata,
            parser=f"{self.name}:{self.version}",
        )
