import io

import pytest
from pypdf import PdfWriter

from citewise.loaders import DocumentError, is_supported, load_bytes


def _make_pdf(pages: list[str]) -> bytes:
    """Build a small valid PDF with one line of Helvetica text per page."""
    n = len(pages)
    font_id = 3 + 2 * n
    objects: dict[int, bytes] = {
        1: b"<< /Type /Catalog /Pages 2 0 R >>",
        2: f"<< /Type /Pages /Kids [{' '.join(f'{3 + 2 * i} 0 R' for i in range(n))}] "
        f"/Count {n} >>".encode(),
        font_id: b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
    }
    for i, text in enumerate(pages):
        page_id, content_id = 3 + 2 * i, 4 + 2 * i
        objects[page_id] = (
            f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 300 144] /Contents {content_id} 0 R "
            f"/Resources << /Font << /F1 {font_id} 0 R >> >> >>"
        ).encode()
        stream = f"BT /F1 24 Tf 20 60 Td ({text}) Tj ET".encode()
        objects[content_id] = (
            f"<< /Length {len(stream)} >>\nstream\n".encode() + stream + b"\nendstream"
        )
    out = bytearray(b"%PDF-1.4\n")
    offsets: dict[int, int] = {}
    for oid in sorted(objects):
        offsets[oid] = len(out)
        out += f"{oid} 0 obj\n".encode() + objects[oid] + b"\nendobj\n"
    xref_at = len(out)
    size = max(objects) + 1
    out += f"xref\n0 {size}\n0000000000 65535 f \n".encode()
    for oid in range(1, size):
        out += f"{offsets[oid]:010d} 00000 n \n".encode()
    out += f"trailer\n<< /Size {size} /Root 1 0 R >>\nstartxref\n{xref_at}\n%%EOF\n".encode()
    return bytes(out)


def test_markdown_loads_as_single_segment_without_page() -> None:
    segments = load_bytes("notes.md", b"# Title\n\nBody text here.\n")
    assert len(segments) == 1
    assert segments[0].page is None
    assert segments[0].text == "# Title\n\nBody text here."


def test_markdown_and_uppercase_extensions_are_accepted() -> None:
    assert load_bytes("README.MARKDOWN", b"hello")[0].text == "hello"


def test_txt_loads_and_strips_bom() -> None:
    segments = load_bytes("plain.txt", "\ufeffplain words".encode())
    assert segments[0].text == "plain words"


def test_blank_text_file_yields_no_segments() -> None:
    assert load_bytes("empty.txt", b"  \n ") == []


def test_pdf_pages_are_extracted_with_one_based_numbers() -> None:
    segments = load_bytes("doc.pdf", _make_pdf(["Alpha page", "Beta page"]))
    assert [(s.page, s.text) for s in segments] == [(1, "Alpha page"), (2, "Beta page")]


def test_blank_pdf_yields_no_segments() -> None:
    writer = PdfWriter()
    writer.add_blank_page(width=200, height=200)
    buffer = io.BytesIO()
    writer.write(buffer)
    assert load_bytes("blank.pdf", buffer.getvalue()) == []


def test_unsupported_extension_is_rejected_with_clear_message() -> None:
    with pytest.raises(DocumentError, match="Unsupported file type '.docx'"):
        load_bytes("report.docx", b"data")
    assert not is_supported("report.docx")
    assert is_supported("report.PDF")


def test_corrupt_pdf_raises_document_error() -> None:
    with pytest.raises(DocumentError, match="Could not read PDF"):
        load_bytes("broken.pdf", b"this is not a pdf")
