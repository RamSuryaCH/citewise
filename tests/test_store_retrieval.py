from citewise.config import Settings
from citewise.embeddings import MockEmbedder
from citewise.ingest import ingest_bytes
from citewise.store import ChunkRecord, VectorStore

DOCS = {
    "cake.md": "Chocolate cake needs flour, butter, sugar and cocoa powder.",
    "vectors.md": "A vector database stores embeddings and answers nearest neighbour queries.",
    "python.md": "Python is a programming language with a large standard library.",
}


def _record(
    embedder: MockEmbedder,
    doc_id: str,
    source: str,
    index: int,
    text: str,
    page: int | None = None,
) -> ChunkRecord:
    return ChunkRecord(
        id=f"{doc_id}:{index}",
        doc_id=doc_id,
        source=source,
        text=text,
        chunk_index=index,
        start=0,
        end=len(text),
        page=page,
        embedding=embedder.embed([text])[0],
    )


def _populate(store: VectorStore, embedder: MockEmbedder) -> None:
    store.add(
        [_record(embedder, f"doc{i}", name, 0, text) for i, (name, text) in enumerate(DOCS.items())]
    )


def test_query_orders_hits_by_score_descending(store: VectorStore, embedder: MockEmbedder) -> None:
    _populate(store, embedder)
    hits = store.query(embedder.embed(["vector database embeddings search"])[0], k=3)
    assert [h.source for h in hits][0] == "vectors.md"
    scores = [h.score for h in hits]
    assert scores == sorted(scores, reverse=True)
    assert all(-1.0 <= s <= 1.0 + 1e-6 for s in scores)


def test_query_respects_k(store: VectorStore, embedder: MockEmbedder) -> None:
    _populate(store, embedder)
    assert len(store.query(embedder.embed(["python"])[0], k=2)) == 2
    assert len(store.query(embedder.embed(["python"])[0], k=50)) == 3


def test_empty_store_returns_no_hits(store: VectorStore, embedder: MockEmbedder) -> None:
    assert store.query(embedder.embed(["anything"])[0], k=5) == []
    assert store.count() == 0


def test_page_metadata_round_trips(store: VectorStore, embedder: MockEmbedder) -> None:
    store.add(
        [
            _record(embedder, "pdfdoc", "paper.pdf", 0, "quantum tunnelling notes", page=3),
            _record(embedder, "mddoc", "notes.md", 0, "quantum tunnelling summary"),
        ]
    )
    hits = {h.source: h for h in store.query(embedder.embed(["quantum tunnelling"])[0], k=2)}
    assert hits["paper.pdf"].page == 3
    assert hits["notes.md"].page is None


def test_delete_document_removes_only_its_chunks(
    store: VectorStore, embedder: MockEmbedder
) -> None:
    _populate(store, embedder)
    assert store.delete_document("doc1") == 1
    assert store.count() == 2
    assert store.delete_document("doc1") == 0
    assert [d.doc_id for d in store.list_documents()] == ["doc0", "doc2"]


def test_list_documents_reports_chunk_counts(store: VectorStore, embedder: MockEmbedder) -> None:
    store.add(
        [
            _record(embedder, "d1", "a.md", 0, "first chunk"),
            _record(embedder, "d1", "a.md", 1, "second chunk"),
        ]
    )
    docs = store.list_documents()
    assert len(docs) == 1
    assert (docs[0].doc_id, docs[0].source, docs[0].chunks) == ("d1", "a.md", 2)


def test_reingesting_same_bytes_replaces_document(
    store: VectorStore, embedder: MockEmbedder, settings: Settings
) -> None:
    data = b"Chunk one text. " * 100
    first = ingest_bytes("long.txt", data, embedder, store, settings)
    count_after_first = store.count()
    second = ingest_bytes("long.txt", data, embedder, store, settings)
    assert first.doc_id == second.doc_id
    assert store.count() == count_after_first == first.chunks
    assert len(store.list_documents()) == 1


def test_distinct_documents_coexist(
    store: VectorStore, embedder: MockEmbedder, settings: Settings
) -> None:
    ingest_bytes("a.txt", b"alpha document", embedder, store, settings)
    ingest_bytes("b.txt", b"beta document", embedder, store, settings)
    assert sorted(d.source for d in store.list_documents()) == ["a.txt", "b.txt"]
