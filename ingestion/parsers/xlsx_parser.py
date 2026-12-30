"""XLSX parser using openpyxl (one section per worksheet)."""

from __future__ import annotations

import io

import openpyxl

from ingestion.parsers.base import ParsedDocument, Parser, SourceSection


class XlsxParser(Parser):
    name = "xlsx-parser"
    version = "1"

    def can_parse(self, mime_type: str, filename: str) -> bool:
        return (
            mime_type
            == "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
            or filename.lower().endswith(".xlsx")
        )

    def parse(self, data: bytes, filename: str) -> ParsedDocument:
        wb = openpyxl.load_workbook(io.BytesIO(data), read_only=True, data_only=True)
        sections: list[SourceSection] = []
        for idx, ws in enumerate(wb.worksheets, start=1):
            rows: list[str] = []
            for row in ws.iter_rows(values_only=True):
                cells = [str(c).strip() for c in row if c is not None and str(c).strip()]
                if cells:
                    rows.append(" | ".join(cells))
            if rows:
                sections.append(SourceSection(source="sheet", position=idx, text="\n".join(rows)))
        wb.close()

        return ParsedDocument(
            sections=sections,
            title=filename,
            metadata={"sheet_count": len(wb.sheetnames)},
            parser=f"{self.name}:{self.version}",
        )
