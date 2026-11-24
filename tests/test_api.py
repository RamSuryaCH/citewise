from fastapi.testclient import TestClient
from httpx import Response

from citewise.api import create_app
from citewise.config import Settings
from citewise.embeddings import MockEmbedder
from citewise.generation import MockGenerator
from citewise.store import VectorStore

NOTES = b"# Notes\n\nParis is the capital of France. It sits on the river Seine.\n"


def _client(settings: Settings, store: VectorStore) -> TestClient:
    app = create_app(
        settings=settings,
        embedder=MockEmbedder(),
        store=store,
        generator=MockGenerator(),
    )
    return TestClient(app)


def _upload(client: TestClient, name: str = "notes.md", data: bytes = NOTES) -> Response:
    return client.post("/documents", files={"file": (name, data, "text/markdown")})


def test_health_reports_components_and_chunk_count(settings: Settings, store: VectorStore) -> None:
    client = _client(settings, store)
    body = client.get("/health").json()
    assert body == {"status": "ok", "embedder": "mock", "generator": "mock", "chunks": 0}
    _upload(client)
    assert client.get("/health").json()["chunks"] >= 1


def test_upload_markdown_then_list(settings: Settings, store: VectorStore) -> None:
    client = _client(settings, store)
    resp = _upload(client)
    assert resp.status_code == 201
    doc = resp.json()
    assert len(doc["doc_id"]) == 16
    assert doc["source"] == "notes.md"
    assert doc["chunks"] >= 1
    listed = client.get("/documents").json()
    assert listed == [doc]


def test_query_returns_citations(settings: Settings, store: VectorStore) -> None:
    client = _client(settings, store)
    _upload(client)
    resp = client.post("/query", json={"question": "What is the capital of France?"})
    assert resp.status_code == 200
    body = resp.json()
    assert body["refused"] is False
    assert body["citations"]
    assert body["citations"][0]["source"] == "notes.md"
    assert "[1]" in body["answer"]


def test_query_refuses_when_nothing_relevant(settings: Settings, store: VectorStore) -> None:
    client = _client(settings, store)
    _upload(client)
    body = client.post("/query", json={"question": "quantum chromodynamics gluon lattice"}).json()
    assert body["refused"] is True
    assert body["citations"] == []


def test_query_validates_input(settings: Settings, store: VectorStore) -> None:
    client = _client(settings, store)
    assert client.post("/query", json={"question": ""}).status_code == 422
    assert client.post("/query", json={"question": "hi", "k": 0}).status_code == 422


def test_unsupported_type_returns_400(settings: Settings, store: VectorStore) -> None:
    client = _client(settings, store)
    resp = _upload(client, name="report.docx", data=b"binary")
    assert resp.status_code == 400
    assert "Unsupported file type" in resp.json()["detail"]


def test_empty_upload_returns_400(settings: Settings, store: VectorStore) -> None:
    client = _client(settings, store)
    assert _upload(client, data=b"").status_code == 400


def test_delete_document(settings: Settings, store: VectorStore) -> None:
    client = _client(settings, store)
    doc_id = _upload(client).json()["doc_id"]
    resp = client.delete(f"/documents/{doc_id}")
    assert resp.status_code == 200
    assert resp.json()["chunks_deleted"] >= 1
    assert client.get("/documents").json() == []
    assert client.delete(f"/documents/{doc_id}").status_code == 404


def test_unreachable_ollama_returns_502(settings: Settings, store: VectorStore) -> None:
    unreachable = settings.model_copy(
        update={"embedder": "ollama", "ollama_url": "http://127.0.0.1:9"}
    )
    app = create_app(settings=unreachable, store=store, generator=MockGenerator())
    client = TestClient(app)
    resp = client.post("/query", json={"question": "anything"})
    assert resp.status_code == 502
    assert "Ollama" in resp.json()["detail"]
