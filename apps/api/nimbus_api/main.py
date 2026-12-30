"""Nimbus API: answers questions about the loaded Kubernetes documents."""
import logging

import psycopg
from fastapi import FastAPI
from fastapi.responses import JSONResponse

from nimbus_api.config import database_url

log = logging.getLogger("nimbus_api")

app = FastAPI(
    title="Nimbus API",
    description="Cloud-native RAG platform: semantic search and answers over Kubernetes docs.",
    version="0.1.0",
)


@app.get("/health")
def health() -> dict:
    """Liveness check: the process is running and can answer requests."""
    return {"status": "ok"}


@app.get("/ready")
def ready():
    """Readiness check: the API can reach its database."""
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