"""Answer generation: an extractive mock and an Ollama chat backend."""

import re
from collections.abc import Sequence
from typing import Protocol

import httpx

from citewise.config import Settings
from citewise.embeddings import tokenize
from citewise.store import Hit

MAX_MOCK_CITATIONS = 3
_SENTENCE_SPLIT = re.compile(r"(?<=[.!?])\s+|\n+")

SYSTEM_PROMPT = (
    "You answer questions using only the numbered context passages in the user message. "
    "Cite the passages you rely on inline with their numbers, such as [1] or [2][3]. "
    "If the passages do not contain the answer, say that the documents do not cover it. "
    "Be concise."
)


class Generator(Protocol):
    """Produces an answer text from a question and the retrieved hits."""

    name: str

    def generate(self, question: str, hits: Sequence[Hit]) -> str:
        """Return answer text. Hit ``i`` (1-based) is referenced as ``[i]``."""
        ...


def _best_sentence(text: str, question_terms: set[str]) -> str:
    sentences = [s.strip() for s in _SENTENCE_SPLIT.split(text) if s.strip()]
    if not sentences:
        return text.strip()
    return max(sentences, key=lambda s: len(question_terms & set(tokenize(s))))


class MockGenerator:
    """Extractive answers: the most question-relevant sentence from each of the top hits."""

    name = "mock"

    def generate(self, question: str, hits: Sequence[Hit]) -> str:
        terms = set(tokenize(question))
        parts: list[str] = []
        for marker, hit in enumerate(hits[:MAX_MOCK_CITATIONS], start=1):
            sentence = _best_sentence(hit.text, terms)
            # Always use the top hit; later hits only if they share a word with the question.
            if marker == 1 or terms & set(tokenize(sentence)):
                parts.append(f"{sentence} [{marker}]")
        return " ".join(parts)


class OllamaGenerator:
    """Answers from a local Ollama chat model via POST /api/chat."""

    name = "ollama"

    def __init__(
        self,
        base_url: str,
        model: str,
        client: httpx.Client | None = None,
        timeout: float = 120.0,
    ) -> None:
        self._base_url = base_url.rstrip("/")
        self.model = model
        self._client = client or httpx.Client(timeout=timeout)

    def generate(self, question: str, hits: Sequence[Hit]) -> str:
        context = "\n\n".join(f"[{i}] {hit.text}" for i, hit in enumerate(hits, start=1))
        response = self._client.post(
            f"{self._base_url}/api/chat",
            json={
                "model": self.model,
                "stream": False,
                "messages": [
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": f"Context:\n{context}\n\nQuestion: {question}"},
                ],
            },
        )
        response.raise_for_status()
        message = response.json().get("message") or {}
        return str(message.get("content", "")).strip()


def get_generator(settings: Settings) -> Generator:
    """Build the generator selected by settings. Ollama is not contacted here."""
    if settings.generator == "mock":
        return MockGenerator()
    return OllamaGenerator(settings.ollama_url, settings.gen_model)
