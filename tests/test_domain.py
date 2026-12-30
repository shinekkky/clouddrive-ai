"""Unit tests for the pure domain packages."""

from __future__ import annotations

from analytics.experiments.experiment import assign_variant
from analytics.metrics.metrics import ctr, p95_latency, rate, zero_result_rate
from evaluation.recommendation.metrics import coverage, diversity
from evaluation.search.metrics import mrr, ndcg_at_k, precision_at_k, recall_at_k
from ingestion.chunking.chunker import chunk_text
from organization.classification.classifier import classify
from organization.duplicate_detection.duplicate_detector import FileRecord, find_duplicates
from rag.citation_validator import Citation, validate_citations
from recommendation.ranking.ranker import RankItem, rank_diverse
from retrieval.fusion.rrf import RankedItem, reciprocal_rank_fusion
from retrieval.keyword.bm25 import BM25Index, Doc
from retrieval.keyword.tokenizer import tokenize


def test_tokenizer_handles_cjk_and_latin():
    tokens = tokenize("搜索引擎 Search")
    assert "搜索引擎" in tokens  # whole run
    assert "搜索" in tokens  # CJK bigram
    assert "search" in tokens  # latin word lowercased


def test_bm25_ranks_relevant_doc_first():
    index = BM25Index()
    index.index(
        [
            Doc(id="a", text="chocolate cake recipe with cocoa"),
            Doc(id="b", text="quarterly financial report"),
            Doc(id="c", text="the chocolate cake is delicious"),
        ]
    )
    hits = index.search("chocolate cake")
    assert hits
    assert hits[0].doc_id in {"a", "c"}
    assert "chocolate" in hits[0].matched_terms


def test_rrf_fuses_lists():
    fused = reciprocal_rank_fusion(
        [
            [RankedItem("a", 1), RankedItem("b", 2)],
            [RankedItem("b", 1), RankedItem("a", 3)],
        ]
    )
    top = fused[0][0]
    assert top in {"a", "b"}


def test_chunker_splits_long_text():
    text = ("段落一的内容。\n\n" + "段落二的内容。" * 400)
    chunks = chunk_text(text, max_chars=200)
    assert len(chunks) > 1
    assert all(c.text for c in chunks)


def test_classify_returns_expected_category():
    c = classify("notes.md", "text/markdown")
    assert c.category == "Documents"
    assert c.source.startswith("rule:")


def test_find_duplicates_groups_by_checksum():
    records = [
        FileRecord(id="1", checksum="abc", size_bytes=10),
        FileRecord(id="2", checksum="abc", size_bytes=10),
        FileRecord(id="3", checksum="xyz", size_bytes=10),
    ]
    groups = find_duplicates(records)
    assert len(groups) == 1
    assert set(groups[0].file_ids) == {"1", "2"}


def test_rank_diverse_spreads_categories():
    items = [
        RankItem("a", 1.0, "doc"),
        RankItem("b", 0.9, "doc"),
        RankItem("c", 0.8, "img"),
        RankItem("d", 0.7, "img"),
    ]
    ranked = rank_diverse(items, limit=4, diversity_weight=0.5)
    # First pick should be highest score; second should prefer a different category.
    assert ranked[0].id == "a"
    assert ranked[1].id in {"c", "d"}


def test_assign_variant_is_deterministic():
    variants = ["control", "treatment"]
    v1 = assign_variant("exp1", "user1", variants)
    v2 = assign_variant("exp1", "user1", variants)
    assert v1 == v2
    assert v1 in variants


def test_citation_validator_keeps_only_real_sources():
    citations = [
        Citation(file_name="f.md", chunk_index=0, snippet="hello"),
        Citation(file_name="f.md", chunk_index=1, snippet="not there"),
    ]
    sources = {("f.md", 0): "hello world"}
    valid = validate_citations(citations, sources)
    assert len(valid) == 1
    assert valid[0].snippet == "hello"


def test_metrics_helpers():
    assert rate(1, 2) == 0.5
    assert rate(1, 0) is None
    assert ctr(2, 10) == 0.2
    assert zero_result_rate(3, 10) == 0.3
    assert p95_latency(list(range(20))) is not None


def test_ranking_quality_metrics():
    assert mrr([["a", "b"]], [{"b"}]) == 0.5
    assert ndcg_at_k(["b", "c"], {"b", "c"}, 2) == 1.0  # perfect ranking
    assert ndcg_at_k(["a", "b"], {"b", "c"}, 2) < 1.0
    assert recall_at_k(["a", "b"], {"b", "c"}, 2) == 0.5
    assert precision_at_k(["a", "b"], {"b"}, 2) == 0.5


def test_recommendation_metrics():
    assert coverage(["a", "b", "x"], {"a", "b", "c", "d"}) == 0.5
    assert diversity(["a", "b"], {"a": "doc", "b": "img"}) == 1.0
