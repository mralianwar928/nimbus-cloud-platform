-- 001_init.sql: initial Nimbus schema
BEGIN;

CREATE EXTENSION IF NOT EXISTS vector;

-- One row per source document
CREATE TABLE IF NOT EXISTS documents (
    id            BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    source        TEXT        NOT NULL,
    url           TEXT        NOT NULL UNIQUE,
    title         TEXT,
    content_hash  TEXT        NOT NULL,
    fetched_at    TIMESTAMPTZ NOT NULL DEFAULT now(),
    created_at    TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- One row per chunk of a document, with its embedding
CREATE TABLE IF NOT EXISTS chunks (
    id            BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    document_id   BIGINT      NOT NULL REFERENCES documents(id) ON DELETE CASCADE,
    chunk_index   INTEGER     NOT NULL,
    content       TEXT        NOT NULL,
    token_count   INTEGER,
    embedding     vector(384) NOT NULL,
    created_at    TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (document_id, chunk_index)
);

-- Fast similarity search on embeddings (cosine distance)
CREATE INDEX IF NOT EXISTS chunks_embedding_hnsw
    ON chunks USING hnsw (embedding vector_cosine_ops);

-- One row per run of the ingest job
CREATE TABLE IF NOT EXISTS ingest_runs (
    id              BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    started_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
    finished_at     TIMESTAMPTZ,
    status          TEXT        NOT NULL DEFAULT 'running'
                    CHECK (status IN ('running', 'succeeded', 'failed')),
    docs_seen       INTEGER     NOT NULL DEFAULT 0,
    docs_new        INTEGER     NOT NULL DEFAULT 0,
    chunks_created  INTEGER     NOT NULL DEFAULT 0,
    error           TEXT
);

-- One row per question asked through the API
CREATE TABLE IF NOT EXISTS query_log (
    id            BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    question      TEXT        NOT NULL,
    answer        TEXT,
    model         TEXT,
    top_k         INTEGER,
    retrieval_ms  INTEGER,
    llm_ms        INTEGER,
    total_ms      INTEGER,
    created_at    TIMESTAMPTZ NOT NULL DEFAULT now()
);

COMMIT;
