"""The pages that a program cannot read, and the files that are not a PDF."""

from pathlib import Path

import pypdfium2 as pdfium
import pytest

from tender_agents.pdf import DocumentError, read_document
from tests.documents.pages import ANNOUNCEMENT, make


# T2.14
@pytest.mark.parametrize(
    ("kind", "marked"),
    [
        ("photo", [1, 2, 3]),
        ("photo with a stamp", [1, 2, 3]),
        ("photo of a few lines", [1, 2, 3]),
        ("drawn letters", [1, 2, 3]),
        ("codes", [1]),
        ("one photo", [2]),
    ],
)
def test_a_page_without_its_text_has_a_mark(kind: str, marked: list[int], tmp_path: Path) -> None:
    pages = read_document(make(kind, tmp_path))
    # Which of the two marks is the subject of T4.5 and T4.6.
    assert [page.number for page in pages if page.unread or page.recognised] == marked
    assert not any(page.unread and page.recognised for page in pages)


# T2.14
@pytest.mark.parametrize("kind", ["as it is", "turned", "trimmed", "photo with its text"])
def test_a_page_that_is_read_well_has_no_mark(kind: str, tmp_path: Path) -> None:
    pages = read_document(ANNOUNCEMENT if kind == "as it is" else make(kind, tmp_path))
    assert [(page.number, page.unread, page.recognised, page.pictures) for page in pages] == [
        (number, False, False, 0) for number in (1, 2, 3)
    ]
    assert "030/26-AF" in pages[0].text


# T2.14
def test_what_is_on_every_page_gives_no_marks(tmp_path: Path) -> None:
    pages = read_document(make("logo and bar code", tmp_path))
    assert pages[3].text.split() == ["ANEXO", "II"]
    assert not any(page.unread or page.recognised or page.pictures for page in pages)


# T2.14
def test_a_table_pasted_as_a_picture_has_its_own_mark(tmp_path: Path) -> None:
    pages = read_document(make("pasted table", tmp_path))
    assert [page.pictures for page in pages] == [1, 0, 0]
    assert not any(page.unread or page.recognised for page in pages)


# T2.14
def test_a_word_cut_at_the_end_of_a_line_keeps_its_hyphen(tmp_path: Path) -> None:
    [page] = read_document(make("two lines", tmp_path))
    assert "calidad-precio" in "".join(page.text.split())


# T2.15
@pytest.mark.parametrize("what", ["empty", "cut", "web page", "zip", "only the header"])
def test_a_file_that_is_not_a_whole_pdf_gives_an_error(what: str, tmp_path: Path) -> None:
    whole = ANNOUNCEMENT.read_bytes()
    content = {
        "empty": b"",
        "cut": whole[: len(whole) // 2],
        "web page": b"<html>Request Rejected</html>",
        "zip": b"PK\x03\x04" + whole[:1000],
        "only the header": whole[:9],
    }[what]
    file = tmp_path / "document.pdf"
    file.write_bytes(content)
    with pytest.raises(DocumentError, match=r"document\.pdf"):
        read_document(file)


# T2.15
def test_a_giant_sheet_does_not_fill_the_memory(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    file = tmp_path / "giant.pdf"
    document = pdfium.PdfDocument.new()
    document.new_page(200_000, 100_000).gen_content()
    document.save(file)
    largest: list[int] = []
    render = pdfium.PdfPage.render

    def watched(page: pdfium.PdfPage, **options: object) -> pdfium.PdfBitmap:
        bitmap = render(page, **options)
        largest.append(bitmap.width * bitmap.height)
        return bitmap

    monkeypatch.setattr(pdfium.PdfPage, "render", watched)
    assert [page.text for page in read_document(file)] == [""]
    assert max(largest) < 5_000_000
