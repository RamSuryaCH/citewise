import pytest

from citewise.chunking import chunk_segments, chunk_text

LONG_TEXT = " ".join(
    f"Sentence number {i} talks about topic {i % 7} in some detail." for i in range(120)
)


def test_offsets_map_back_to_text_exactly() -> None:
    chunks = chunk_text(LONG_TEXT, size=200, overlap=40)
    assert len(chunks) > 1
    for chunk in chunks:
        assert LONG_TEXT[chunk.start : chunk.end] == chunk.text


def test_chunks_respect_size_and_are_indexed_in_order() -> None:
    chunks = chunk_text(LONG_TEXT, size=200, overlap=40)
    assert all(len(c.text) <= 200 for c in chunks)
    assert [c.index for c in chunks] == list(range(len(chunks)))


def test_consecutive_chunks_overlap() -> None:
    chunks = chunk_text(LONG_TEXT, size=200, overlap=60)
    for prev, nxt in zip(chunks, chunks[1:], strict=False):
        assert nxt.start < prev.end


def test_covers_all_non_whitespace_text() -> None:
    chunks = chunk_text(LONG_TEXT, size=200, overlap=40)
    assert chunks[0].start == 0
    assert chunks[-1].end == len(LONG_TEXT)


def test_prefers_paragraph_boundary() -> None:
    text = "word " * 150 + "\n\n" + "second paragraph " * 50
    chunks = chunk_text(text, size=800, overlap=0)
    assert chunks[0].text.endswith("word")
    assert chunks[1].text.startswith("second")


def test_prefers_sentence_boundary_over_mid_word() -> None:
    text = "Alpha beta gamma. " * 60
    chunks = chunk_text(text, size=100, overlap=10)
    for chunk in chunks[:-1]:
        assert chunk.text.endswith(".")


def test_short_text_is_single_chunk() -> None:
    chunks = chunk_text("  hello world  ", size=800, overlap=150)
    assert len(chunks) == 1
    assert chunks[0].text == "hello world"
    assert chunks[0].start == 2


def test_empty_or_whitespace_text_yields_no_chunks() -> None:
    assert chunk_text("", size=100, overlap=10) == []
    assert chunk_text(" \n\t ", size=100, overlap=10) == []


def test_pages_are_carried_and_indexes_are_global() -> None:
    chunks = chunk_segments([("first page text", 1), ("second page text", 2)], 800, 0)
    assert [c.page for c in chunks] == [1, 2]
    assert [c.index for c in chunks] == [0, 1]


@pytest.mark.parametrize(
    ("size", "overlap"),
    [(0, 0), (-5, 0), (100, -1), (100, 100), (100, 150)],
)
def test_invalid_parameters_are_rejected(size: int, overlap: int) -> None:
    with pytest.raises(ValueError):
        chunk_text("some text", size=size, overlap=overlap)


def test_overlapping_chunks_start_on_word_boundaries():
    text = " ".join(f"word{i}" for i in range(400))
    chunks = chunk_text(text, size=120, overlap=30)
    assert len(chunks) > 3
    for chunk in chunks[1:]:
        assert text[chunk.start - 1].isspace()
        assert text[chunk.start : chunk.end] == chunk.text
