"""Embedding backends: a deterministic offline mock and an Ollama client."""

import hashlib
import math
import re
from collections.abc import Sequence
from typing import Protocol

import httpx

from citewise.config import Settings

_STOPWORDS = frozenset(
    """a an and are as at be been being by can could do does did for from has have how in is
    it its of on or should so that the their then there these this those to was were what
    when where which who why will with would not but if than about into over we you they he
    she i""".split()
)
_TOKEN = re.compile(r"[a-z0-9]+")


class Embedder(Protocol):
    """Turns texts into dense vectors."""

    name: str

    def embed(self, texts: Sequence[str]) -> list[list[float]]:
        """Embed documents (chunks). Return one vector per input text, in order."""
        ...

    def embed_query(self, text: str) -> list[float]:
        """Embed a search query."""
        ...


def tokenize(text: str) -> list[str]:
    """Lowercase word tokens with English stopwords removed."""
    return [tok for tok in _TOKEN.findall(text.lower()) if tok not in _STOPWORDS]


class MockEmbedder:
    """Hashed bag of words and word bigrams, L2-normalised. Deterministic and offline."""

    name = "mock"

    def __init__(self, dim: int = 512) -> None:
        self.dim = dim

    def embed(self, texts: Sequence[str]) -> list[list[float]]:
        return [self._embed_one(text) for text in texts]

    def embed_query(self, text: str) -> list[float]:
        return self._embed_one(text)

    def _bucket(self, key: str) -> int:
        digest = hashlib.blake2b(key.encode("utf-8"), digest_size=8).digest()
        return int.from_bytes(digest, "big") % self.dim

    def _embed_one(self, text: str) -> list[float]:
        tokens = tokenize(text)
        vec = [0.0] * self.dim
        for tok in tokens:
            vec[self._bucket(tok)] += 1.0
        for first, second in zip(tokens, tokens[1:], strict=False):
            vec[self._bucket(f"{first} {second}")] += 1.0
        norm = math.sqrt(sum(x * x for x in vec))
        return [x / norm for x in vec] if norm else vec


class OllamaEmbedder:
    """Embeddings from a local Ollama server via POST /api/embed."""

    name = "ollama"

    def __init__(
        self,
        base_url: str,
        model: str,
        client: httpx.Client | None = None,
        timeout: float = 60.0,
    ) -> None:
        self._base_url = base_url.rstrip("/")
        self.model = model
        self._client = client or httpx.Client(timeout=timeout)

    def embed(self, texts: Sequence[str]) -> list[list[float]]:
        return self._embed(texts)

    def embed_query(self, text: str) -> list[float]:
        # nomic-embed-text documents "search_query:"/"search_document:" prefixes. On the
        # eval set they narrowed the gap between relevant and off-topic scores, so we omit them.
        return self._embed([text])[0]

    def _embed(self, texts: Sequence[str]) -> list[list[float]]:
        if not texts:
            return []
        response = self._client.post(
            f"{self._base_url}/api/embed",
            json={"model": self.model, "input": list(texts)},
        )
        response.raise_for_status()
        vectors = response.json().get("embeddings")
        if not isinstance(vectors, list) or len(vectors) != len(texts):
            raise RuntimeError("Ollama returned an unexpected embeddings payload.")
        return [[float(x) for x in vector] for vector in vectors]


def get_embedder(settings: Settings) -> Embedder:
    """Build the embedder selected by settings. Ollama is not contacted here."""
    if settings.embedder == "mock":
        return MockEmbedder()
    return OllamaEmbedder(settings.ollama_url, settings.embed_model)
