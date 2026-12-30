"""Reproducible search benchmark.

Usage (from repo root, venv activated):
    python -m benchmark.run --strategy all --output benchmark/reports/latest.md

Builds the corpus → real parse → real chunk → real BGE embedding, then evaluates
each strategy against the hand-annotated dataset and writes a markdown + JSON
report. Offline results are clearly separated from online user-behavior data.
"""

from __future__ import annotations

import argparse
import json
import time
from datetime import datetime, timezone

from benchmark import corpus, dataset
from benchmark.metrics import (
    mrr,
    ndcg_at_k,
    p95,
    precision_at_k,
    recall_at_k,
    zero_result_rate,
)
from embedding.registry import create_provider
from ingestion.chunking.chunker import ChunkConfig, chunk_sections
from ingestion.metadata.extractor import infer_file_type
from ingestion.parsers.registry import get_parser
from query_understanding.parser import parse_query
from retrieval.pipeline import SearchChunk, SearchDoc, retrieve
from retrieval.reranking.reranker import CrossEncoderReranker

STRATEGIES = ["bm25", "vector", "hybrid", "rrf", "reranker"]


def build_docs(embed):
    docs: list[tuple[str, SearchDoc]] = []
    for doc in corpus.iter_documents():
        parser = get_parser(doc.mime_type, doc.filename)
        if parser is None:
            continue
        parsed = parser.parse(doc.data, doc.filename)
        chunks = chunk_sections(parsed.sections, ChunkConfig())
        texts = [c.text for c in chunks]
        vectors = embed.embed(texts) if texts else []
        search_chunks = [
            SearchChunk(
                chunk_index=c.index,
                text=c.text,
                embedding=vectors[i] if i < len(vectors) else None,
                source=c.source,
                source_position=c.source_position,
            )
            for i, c in enumerate(chunks)
        ]
        ft = infer_file_type(doc.mime_type, doc.filename)
        docs.append((ft, SearchDoc(file_id=doc.filename, name=doc.filename, chunks=search_chunks)))
    return docs


def _evaluate(queries, docs, embed, reranker, strategy: str) -> dict:
    metrics = {
        "recall@5": [], "recall@10": [], "precision@10": [], "mrr": [],
        "ndcg@5": [], "ndcg@10": [], "latency_ms": [],
    }
    zero_result = 0
    failed_queries: list[str] = []

    for q in queries:
        intent = parse_query(q.query)
        filtered = docs
        if intent.file_type:
            filtered = [(ft, d) for ft, d in docs if ft == intent.file_type]
        if not filtered:
            filtered = docs  # fall back: no doc of that type → still evaluate (will be zero-result)
        search_docs = [d for _, d in filtered]

        t0 = time.perf_counter()
        result = retrieve(
            q.query, search_docs, strategy,
            embed=embed,
            reranker=reranker if strategy == "reranker" else None,
        )
        latency = (time.perf_counter() - t0) * 1000

        ranked = [h.file_id for h in result.hits]
        metrics["recall@5"].append(recall_at_k(ranked, q.rel, 5))
        metrics["recall@10"].append(recall_at_k(ranked, q.rel, 10))
        metrics["precision@10"].append(precision_at_k(ranked, q.rel, 10))
        metrics["mrr"].append(mrr(ranked, q.rel))
        metrics["ndcg@5"].append(ndcg_at_k(ranked, q.rel, 5))
        metrics["ndcg@10"].append(ndcg_at_k(ranked, q.rel, 10))
        metrics["latency_ms"].append(latency)

        if not ranked:
            zero_result += 1
        if recall_at_k(ranked, q.rel, 5) == 0.0 and q.rel:
            failed_queries.append(q.query)

    agg = {
        "recall@5": round(sum(metrics["recall@5"]) / len(metrics["recall@5"]), 4),
        "recall@10": round(sum(metrics["recall@10"]) / len(metrics["recall@10"]), 4),
        "precision@10": round(sum(metrics["precision@10"]) / len(metrics["precision@10"]), 4),
        "mrr": round(sum(metrics["mrr"]) / len(metrics["mrr"]), 4),
        "ndcg@5": round(sum(metrics["ndcg@5"]) / len(metrics["ndcg@5"]), 4),
        "ndcg@10": round(sum(metrics["ndcg@10"]) / len(metrics["ndcg@10"]), 4),
        "zero_result_rate": round(zero_result_rate(zero_result, len(queries)), 4),
        "avg_latency_ms": round(sum(metrics["latency_ms"]) / len(metrics["latency_ms"]), 1),
        "p95_latency_ms": round(p95(metrics["latency_ms"]), 1),
        "failed_queries": failed_queries,
    }
    return agg


def run(strategies: list[str], output: str | None) -> dict:
    embed = create_provider()
    reranker = CrossEncoderReranker() if "reranker" in strategies else None
    docs = build_docs(embed)
    queries = dataset.iter_queries()

    report: dict = {
        "dataset_version": dataset.DATASET_VERSION,
        "dataset_size": len(queries),
        "corpus_size": len(docs),
        "embedding_model": embed.name,
        "reranker_model": reranker.model_name if reranker else None,
        "executed_at": datetime.now(timezone.utc).isoformat(),
        "strategies": {},
    }

    for strategy in strategies:
        report["strategies"][strategy] = _evaluate(queries, docs, embed, reranker, strategy)

    if output:
        write_report(report, output)
    else:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    return report


def write_report(report: dict, path: str) -> None:
    lines = [
        "# 搜索 Benchmark 报告",
        "",
        f"- 数据集版本：{report['dataset_version']}",
        f"- 查询数：{report['dataset_size']} · 语料文档数：{report['corpus_size']}",
        f"- Embedding 模型：`{report['embedding_model']}`",
        f"- Reranker 模型：`{report['reranker_model'] or '—'}`",
        f"- 执行时间：{report['executed_at']}",
        "",
        "## 各策略实测指标",
        "",
        "| 策略 | Recall@5 | Recall@10 | Precision@10 | MRR | NDCG@5 | NDCG@10 | 零结果率 | 平均耗时 | P95耗时 |",
        "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |",
    ]
    for s, m in report["strategies"].items():
        lines.append(
            f"| {s} | {m['recall@5']} | {m['recall@10']} | {m['precision@10']} | {m['mrr']} | "
            f"{m['ndcg@5']} | {m['ndcg@10']} | {m['zero_result_rate']} | {m['avg_latency_ms']}ms | {m['p95_latency_ms']}ms |"
        )

    lines += ["", "## 典型失败查询（Recall@5 = 0）", ""]
    for s, m in report["strategies"].items():
        lines.append(f"### {s}")
        lines.append(", ".join(f"`{q}`" for q in m["failed_queries"][:10]) or "（无）")
        lines.append("")

    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    with open(path.replace(".md", ".json"), "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
    print(f"report written to {path}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--strategy", default="all", help="comma-separated: bm25,vector,hybrid,rrf,reranker, or 'all'")
    ap.add_argument("--output", default=None, help="markdown report path")
    args = ap.parse_args()

    strategies = STRATEGIES if args.strategy == "all" else [s.strip() for s in args.strategy.split(",")]
    run(strategies, args.output)
