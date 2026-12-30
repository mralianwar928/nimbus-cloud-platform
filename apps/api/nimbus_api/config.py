"""Settings for the ingest job, read from environment variables."""
from __future__ import annotations

import os

from dotenv import find_dotenv, load_dotenv

load_dotenv(find_dotenv(usecwd=True))


def database_url() -> str:
    """Return the PostgreSQL connection URL.

    In Azure we set DATABASE_URL directly. Locally we build it from the
    POSTGRES_* values in the .env file that Docker Compose also uses.
    """
    url = os.getenv("DATABASE_URL")
    if url:
        return url
    user = os.environ["POSTGRES_USER"]
    password = os.environ["POSTGRES_PASSWORD"]
    host = os.getenv("POSTGRES_HOST", "localhost")
    port = os.getenv("POSTGRES_PORT", "5432")
    name = os.environ["POSTGRES_DB"]
    return f"postgresql://{user}:{password}@{host}:{port}/{name}"