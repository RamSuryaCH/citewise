"""Retrieve, filter by score, generate, and attach numbered citations."""

from collections.abc import Sequence

from pydantic import BaseModel

from citewise.embeddings import Embedder
from citewise.generation import Generator
from citewise.store import Hit, VectorStore

REFUSAL_MESSAGE = "I couldn't find relevant context in the indexed documents to answer that."
SNIPPET_MAX_CHARS = 240


class Citation(BaseModel):
    """A retrieved passage that backs the answer. ``id`` matches the ``[id]`` marker."""

    id: int
    chunk_id: str
    doc_id: str
    source: str
    page: int | None
    start: int
    end: int
    score: float
    snippet: str


class Answer(BaseModel):
    """An answer with the citations it may reference."""

    answer: str
    citations: list[Citation]
    refused: bool


def _snippet(text: str) -> str:
    flat = " ".join(text.split())
    if len(flat) <= SNIPPET_MAX_CHARS:
        return flat
    return flat[: SNIPPET_MAX_CHARS - 3].rstrip() + "..."


def _citation(marker: int, hit: Hit) -> Citation:
    return Citation(
        id=marker,
        chunk_id=hit.chunk_id,
        doc_id=hit.doc_id,
        source=hit.source,
        page=hit.page,
        start=hit.start,
        end=hit.end,
        score=round(hit.score, 4),
        snippet=_snippet(hit.text),
    )


def answer(
    question: str,
    k: int,
    embedder: Embedder,
    store: VectorStore,
    generator: Generator,
    min_score: float,
) -> Answer:
    """Answer ``question`` from the top ``k`` chunks whose score is at least ``min_score``.

    The generator is not called when no retrieved chunk clears ``min_score``.
    """
    query_vector = embedder.embed_query(question)
    relevant: Sequence[Hit] = [
        hit for hit in store.query(query_vector, k) if hit.score >= min_score
    ]
    if not relevant:
        return Answer(answer=REFUSAL_MESSAGE, citations=[], refused=True)
    text = generator.generate(question, relevant)
    citations = [_citation(marker, hit) for marker, hit in enumerate(relevant, start=1)]
    return Answer(answer=text, citations=citations, refused=False)
