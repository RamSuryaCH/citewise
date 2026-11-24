import json
import math

import httpx
import pytest

from citewise.embeddings import MockEmbedder, OllamaEmbedder, tokenize


def _dot(a: list[float], b: list[float]) -> float:
    return sum(x * y for x, y in zip(a, b, strict=True))


def test_mock_embedding_is_deterministic_across_instances() -> None:
    text = "Vector databases index embeddings for similarity search."
    first = MockEmbedder().embed([text])[0]
    second = MockEmbedder().embed([text, text])
    assert first == second[0] == second[1]


def test_mock_embedding_has_expected_dimension_and_unit_norm() -> None:
    vec = MockEmbedder().embed(["retrieval augmented generation with citations"])[0]
    assert len(vec) == 512
    assert math.sqrt(sum(x * x for x in vec)) == pytest.approx(1.0)


def test_similar_texts_are_closer_than_unrelated_ones() -> None:
    embedder = MockEmbedder()
    query, similar, unrelated = embedder.embed(
        [
            "vector database indexing",
            "a vector database index for fast search",
            "chocolate cake recipe with butter",
        ]
    )
    assert _dot(query, similar) > _dot(query, unrelated)


def test_stopwords_are_dropped_by_tokenizer() -> None:
    assert tokenize("What is the capital of France?") == ["capital", "france"]


def test_ollama_embedder_posts_batch_and_parses_vectors() -> None:
    seen: dict[str, object] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen["path"] = request.url.path
        seen["body"] = json.loads(request.content)
        return httpx.Response(200, json={"embeddings": [[1.0, 0.0], [0.0, 1.0]]})

    client = httpx.Client(transport=httpx.MockTransport(handler))
    embedder = OllamaEmbedder("http://ollama.test/", "nomic-embed-text", client=client)
    assert embedder.embed(["a", "b"]) == [[1.0, 0.0], [0.0, 1.0]]
    assert seen["path"] == "/api/embed"
    assert seen["body"] == {"model": "nomic-embed-text", "input": ["a", "b"]}


def test_ollama_embedder_rejects_unexpected_payload() -> None:
    client = httpx.Client(
        transport=httpx.MockTransport(lambda request: httpx.Response(200, json={}))
    )
    embedder = OllamaEmbedder("http://ollama.test", "m", client=client)
    with pytest.raises(RuntimeError):
        embedder.embed(["a"])


def test_mock_query_embedding_matches_document_embedding():
    embedder = MockEmbedder()
    assert embedder.embed_query("token bucket") == embedder.embed(["token bucket"])[0]
