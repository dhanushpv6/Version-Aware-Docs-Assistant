CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE IF NOT EXISTS doc_chunks (
    id            BIGSERIAL PRIMARY KEY,
    product       TEXT NOT NULL,
    version       TEXT NOT NULL,
    document_url  TEXT NOT NULL,
    section_title TEXT NOT NULL DEFAULT '',
    chunk_index   INTEGER NOT NULL,
    content       TEXT NOT NULL,
    content_hash  CHAR(64) NOT NULL,
    licence       TEXT NOT NULL,
    retrieved_on  DATE,
    embedding     VECTOR(384),
    content_tsv   TSVECTOR GENERATED ALWAYS AS (to_tsvector('english', content)) STORED,
    UNIQUE (product, version, content_hash)
);

CREATE INDEX IF NOT EXISTS doc_chunks_version_idx ON doc_chunks (product, version);
CREATE INDEX IF NOT EXISTS doc_chunks_tsv_idx ON doc_chunks USING GIN (content_tsv);
CREATE INDEX IF NOT EXISTS doc_chunks_embedding_idx
    ON doc_chunks USING hnsw (embedding vector_cosine_ops);
