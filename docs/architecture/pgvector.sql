-- CloudDrive AI — pgvector migration (production path)
--
-- Round 2 default stores vectors as JSON in file_chunks.embedding (SQLite-safe).
-- For PostgreSQL, run this migration and set EMBEDDING_DIM to match your model
-- (BAAI/bge-small-zh-v1.5 → 512), then swap in the PgVectorStore implementation.
--
--   CREATE EXTENSION IF NOT EXISTS vector;

ALTER TABLE file_chunks
    ADD COLUMN IF NOT EXISTS embedding_vec vector(512);

-- Backfill from the JSON column (one-off; adjust cast if your JSON format differs).
-- UPDATE file_chunks
--    SET embedding_vec = (
--      SELECT array_to_vector(ARRAY(SELECT jsonb_array_elements_text(embedding::jsonb)::real))
--    )
--  WHERE embedding IS NOT NULL;

CREATE INDEX IF NOT EXISTS ix_file_chunks_embedding
    ON file_chunks USING hnsw (embedding_vec vector_cosine_ops);
