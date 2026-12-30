"""Semantic search over the chunks stored in PostgreSQL."""
from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path

import numpy as np
import psycopg
from fastembed import TextEmbedding
from pgvector.psycopg import register_vector

from nimbus_api.config import database_url

MODEL_NAME = os.getenv("EMBEDDING_MODEL", "BAAI/bge-small-en-v1.5")
CACHE_DIR = os.getenv("FASTEMBED_CACHE_PATH", str(Path.home() / ".cache" / "fastembed"))

SEARCH_SQL = """
SELECT d.title,
       d.url,
       c.chunk_index,
       1 - (c.embedding <=> %(q)s) AS similarity,
       c.content
  FROM chunks c
  JOIN documents d ON d.id = c.document_id
 ORDER BY c.embedding <=> %(q)s
 LIMIT %(k)s
"""


@lru_cache(maxsize=1)
def get_model() -> TextEmbedding:
    """Load the embedding model once and reuse it for every request."""
    return TextEmbedding(model_name=MODEL_NAME, cache_dir=CACHE_DIR)


def search_chunks(question: str, k: int = 5) -> list[dict]:
    """Return the k chunks closest in meaning to the question."""
    vector = np.asarray(next(iter(get_model().query_embed(question))), dtype=np.float32)
    with psycopg.connect(database_url(), connect_timeout=5) as conn:
        register_vector(conn)
        rows = conn.execute(SEARCH_SQL, {"q": vector, "k": k}).fetchall()
    return [
        {
            "title": title,
            "url": url,
            "chunk_index": index,
            "similarity": round(float(similarity), 4),
            "content": content,
        }
        for title, url, index, similarity, content in rows
    ]
