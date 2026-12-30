"""RAG evaluation metrics.

citation_accuracy is implementable without a model (validate citations against
source). faithfulness requires an LLM judge — interface-only.
"""

from __future__ import annotations

from rag.citation_validator import Citation, validate_citations


def citation_accuracy(citations: list[Citation], sources: dict[tuple[str, int], str]) -> float:
    if not citations:
        return 0.0
    return len(validate_citations(citations, sources)) / len(citations)


def answer_faithfulness(answer: str, citations: list[Citation]) -> float:
    """Needs an LLM judge to verify every claim is grounded. Interface-only."""
    raise NotImplementedError(
        "Faithfulness requires an LLM judge; not implemented yet."
    )
