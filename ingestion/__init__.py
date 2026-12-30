"""CloudDrive AI ingestion layer: parse bytes → chunks → (optional) embeddings.

Pure and dependency-light; no ORM/FastAPI imports. The backend's ingestion
service persists the resulting `IndexedDocument` into `file_chunks`.
"""
