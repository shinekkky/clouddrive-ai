"""RAG query engine contract (interface-only).

A concrete engine retrieves chunks, builds context, calls an LLM, and validates
citations. Round 1 ships the interface + the supporting primitives; the engine
itself is not wired to a model, so the backend surfaces the "not implemented"
status honestly instead of generating an answer.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field

from rag.citation_validator import Citation
from rag.context_builder import RetrievedChunk


@dataclass
class QueryResult:
    answer: str
    citations: list[Citation] = field(default_factory=list)
    refused: bool = False
    note: str | None = None


class QueryEngine(ABC):
    @abstractmethod
    def query(
        self,
        question: str,
        retrieved: list[RetrievedChunk],
        file_ids: list[str] | None = None,
    ) -> QueryResult:
        raise NotImplementedError("RAG query engine is not implemented yet.")
