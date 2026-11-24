"""Load, chunk, embed, and store documents. Re-ingesting identical bytes replaces the document."""

import hashlib
from dataclasses import dataclass
from pathlib import Path

from citewise.chunking import chunk_segments
from citewise.config import Settings
from citewise.embeddings import Embedder
from citewise.loaders import DocumentError, load_bytes
from citewise.store import ChunkRecord, VectorStore

EMBED_BATCH_SIZE = 64


@dataclass(frozen=True, slots=True)
class IngestResult:
    """Outcome of ingesting one document."""

    doc_id: str
    source: str
    chunks: int


def doc_id_for(data: bytes) -> str:
    """Content-derived document id: first 16 hex chars of the SHA-256 digest."""
    return hashlib.sha256(data).hexdigest()[:16]


def ingest_bytes(
    source: str,
    data: bytes,
    embedder: Embedder,
    store: VectorStore,
    settings: Settings,
) -> IngestResult:
    """Index a document from its bytes. ``source`` is the name shown in citations."""
    if not data:
        raise DocumentError(f"'{source}' is empty.")
    segments = load_bytes(source, data)
    chunks = chunk_segments(segments, settings.chunk_size, settings.chunk_overlap)
    if not chunks:
        raise DocumentError(f"No text could be extracted from '{source}'.")

    vectors: list[list[float]] = []
    texts = [chunk.text for chunk in chunks]
    for offset in range(0, len(texts), EMBED_BATCH_SIZE):
        vectors.extend(embedder.embed(texts[offset : offset + EMBED_BATCH_SIZE]))

    doc_id = doc_id_for(data)
    records = [
        ChunkRecord(
            id=f"{doc_id}:{chunk.index}",
            doc_id=doc_id,
            source=source,
            text=chunk.text,
            chunk_index=chunk.index,
            start=chunk.start,
            end=chunk.end,
            page=chunk.page,
            embedding=vector,
        )
        for chunk, vector in zip(chunks, vectors, strict=True)
    ]
    # Embed before deleting so a failed embedding call keeps the previous version intact.
    store.delete_document(doc_id)
    store.add(records)
    return IngestResult(doc_id=doc_id, source=source, chunks=len(records))


def ingest_path(
    path: Path,
    embedder: Embedder,
    store: VectorStore,
    settings: Settings,
) -> IngestResult:
    """Index a document from disk, using its path as the citation source."""
    return ingest_bytes(str(path), path.read_bytes(), embedder, store, settings)
