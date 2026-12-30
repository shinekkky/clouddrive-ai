"""Plain-text parser (txt / md / code / json / csv / log …).

Text has no page structure, so the whole document is one `text` section.
"""

from __future__ import annotations

from ingestion.parsers.base import ParsedDocument, Parser, SourceSection

_TEXT_EXTENSIONS = {
    ".txt", ".md", ".markdown", ".json", ".csv", ".tsv", ".log",
    ".py", ".js", ".ts", ".tsx", ".jsx", ".java", ".go", ".rs",
    ".c", ".cpp", ".h", ".html", ".css", ".xml", ".yaml", ".yml",
    ".toml", ".ini", ".conf", ".sh",
}


class TextParser(Parser):
    name = "text-parser"
    version = "1"

    def can_parse(self, mime_type: str, filename: str) -> bool:
        if mime_type.startswith("text/"):
            return True
        return any(filename.lower().endswith(ext) for ext in _TEXT_EXTENSIONS)

    def parse(self, data: bytes, filename: str) -> ParsedDocument:
        text = _decode(data)
        return ParsedDocument(
            sections=[SourceSection(source="text", position=1, text=text)],
            title=filename,
            metadata={"parser": self.name, "encoding": "utf-8"},
            parser=f"{self.name}:{self.version}",
        )


def _decode(data: bytes) -> str:
    for enc in ("utf-8", "utf-16", "gb18030", "latin-1"):
        try:
            return data.decode(enc)
        except UnicodeDecodeError:
            continue
    return data.decode("utf-8", errors="replace")
