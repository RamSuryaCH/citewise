"""Chroma-backed vector store for chunk embeddings with cosine similarity."""

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any

import chromadb


@dataclass(frozen=True, slots=True)
class ChunkRecord:
    """A chunk ready to be stored, with its precomputed embedding."""

    id: str
    doc_id: str
    source: str
    text: str
    chunk_index: int
    start: int
    end: int
    page: int | None
    embedding: list[float]


@dataclass(frozen=True, slots=True)
class Hit:
    """A retrieved chunk. ``score`` is cosine similarity, higher is more relevant."""

    chunk_id: str
    doc_id: str
    source: str
    text: str
    start: int
    end: int
    page: int | None
    score: float


@dataclass(frozen=True, slots=True)
class DocumentInfo:
    """Summary of an indexed document."""

    doc_id: str
    source: str
    chunks: int


class VectorStore:
    """Wraps one Chroma collection. Pass ``path=None`` for an in-memory store (tests)."""

    def __init__(self, path: str | None, collection: str) -> None:
        if path is None:
            self._client = chromadb.EphemeralClient()
        else:
            self._client = chromadb.PersistentClient(path=path)
        self._collection = self._client.get_or_create_collection(
            name=collection, metadata={"hnsw:space": "cosine"}
        )

    def add(self, records: Sequence[ChunkRecord]) -> None:
        """Insert chunks. Chunk ids must be unique within the collection."""
        if not records:
            return
        metadatas: list[dict[str, Any]] = []
        for rec in records:
            meta: dict[str, Any] = {
                "doc_id": rec.doc_id,
                "source": rec.source,
                "chunk_index": rec.chunk_index,
                "start": rec.start,
                "end": rec.end,
            }
            if rec.page is not None:
                meta["page"] = rec.page
            metadatas.append(meta)
        self._collection.add(
            ids=[rec.id for rec in records],
            embeddings=[rec.embedding for rec in records],
            documents=[rec.text for rec in records],
            metadatas=metadatas,
        )

    def query(self, embedding: Sequence[float], k: int) -> list[Hit]:
        """Return up to ``k`` chunks, most similar first."""
        total = self.count()
        if total == 0 or k < 1:
            return []
        result = self._collection.query(
            query_embeddings=[list(embedding)],
            n_results=min(k, total),
            include=["documents", "metadatas", "distances"],
        )
        ids = result["ids"][0]
        docs = result["documents"][0] or []
        metas = result["metadatas"][0] or []
        dists = result["distances"][0] or []
        hits = [
            Hit(
                chunk_id=chunk_id,
                doc_id=str(meta["doc_id"]),
                source=str(meta["source"]),
                text=str(doc),
                start=int(meta["start"]),
                end=int(meta["end"]),
                page=int(meta["page"]) if "page" in meta else None,
                score=1.0 - float(dist),
            )
            for chunk_id, doc, meta, dist in zip(ids, docs, metas, dists, strict=True)
        ]
        hits.sort(key=lambda hit: hit.score, reverse=True)
        return hits

    def delete_document(self, doc_id: str) -> int:
        """Remove every chunk of a document. Returns the number of chunks removed."""
        existing = self._collection.get(where={"doc_id": doc_id}, include=[])
        ids = existing["ids"]
        if ids:
            self._collection.delete(ids=ids)
        return len(ids)

    def list_documents(self) -> list[DocumentInfo]:
        """Return each indexed document with its chunk count, sorted by source."""
        data = self._collection.get(include=["metadatas"])
        counts: dict[str, int] = {}
        sources: dict[str, str] = {}
        for meta in data["metadatas"] or []:
            doc_id = str(meta["doc_id"])
            counts[doc_id] = counts.get(doc_id, 0) + 1
            sources.setdefault(doc_id, str(meta["source"]))
        docs = [DocumentInfo(d, sources[d], counts[d]) for d in counts]
        return sorted(docs, key=lambda doc: (doc.source, doc.doc_id))

    def count(self) -> int:
        """Number of chunks in the collection."""
        return int(self._collection.count())
