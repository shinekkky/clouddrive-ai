"""Parser registry: resolves (mime_type, filename) to a parser, if any."""

from __future__ import annotations

from ingestion.parsers.base import Parser
from ingestion.parsers.docx_parser import DocxParser
from ingestion.parsers.pdf_parser import PdfParser
from ingestion.parsers.pptx_parser import PptxParser
from ingestion.parsers.text_parser import TextParser
from ingestion.parsers.xlsx_parser import XlsxParser

_PARSERS: list[Parser] = [
    PdfParser(),
    DocxParser(),
    XlsxParser(),
    PptxParser(),
    TextParser(),
]


def get_parser(mime_type: str, filename: str) -> Parser | None:
    for parser in _PARSERS:
        if parser.can_parse(mime_type, filename):
            return parser
    return None


def supported_types() -> list[str]:
    return [p.name for p in _PARSERS]
