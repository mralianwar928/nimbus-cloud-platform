"""Search the loaded chunks by meaning: python -m nimbus_ingest.search "your question"."""
from __future__ import annotations

import sys

import numpy as np
import psycopg
from pgvector.psycopg import register_vector

from nimbus_ingest.config import database_url
from nimbus_ingest.embed import embed_query

SEARCH_SQL = """
SELECT d.title,
       c.chunk_index,
       1 - (c.embedding <=> %(q)s) AS similarity,
       left(c.content, 160) AS preview
  FROM chunks c
  JOIN documents d ON d.id = c.document_id
 ORDER BY c.embedding <=> %(q)s
 LIMIT %(k)s
"""


def search(question: str, k: int = 5) -> list[tuple]:
    """Return the k chunks whose meaning is closest to the question."""
    q = np.asarray(embed_query(question), dtype=np.float32)
    with psycopg.connect(database_url()) as conn:
        register_vector(conn)
        return conn.execute(SEARCH_SQL, {"q": q, "k": k}).fetchall()


if __name__ == "__main__":
    question = " ".join(sys.argv[1:]) or "How do I roll back a Deployment?"
    print(f"Question: {question}\n")
    for title, index, similarity, preview in search(question):
        print(f"{similarity:.3f}  {title} #{index}")
        print(f"       {preview.replace(chr(10), ' ')}\n")