"""Shared fixtures. Each test gets a uniquely named in-memory collection."""

import uuid
from collections.abc import Iterator
from pathlib import Path

import pytest

from citewise.config import Settings
from citewise.embeddings import MockEmbedder
from citewise.generation import MockGenerator
from citewise.store import VectorStore


@pytest.fixture
def collection_name() -> str:
    return f"test_{uuid.uuid4().hex}"


@pytest.fixture
def store(collection_name: str) -> Iterator[VectorStore]:
    yield VectorStore(None, collection_name)


@pytest.fixture
def embedder() -> MockEmbedder:
    return MockEmbedder()


@pytest.fixture
def generator() -> MockGenerator:
    return MockGenerator()


@pytest.fixture
def settings(tmp_path: Path, collection_name: str) -> Settings:
    return Settings(
        embedder="mock",
        generator="mock",
        chroma_dir=str(tmp_path / "chroma"),
        collection=collection_name,
    )
