"""Split document text into overlapping chunks that keep character offsets."""

import re
from collections.abc import Iterable
from dataclasses import dataclass

_SENTENCE_END = re.compile(r"[.!?][\"')\]]*\s")


@dataclass(frozen=True, slots=True)
class Chunk:
    """A piece of source text. For its segment, ``segment_text[start:end] == text``."""

    text: str
    start: int
    end: int
    page: int | None
    index: int


def _find_break(text: str, lo: int, hi: int) -> int:
    """Return a cut position in (lo, hi], preferring paragraph, then sentence, then word breaks."""
    window = text[lo:hi]
    para = window.rfind("\n\n")
    if para != -1:
        return lo + para + 2
    last_sentence = None
    for match in _SENTENCE_END.finditer(window):
        last_sentence = match.end()
    if last_sentence is not None:
        return lo + last_sentence
    for idx in range(len(window) - 1, -1, -1):
        if window[idx].isspace():
            return lo + idx + 1
    return hi


def _spans(text: str, size: int, overlap: int) -> list[tuple[int, int]]:
    """Return (start, end) offsets of stripped, non-empty chunks within ``text``."""
    spans: list[tuple[int, int]] = []
    n = len(text)
    # Each cut lands at least overlap+1 past the window start, so the window always advances.
    min_break = max(size // 2, overlap + 1)
    pos = 0
    while pos < n:
        window_end = min(pos + size, n)
        cut = _find_break(text, pos + min_break, window_end) if window_end < n else n
        raw = text[pos:cut]
        stripped = raw.strip()
        if stripped:
            start = pos + (len(raw) - len(raw.lstrip()))
            spans.append((start, start + len(stripped)))
        if cut >= n:
            break
        pos = _snap_to_word(text, cut - overlap, cut)
    return spans


def _snap_to_word(text: str, pos: int, limit: int) -> int:
    """Move ``pos`` forward to the start of the next word so overlaps never begin mid-word."""
    if pos <= 0 or text[pos - 1].isspace():
        return pos
    for idx in range(pos, limit):
        if text[idx].isspace():
            return idx + 1
    return pos


def chunk_segments(
    segments: Iterable[tuple[str, int | None]], size: int, overlap: int
) -> list[Chunk]:
    """Chunk each (text, page) segment independently and number the chunks across all segments.

    Offsets are relative to the segment text, so ``segment_text[start:end] == chunk.text``.
    """
    if size <= 0:
        raise ValueError("size must be positive")
    if overlap < 0:
        raise ValueError("overlap must be non-negative")
    if overlap >= size:
        raise ValueError("overlap must be smaller than size")
    chunks: list[Chunk] = []
    for text, page in segments:
        for start, end in _spans(text, size, overlap):
            chunks.append(Chunk(text[start:end], start, end, page, len(chunks)))
    return chunks


def chunk_text(text: str, size: int, overlap: int, page: int | None = None) -> list[Chunk]:
    """Chunk a single text block."""
    return chunk_segments([(text, page)], size, overlap)
