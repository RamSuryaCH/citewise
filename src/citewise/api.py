"""FastAPI app: document upload, listing, deletion, and question answering."""

from pathlib import Path
from typing import Annotated, Literal

import httpx
from fastapi import FastAPI, File, HTTPException, Request, UploadFile
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from citewise import __version__
from citewise.config import Settings
from citewise.embeddings import Embedder, get_embedder
from citewise.generation import Generator, get_generator
from citewise.ingest import ingest_bytes
from citewise.loaders import DocumentError
from citewise.rag import Answer, answer
from citewise.store import VectorStore

MAX_UPLOAD_BYTES = 20 * 1024 * 1024
MAX_QUESTION_CHARS = 2000
MAX_K = 50


class HealthOut(BaseModel):
    status: Literal["ok"] = "ok"
    embedder: str
    generator: str
    chunks: int


class DocumentOut(BaseModel):
    doc_id: str
    source: str
    chunks: int


class DeleteOut(BaseModel):
    doc_id: str
    chunks_deleted: int


class QueryIn(BaseModel):
    question: str = Field(min_length=1, max_length=MAX_QUESTION_CHARS)
    k: int | None = Field(default=None, ge=1, le=MAX_K)


class _Services:
    """Holds the collaborators and builds each one on first use.

    Keeps app creation free of disk writes and network calls.
    """

    def __init__(
        self,
        settings: Settings,
        embedder: Embedder | None,
        store: VectorStore | None,
        generator: Generator | None,
    ) -> None:
        self.settings = settings
        self._embedder = embedder
        self._store = store
        self._generator = generator

    @property
    def embedder(self) -> Embedder:
        if self._embedder is None:
            self._embedder = get_embedder(self.settings)
        return self._embedder

    @property
    def store(self) -> VectorStore:
        if self._store is None:
            self._store = VectorStore(self.settings.chroma_dir, self.settings.collection)
        return self._store

    @property
    def generator(self) -> Generator:
        if self._generator is None:
            self._generator = get_generator(self.settings)
        return self._generator


def create_app(
    settings: Settings | None = None,
    embedder: Embedder | None = None,
    store: VectorStore | None = None,
    generator: Generator | None = None,
) -> FastAPI:
    """Build the app. Unset collaborators are created from settings on first request."""
    settings = settings or Settings()
    services = _Services(settings, embedder, store, generator)
    app = FastAPI(title="citewise", version=__version__)

    @app.exception_handler(DocumentError)
    def _document_error(_: Request, exc: DocumentError) -> JSONResponse:
        return JSONResponse(status_code=400, content={"detail": str(exc)})

    @app.exception_handler(httpx.HTTPError)
    def _upstream_error(_: Request, exc: httpx.HTTPError) -> JSONResponse:
        detail = (
            f"Model server request failed ({type(exc).__name__}). "
            f"Check that Ollama is running at {settings.ollama_url}."
        )
        return JSONResponse(status_code=502, content={"detail": detail})

    @app.get("/health", response_model=HealthOut)
    def health() -> HealthOut:
        return HealthOut(
            embedder=services.embedder.name,
            generator=services.generator.name,
            chunks=services.store.count(),
        )

    @app.post("/documents", status_code=201, response_model=DocumentOut)
    def upload(file: Annotated[UploadFile, File()]) -> DocumentOut:
        name = Path(file.filename or "").name
        if not name:
            raise HTTPException(status_code=400, detail="Uploaded file needs a filename.")
        data = file.file.read(MAX_UPLOAD_BYTES + 1)
        if len(data) > MAX_UPLOAD_BYTES:
            raise HTTPException(status_code=413, detail="File exceeds the 20 MB upload limit.")
        result = ingest_bytes(name, data, services.embedder, services.store, settings)
        return DocumentOut(doc_id=result.doc_id, source=result.source, chunks=result.chunks)

    @app.get("/documents", response_model=list[DocumentOut])
    def list_documents() -> list[DocumentOut]:
        return [
            DocumentOut(doc_id=doc.doc_id, source=doc.source, chunks=doc.chunks)
            for doc in services.store.list_documents()
        ]

    @app.delete("/documents/{doc_id}", response_model=DeleteOut)
    def delete_document(doc_id: str) -> DeleteOut:
        removed = services.store.delete_document(doc_id)
        if removed == 0:
            raise HTTPException(status_code=404, detail=f"Document {doc_id} not found.")
        return DeleteOut(doc_id=doc_id, chunks_deleted=removed)

    @app.post("/query", response_model=Answer)
    def query(body: QueryIn) -> Answer:
        return answer(
            body.question,
            body.k or settings.top_k,
            services.embedder,
            services.store,
            services.generator,
            settings.effective_min_score,
        )

    return app


app = create_app()
