"""Turn uploaded or local documents into (text, page) segments."""

import io
from pathlib import Path
from typing import NamedTuple

from pypdf import PdfReader

SUPPORTED_EXTENSIONS: frozenset[str] = frozenset({".md", ".markdown", ".txt", ".pdf"})


class Segment(NamedTuple):
    """Text from a document. ``page`` is 1-based for PDFs and None for plain text."""

    text: str
    page: int | None


class DocumentError(ValueError):
    """A document was rejected: unsupported type, or unreadable content."""


def is_supported(filename: str) -> bool:
    """Return True when the filename extension can be ingested."""
    return Path(filename).suffix.lower() in SUPPORTED_EXTENSIONS


def load_bytes(filename: str, data: bytes) -> list[Segment]:
    """Extract text segments from file contents, choosing the parser by extension."""
    suffix = Path(filename).suffix.lower()
    if suffix not in SUPPORTED_EXTENSIONS:
        supported = ", ".join(sorted(SUPPORTED_EXTENSIONS))
        raise DocumentError(
            f"Unsupported file type '{suffix or filename}'. Supported types: {supported}."
        )
    if suffix == ".pdf":
        return _load_pdf(data)
    text = data.decode("utf-8-sig", errors="replace").strip()
    return [Segment(text, None)] if text else []


def _load_pdf(data: bytes) -> list[Segment]:
    try:
        reader = PdfReader(io.BytesIO(data))
        segments: list[Segment] = []
        for number, page in enumerate(reader.pages, start=1):
            text = (page.extract_text() or "").strip()
            if text:
                segments.append(Segment(text, number))
        return segments
    except Exception as exc:
        raise DocumentError(f"Could not read PDF: {exc}") from exc
