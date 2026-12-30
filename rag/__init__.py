"""CloudDrive AI RAG layer for the file assistant.

context_builder and citation_validator are implemented (pure logic); the
query_engine (retrieve → generate → cite) is interface-only until an LLM is
configured. The assistant must refuse to answer without evidence.
"""
