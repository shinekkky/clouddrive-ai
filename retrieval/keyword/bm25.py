"""A small, correct, dependency-free BM25 implementation.

Scores documents against a query using Okapi BM25 with standard defaults
(k1=1.5, b=0.75). Intended for keyword search over file metadata and indexed
text chunks; the backend's SearchService feeds it documents and maps doc ids
back to files.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Iterable

from retrieval.keyword.tokenizer import tokenize


@dataclass
class Doc:
    id: str
    text: str


@dataclass
class Hit:
    doc_id: str
    score: float
    matched_terms: list[str] = field(default_factory=list)


class BM25Index:
    def __init__(self, k1: float = 1.5, b: float = 0.75):
        self.k1 = k1
        self.b = b
        self._docs: dict[str, Doc] = {}
        self._doc_tokens: dict[str, list[str]] = {}
        self._doc_len: dict[str, int] = {}
        self._df: dict[str, int] = {}
        self._tf: dict[str, dict[str, int]] = {}
        self._avgdl: float = 0.0

    @property
    def doc_count(self) -> int:
        return len(self._docs)

    def index(self, docs: Iterable[Doc]) -> None:
        for doc in docs:
            tokens = tokenize(doc.text)
            self._docs[doc.id] = doc
            self._doc_tokens[doc.id] = tokens
            self._doc_len[doc.id] = len(tokens)
            tf: dict[str, int] = {}
            for t in tokens:
                tf[t] = tf.get(t, 0) + 1
            self._tf[doc.id] = tf
            for term in tf:
                self._df[term] = self._df.get(term, 0) + 1
        lengths = [v for v in self._doc_len.values()]
        self._avgdl = sum(lengths) / len(lengths) if lengths else 0.0

    def _idf(self, term: str) -> float:
        df = self._df.get(term, 0)
        n = self.doc_count
        # idf = ln(1 + (N - df + 0.5) / (df + 0.5))
        return math.log(1.0 + (n - df + 0.5) / (df + 0.5))

    def search(self, query: str, top_k: int = 20) -> list[Hit]:
        if self.doc_count == 0:
            return []
        qterms = tokenize(query)
        if not qterms:
            return []

        scores: dict[str, float] = {}
        matched: dict[str, set[str]] = {}
        for term in qterms:
            idf = self._idf(term)
            if idf == 0.0:
                continue
            for doc_id, tf in self._tf.items():
                if term not in tf:
                    continue
                dl = self._doc_len[doc_id]
                denom = tf[term] + self.k1 * (1 - self.b + self.b * dl / max(self._avgdl, 1e-9))
                scores[doc_id] = scores.get(doc_id, 0.0) + idf * tf[term] * (self.k1 + 1) / denom
                matched.setdefault(doc_id, set()).add(term)

        ranked = sorted(scores.items(), key=lambda kv: kv[1], reverse=True)[:top_k]
        return [Hit(doc_id=d, score=s, matched_terms=sorted(matched[d])) for d, s in ranked]
