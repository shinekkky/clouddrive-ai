"""Parser base types.

A parser converts raw bytes into a `ParsedDocument` whose `sections` preserve
*where* text came from (page / sheet / slide / plain text). Chunks later inherit
this source position so search results can point back to the original location.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field


@dataclass
class SourceSection:
    source: str          # e.g. "page", "sheet", "slide", "text"
    position: int        # 1-based page / sheet / slide number
    text: str


@dataclass
class ParsedDocument:
    sections: list[SourceSection]
    title: str | None = None
    metadata: dict = field(default_factory=dict)
    parser: str = ""  # parser name + version, e.g. "pdf-parser:1"


class Parser(ABC):
    """Extracts structured text from a raw byte payload."""

    #: parser identifier used to record `parser_version`
    name: str = "base"
    version: str = "1"

    @abstractmethod
    def can_parse(self, mime_type: str, filename: str) -> bool: ...

    @abstractmethod
    def parse(self, data: bytes, filename: str) -> ParsedDocument: ...
