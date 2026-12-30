"""Parser + chunking tests (real file formats, no model required)."""

from __future__ import annotations

from benchmark import corpus
from ingestion.chunking.chunker import ChunkConfig, chunk_sections
from ingestion.parsers.base import SourceSection
from ingestion.parsers.registry import get_parser


def _parse(filename: str):
    spec = next(d for d in corpus.DOCUMENTS if d["filename"] == filename)
    data = corpus.render_bytes(spec)
    parser = get_parser(spec["format"] == "pdf" and "application/pdf" or _mime(spec), filename)
    assert parser is not None, f"no parser for {filename}"
    return parser.parse(data, filename), data


def _mime(spec: dict) -> str:
    return corpus._MIME[spec["format"]]


def test_txt_parses():
    parsed, _ = _parse("巧克力蛋糕食谱.txt")
    assert any("Chocolate" in s.text for s in parsed.sections)


def test_md_parses():
    parsed, _ = _parse("搜索策略设计.md")
    assert any("BM25" in s.text for s in parsed.sections)


def test_pdf_parses_pages():
    parsed, _ = _parse("机器学习入门指南.pdf")
    assert len(parsed.sections) >= 3
    assert all(s.source == "page" for s in parsed.sections)
    assert any("监督学习" in s.text for s in parsed.sections)


def test_docx_parses_paragraphs():
    parsed, _ = _parse("向量检索与Embedding技术.docx")
    assert any("pgvector" in s.text for s in parsed.sections)


def test_xlsx_parses_sheets():
    parsed, _ = _parse("2026年度预算.xlsx")
    assert any(s.source == "sheet" for s in parsed.sections)
    assert any("研发" in s.text for s in parsed.sections)


def test_pptx_parses_slides():
    parsed, _ = _parse("季度业务汇报.pptx")
    assert any(s.source == "slide" for s in parsed.sections)
    assert any("营收" in s.text for s in parsed.sections)


def test_fixed_chunking_respects_size():
    text = "机器学习" * 300  # 1200 chars
    chunks = chunk_sections(
        [SourceSection("page", 1, text)],
        ChunkConfig(strategy="fixed", chunk_size=200, overlap=0),
    )
    assert len(chunks) >= 5
    assert all(c.chunking_strategy == "fixed" for c in chunks)
    assert all(c.source == "page" for c in chunks)


def test_paragraph_chunking_preserves_structure():
    text = "\n\n".join([f"段落{i}的内容。" for i in range(10)])
    chunks = chunk_sections(
        [SourceSection("text", 1, text)],
        ChunkConfig(strategy="paragraph", chunk_size=100, overlap=0),
    )
    assert chunks
    assert all(c.chunking_strategy == "paragraph" for c in chunks)
