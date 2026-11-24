import re
from collections.abc import Sequence

from citewise.config import Settings
from citewise.embeddings import MockEmbedder
from citewise.generation import MockGenerator
from citewise.ingest import ingest_bytes
from citewise.rag import REFUSAL_MESSAGE, answer
from citewise.store import Hit, VectorStore

PARIS = b"Paris is the capital of France. It sits on the river Seine and is famous for art."
BERLIN = b"Berlin is the capital of Germany. The city has a large number of museums."


class RecordingGenerator:
    name = "recording"

    def __init__(self) -> None:
        self.calls: list[list[Hit]] = []

    def generate(self, question: str, hits: Sequence[Hit]) -> str:
        self.calls.append(list(hits))
        return "answer"


def _seed(store: VectorStore, embedder: MockEmbedder, settings: Settings) -> None:
    ingest_bytes("paris.txt", PARIS, embedder, store, settings)
    ingest_bytes("berlin.txt", BERLIN, embedder, store, settings)


def test_mock_answer_markers_match_citation_ids(
    store: VectorStore, embedder: MockEmbedder, generator: MockGenerator, settings: Settings
) -> None:
    _seed(store, embedder, settings)
    result = answer("What is the capital of France?", 5, embedder, store, generator, 0.0)
    assert not result.refused
    markers = [int(m) for m in re.findall(r"\[(\d+)\]", result.answer)]
    ids = [c.id for c in result.citations]
    assert markers == list(range(1, len(markers) + 1))
    assert set(markers) <= set(ids)
    assert ids == list(range(1, len(ids) + 1))


def test_citation_fields_are_populated(
    store: VectorStore, embedder: MockEmbedder, generator: MockGenerator, settings: Settings
) -> None:
    _seed(store, embedder, settings)
    result = answer("capital of France Paris", 5, embedder, store, generator, 0.0)
    top = result.citations[0]
    assert top.source == "paris.txt"
    assert top.page is None
    assert top.chunk_id.startswith(top.doc_id + ":")
    assert top.score == round(top.score, 4)
    assert len(top.snippet) <= 240
    assert top.snippet.startswith("Paris is the capital")


def test_long_snippets_are_truncated(
    store: VectorStore, embedder: MockEmbedder, generator: MockGenerator, settings: Settings
) -> None:
    long_text = b"France " + b"word " * 200
    ingest_bytes("long.txt", long_text, embedder, store, settings)
    result = answer("France word", 1, embedder, store, generator, 0.0)
    assert len(result.citations[0].snippet) <= 240
    assert result.citations[0].snippet.endswith("...")


def test_below_threshold_refuses_without_calling_generator(
    store: VectorStore, embedder: MockEmbedder, settings: Settings
) -> None:
    _seed(store, embedder, settings)
    generator = RecordingGenerator()
    result = answer("quantum chromodynamics gluon lattice", 5, embedder, store, generator, 0.999)
    assert result.refused
    assert result.answer == REFUSAL_MESSAGE
    assert result.citations == []
    assert generator.calls == []


def test_empty_store_refuses(
    store: VectorStore, embedder: MockEmbedder, generator: MockGenerator
) -> None:
    result = answer("anything at all", 5, embedder, store, generator, 0.35)
    assert result.refused
    assert result.citations == []


def test_only_hits_above_threshold_reach_generator(
    store: VectorStore, embedder: MockEmbedder, settings: Settings
) -> None:
    _seed(store, embedder, settings)
    generator = RecordingGenerator()
    result = answer("capital of France", 5, embedder, store, generator, 0.35)
    assert not result.refused
    assert len(generator.calls) == 1
    passed = generator.calls[0]
    assert passed and all(hit.score >= 0.35 for hit in passed)
    assert len(result.citations) == len(passed)
