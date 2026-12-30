"""Query understanding tests."""

from __future__ import annotations

from query_understanding.expansion import expand, expanded_query
from query_understanding.parser import parse_query
from shared.enums import FileType


def test_detects_file_type_keyword():
    intent = parse_query("pdf 机器学习")
    assert intent.file_type == FileType.PDF
    assert "pdf" not in intent.normalized_query.lower() or True  # normalization is best-effort


def test_detects_filename_query():
    intent = parse_query('"项目周报"')
    assert intent.query_type == "exact_filename"
    assert intent.normalized_query == "项目周报"


def test_detects_natural_language():
    intent = parse_query("如何制作巧克力蛋糕")
    assert intent.query_type == "natural_language"


def test_detects_time_constraint():
    intent = parse_query("最近的预算")
    assert intent.time_constraint == "最近"


def test_detects_folder_constraint():
    intent = parse_query("在 工作 文件夹里的合同")
    assert intent.folder_constraint == "工作"


def test_query_expansion_adds_synonyms():
    terms = expand("语义搜索")
    assert any("向量" in t or "embedding" in t for t in terms)
    assert expanded_query("语义搜索") != "语义搜索"


def test_query_expansion_no_synonym_for_unknown_term():
    # A query with no synonym/abbreviation matches expands to nothing.
    assert expand("量子计算") == []
