"""Extract step of the Nimbus ingest pipeline: download source documents."""
from __future__ import annotations

import hashlib
import logging
from dataclasses import dataclass
from pathlib import Path

import httpx
import yaml

log = logging.getLogger(__name__)

SOURCES_FILE = Path(__file__).resolve().parent.parent / "sources.yaml"


@dataclass
class RawDocument:
    """One downloaded document before cleaning and chunking."""
    source: str
    url: str
    title: str
    text: str
    content_hash: str


def load_sources(path: Path = SOURCES_FILE) -> list[dict]:
    """Read the list of document sources from sources.yaml."""
    with path.open(encoding="utf-8") as f:
        data = yaml.safe_load(f)
    return data["sources"]


def split_front_matter(text: str) -> tuple[dict, str]:
    """Separate the YAML block between the first two '---' lines from the body."""
    if text.startswith("---"):
        parts = text.split("---", 2)
        if len(parts) == 3:
            meta = yaml.safe_load(parts[1]) or {}
            return meta, parts[2].lstrip()
    return {}, text


def fetch_document(client: httpx.Client, source: str, url: str) -> RawDocument:
    """Download one Markdown file and turn it into a RawDocument."""
    response = client.get(url)
    response.raise_for_status()
    meta, body = split_front_matter(response.text)
    title = str(meta.get("title") or url.rsplit("/", 1)[-1])
    content_hash = hashlib.sha256(body.encode("utf-8")).hexdigest()
    return RawDocument(source=source, url=url, title=title, text=body, content_hash=content_hash)


def extract_all() -> list[RawDocument]:
    """Download every document listed in sources.yaml."""
    documents: list[RawDocument] = []
    with httpx.Client(timeout=20.0, follow_redirects=True) as client:
        for entry in load_sources():
            for path in entry["paths"]:
                url = f"{entry['base_url']}/{path}"
                try:
                    documents.append(fetch_document(client, entry["name"], url))
                    log.info("fetched %s", path)
                except httpx.HTTPError as exc:
                    log.warning("failed %s: %s", path, exc)
    return documents


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    docs = extract_all()
    print()
    for d in docs:
        print(f"{d.title[:35]:35} {len(d.text):>7} chars  {d.content_hash[:12]}")
    print(f"\n{len(docs)} documents extracted")