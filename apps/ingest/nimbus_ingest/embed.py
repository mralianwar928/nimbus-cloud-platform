"""Embedding step of the Nimbus ingest pipeline: turn text into vectors with a local model."""
from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path

import numpy as np
from fastembed import TextEmbedding

MODEL_NAME = os.getenv("EMBEDDING_MODEL", "BAAI/bge-small-en-v1.5")
EMBEDDING_DIM = 384
CACHE_DIR = os.getenv("FASTEMBED_CACHE_PATH", str(Path.home() / ".cache" / "fastembed"))


@lru_cache(maxsize=1)
def get_model() -> TextEmbedding:
    """Load the embedding model once and reuse it."""
    return TextEmbedding(model_name=MODEL_NAME, cache_dir=CACHE_DIR)


def embed_passages(texts: list[str]) -> list[list[float]]:
    """Embed document chunks (the texts we search through)."""
    return [vector.tolist() for vector in get_model().passage_embed(texts)]


def embed_query(text: str) -> list[float]:
    """Embed a user question (the text we search with)."""
    return next(iter(get_model().query_embed(text))).tolist()


def cosine_similarity(a: list[float], b: list[float]) -> float:
    """1.0 means same direction (same meaning), 0 means unrelated."""
    va, vb = np.asarray(a), np.asarray(b)
    return float(va @ vb / (np.linalg.norm(va) * np.linalg.norm(vb)))


if __name__ == "__main__":
    sentences = [
        "A Pod is the smallest deployable unit in Kubernetes.",
        "Pods are the smallest units of computing that you can create and manage.",
        "A Secret is an object that contains sensitive data such as a password.",
        "My favourite food is biryani.",
    ]
    vectors = embed_passages(sentences)
    print(f"model: {MODEL_NAME}")
    print(f"dimensions: {len(vectors[0])}")
    print("first 5 numbers of sentence 1:", [round(x, 3) for x in vectors[0][:5]])

    print("\nsimilarity of each sentence to sentence 1:")
    for sentence, vector in zip(sentences, vectors):
        print(f"  {cosine_similarity(vectors[0], vector):.3f}  {sentence}")

    question = "How do I store passwords safely in Kubernetes?"
    q = embed_query(question)
    best = max(range(len(sentences)), key=lambda i: cosine_similarity(q, vectors[i]))
    print(f"\nquestion: {question}")
    print(f"best match: {sentences[best]}")