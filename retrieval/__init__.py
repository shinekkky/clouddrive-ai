"""CloudDrive AI retrieval layer.

Round 2 status:
    keyword.BM25        IMPLEMENTED
    fusion.RRF          IMPLEMENTED
    fusion.weighted     IMPLEMENTED
    vector.*            IMPLEMENTED (BGE embeddings + cosine)
    hybrid.*            IMPLEMENTED (orchestration over bm25 + vector)
    reranking.*         IMPLEMENTED (cross-encoder with fallback)
    pipeline.retrieve   IMPLEMENTED (single code path for search + benchmark)
"""
