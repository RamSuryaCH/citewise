"""Command-line interface: ingest documents, ask questions, and run the HTTP server."""

from collections.abc import Sequence
from pathlib import Path
from typing import Annotated

import httpx
import typer
import uvicorn

from citewise.api import create_app
from citewise.config import Settings
from citewise.embeddings import get_embedder
from citewise.generation import get_generator
from citewise.ingest import ingest_path
from citewise.loaders import DocumentError, is_supported
from citewise.rag import answer
from citewise.store import VectorStore

app = typer.Typer(
    help="Citation-grounded question answering over your documents.", no_args_is_help=True
)


def _open_store(settings: Settings) -> VectorStore:
    return VectorStore(settings.chroma_dir, settings.collection)


def _collect(paths: Sequence[Path]) -> list[Path]:
    """Expand directories recursively and keep only supported files."""
    files: list[Path] = []
    for path in paths:
        if path.is_dir():
            files.extend(sorted(p for p in path.rglob("*") if p.is_file() and is_supported(p.name)))
        elif path.is_file():
            if not is_supported(path.name):
                typer.echo(f"Unsupported file type: {path}", err=True)
                raise typer.Exit(code=2)
            files.append(path)
        else:
            typer.echo(f"Path not found: {path}", err=True)
            raise typer.Exit(code=2)
    return files


def _ollama_hint(exc: httpx.HTTPError, settings: Settings) -> None:
    typer.echo(
        f"Model server request failed ({type(exc).__name__}). "
        f"Check that Ollama is running at {settings.ollama_url}.",
        err=True,
    )


@app.command()
def ingest(
    paths: Annotated[list[Path], typer.Argument(help="Files or directories to ingest.")],
) -> None:
    """Index documents (.md, .markdown, .txt, .pdf). Directories are scanned recursively."""
    settings = Settings()
    files = _collect(paths)
    if not files:
        typer.echo("No supported documents found.", err=True)
        raise typer.Exit(code=1)
    embedder = get_embedder(settings)
    store = _open_store(settings)
    failures = 0
    for file in files:
        try:
            result = ingest_path(file, embedder, store, settings)
        except DocumentError as exc:
            typer.echo(f"skipped {file}: {exc}", err=True)
            failures += 1
            continue
        except httpx.HTTPError as exc:
            _ollama_hint(exc, settings)
            raise typer.Exit(code=1) from exc
        typer.echo(f"{result.doc_id}  {result.chunks:>4} chunks  {result.source}")
    if failures:
        raise typer.Exit(code=1)


@app.command()
def query(
    question: Annotated[str, typer.Argument(help="Question to answer from indexed documents.")],
    k: Annotated[int | None, typer.Option("--k", "-k", min=1, max=50)] = None,
) -> None:
    """Answer a question and print the numbered citations."""
    settings = Settings()
    try:
        result = answer(
            question,
            k or settings.top_k,
            get_embedder(settings),
            _open_store(settings),
            get_generator(settings),
            settings.effective_min_score,
        )
    except httpx.HTTPError as exc:
        _ollama_hint(exc, settings)
        raise typer.Exit(code=1) from exc
    typer.echo(result.answer)
    if result.citations:
        typer.echo("\nSources:")
    for cite in result.citations:
        location = f", page {cite.page}" if cite.page is not None else ""
        typer.echo(f"[{cite.id}] {cite.source}{location} (score {cite.score:.2f})")
        typer.echo(f"    {cite.snippet}")


@app.command()
def serve(
    host: Annotated[str, typer.Option(help="Interface to bind.")] = "127.0.0.1",
    port: Annotated[int, typer.Option(help="Port to listen on.")] = 8000,
) -> None:
    """Run the HTTP API with uvicorn."""
    uvicorn.run(create_app(Settings()), host=host, port=port)


if __name__ == "__main__":
    app()
