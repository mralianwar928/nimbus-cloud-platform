"""Tests for the embedding step."""
import pytest

from nimbus_ingest.embed import EMBEDDING_DIM, cosine_similarity, embed_passages, embed_query


def test_cosine_similarity_of_identical_vectors_is_one():
    assert cosine_similarity([1.0, 2.0, 3.0], [1.0, 2.0, 3.0]) == pytest.approx(1.0)


def test_cosine_similarity_of_orthogonal_vectors_is_zero():
    assert cosine_similarity([1.0, 0.0], [0.0, 1.0]) == pytest.approx(0.0)


def test_embeddings_have_the_expected_dimension():
    vectors = embed_passages(["Kubernetes runs containers."])
    assert len(vectors) == 1
    assert len(vectors[0]) == EMBEDDING_DIM


def test_similar_meaning_scores_higher_than_unrelated_text():
    pod, secret = embed_passages([
        "A Pod is the smallest deployable unit in Kubernetes.",
        "A Secret stores sensitive data such as passwords.",
    ])
    question = embed_query("Where should I keep a database password?")
    assert cosine_similarity(question, secret) > cosine_similarity(question, pod)