"""The Nimbus ingest pipeline: extract, transform, embed and load into PostgreSQL."""
from __future__ import annotations

import logging
import time

import numpy as np
import psycopg
from pgvector.psycopg import register_vector

from nimbus_ingest.config import database_url
from nimbus_ingest.embed import embed_passages
from nimbus_ingest.extract import RawDocument, extract_all
from nimbus_ingest.transform import chunk_document, clean_markdown

log = logging.getLogger("nimbus_ingest")


def load_document(conn: psycopg.Connection, doc: RawDocument) -> int:
    """Store one document and its chunks. Returns the number of new chunks (0 if unchanged)."""
    row = conn.execute(
        "SELECT id, content_hash FROM documents WHERE url = %s", (doc.url,)
    ).fetchone()
    if row and row[1] == doc.content_hash:
        log.info("unchanged %s", doc.title)
        return 0

    chunks = chunk_document(doc.title, clean_markdown(doc.text))
    vectors = embed_passages([c.content for c in chunks])

    with conn.transaction():
        document_id = conn.execute(
            """
            INSERT INTO documents (source, url, title, content_hash)
            VALUES (%s, %s, %s, %s)
            ON CONFLICT (url) DO UPDATE
               SET title = EXCLUDED.title,
                   content_hash = EXCLUDED.content_hash,
                   fetched_at = now()
            RETURNING id
            """,
            (doc.source, doc.url, doc.title, doc.content_hash),
        ).fetchone()[0]
        conn.execute("DELETE FROM chunks WHERE document_id = %s", (document_id,))
        with conn.cursor() as cur:
            cur.executemany(
                """
                INSERT INTO chunks (document_id, chunk_index, content, token_count, embedding)
                VALUES (%s, %s, %s, %s, %s)
                """,
                [
                    (document_id, c.index, c.content, c.word_count, np.asarray(v, dtype=np.float32))
                    for c, v in zip(chunks, vectors)
                ],
            )
    log.info("%s %s (%d chunks)", "updated" if row else "new", doc.title, len(chunks))
    return len(chunks)


def run() -> None:
    """Run the whole pipeline once and record the result in ingest_runs."""
    started = time.perf_counter()
    with psycopg.connect(database_url(), autocommit=True) as conn:
        register_vector(conn)
        run_id = conn.execute("INSERT INTO ingest_runs DEFAULT VALUES RETURNING id").fetchone()[0]
        docs_seen = docs_new = chunks_created = 0
        try:
            for doc in extract_all():
                docs_seen += 1
                created = load_document(conn, doc)
                if created:
                    docs_new += 1
                    chunks_created += created
            conn.execute(
                """
                UPDATE ingest_runs
                   SET status = 'succeeded', finished_at = now(),
                       docs_seen = %s, docs_new = %s, chunks_created = %s
                 WHERE id = %s
                """,
                (docs_seen, docs_new, chunks_created, run_id),
            )
        except Exception as exc:
            conn.execute(
                "UPDATE ingest_runs SET status = 'failed', finished_at = now(), error = %s WHERE id = %s",
                (str(exc), run_id),
            )
            raise
    log.info(
        "run %d finished in %.1fs: %d seen, %d new or changed, %d chunks created",
        run_id, time.perf_counter() - started, docs_seen, docs_new, chunks_created,
    )


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    logging.getLogger("httpx").setLevel(logging.WARNING)
    run()