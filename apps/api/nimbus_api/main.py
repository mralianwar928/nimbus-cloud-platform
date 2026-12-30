import logging

import psycopg
from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from nimbus_api.config import database_url
from nimbus_api.search import search_chunks

log = logging.getLogger("nimbus_api")

app = FastAPI(
    title="Nimbus API",
    description="Cloud-native RAG platform: semantic search and answers over Kubernetes docs.",
    version="0.1.0",
)


class SearchResult(BaseModel):
    title: str
    url: str
    chunk_index: int
    similarity: float
    content: str


class SearchResponse(BaseModel):
    query: str
    count: int
    results: list[SearchResult]


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}


@app.get("/ready")
def ready():
    try:
        with psycopg.connect(database_url(), connect_timeout=2) as conn:
            conn.execute("SELECT 1")
    except psycopg.Error as exc:
        log.warning("readiness check failed: %s", exc)
        return JSONResponse(
            status_code=503,
            content={"status": "unavailable", "reason": "database unreachable"},
        )
    return {"status": "ready"}


@app.get("/search", response_model=SearchResponse)
def search(
    q: str = Query(..., min_length=3, max_length=500, description="The question to search for."),
    k: int = Query(5, ge=1, le=20, description="How many results to return."),
) -> SearchResponse:
    try:
        results = search_chunks(q, k)
    except psycopg.Error as exc:
        log.warning("search failed: %s", exc)
        raise HTTPException(status_code=503, detail="database unreachable") from exc
    return SearchResponse(query=q, count=len(results), results=results)
