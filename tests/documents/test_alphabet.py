"""The files that do not say which alphabet their letters belong to (E-031, E-040)."""

from pathlib import Path

import pypdfium2 as pdfium
import pytest

from tender_agents.pdf import Page, read_document
from tests.documents.pages import ANNOUNCEMENT, make, typed

# Everything that a tender in Spanish or Catalan uses and is not in the English alphabet.
LETTERS = "áéíóúüñçàèòïÁÉÍÓÚÜÑÇÀÈÏªº"
SIGNS = "· € … ‘ ’ “ ” • – — « » ¿ °"  # noqa: RUF001


def _saved(folder: Path, *parts: pdfium.PdfDocument) -> list[Page]:
    file = pdfium.PdfDocument.new()
    for part in parts:
        file.import_pages(part)
    file.save(folder / "document.pdf")
    return read_document(folder / "document.pdf")


def _taken_for_others(document: pdfium.PdfDocument) -> bool:
    """The fault is still in PDFium. If it is not, the repair is not needed any more."""
    return "ciÛn" in document[0].get_textpage().get_text_range()


# T2.23
def test_the_accents_go_back_to_their_place(tmp_path: Path) -> None:
    right = read_document(ANNOUNCEMENT)
    copies = [typed(page.text) for page in right]
    assert _taken_for_others(copies[0])
    pages = _saved(tmp_path, *copies)
    assert [page.text.split() for page in pages] == [page.text.split() for page in right]
    assert not any(page.unread or page.recognised for page in pages)


# T2.23
@pytest.mark.parametrize("windows", [False, True])
def test_each_letter_goes_back_to_its_place(windows: bool, tmp_path: Path) -> None:
    text = " ".join(["contratación", "ámbito", *(f"n{letter}n" for letter in LETTERS)])
    if not windows:
        text += f" {SIGNS} col·legi 5 £"
    document = typed(text, windows=windows)
    assert _taken_for_others(document)
    assert _saved(tmp_path, document)[0].text.split() == text.split()


# T2.23
def test_a_single_word_and_a_heading_are_enough(tmp_path: Path) -> None:
    texts = ["Servicio público", "PLIEGO DE CLÁUSULAS"]
    pages = _saved(tmp_path, typed(texts[0]), typed(texts[1], name="Heading"))
    assert [page.text for page in pages] == texts


# T2.23
def test_a_stamp_with_another_font_does_not_change(tmp_path: Path) -> None:
    # PDFium counts the hidden codes as letters of the page, and they are not in the text.
    [page] = _saved(tmp_path, typed("\x02" * 40 + "contratación", stamp="LOT Ò – 5 €"))  # noqa: RUF001
    assert page.text.split() == ["contratación", "LOT", "Ò", "–", "5", "€"]  # noqa: RUF001


# T2.23
def test_the_right_pages_of_a_joined_file_do_not_change(tmp_path: Path) -> None:
    without = "Área de contratación: número máximo – 500 £"  # noqa: RUF001
    heading = "PREU – “LOT Ò” … 5 €"  # noqa: RUF001
    pages = _saved(
        tmp_path,
        pdfium.PdfDocument(ANNOUNCEMENT),
        typed("contratación pública"),
        typed(without, name="Another", taken_for_others=False),
        typed(heading, name="Third", taken_for_others=False, says_its_alphabet=True),
    )
    assert [page.text for page in pages[:3]] == [page.text for page in read_document(ANNOUNCEMENT)]
    assert [page.text for page in pages[3:]] == ["contratación pública", without, heading]


# T2.23
@pytest.mark.parametrize("text", ["El col·legi", "Òrgan de contractació", "500 £", "AOÛT"])
def test_what_is_right_is_not_touched(text: str, tmp_path: Path) -> None:
    [page] = _saved(tmp_path, typed(text, taken_for_others=False))
    assert (page.text, page.unread, page.recognised) == (text, False, False)


# T2.23
def test_a_page_that_cannot_be_put_right_has_a_mark(tmp_path: Path) -> None:
    [page] = read_document(make("another alphabet", tmp_path))
    assert page.unread or page.recognised


# T2.23
@pytest.mark.parametrize(
    ("kind", "letter"), [("joined letters", "Ɵ"), ("joined letters as a code", "\x1c")]
)
def test_two_letters_joined_in_one_drawing_are_two(kind: str, letter: str, tmp_path: Path) -> None:
    file = make(kind, tmp_path)
    wrong = pdfium.PdfDocument(file)[0].get_textpage().get_text_range()
    for word in (f"contra{letter}sta", "Arơculo", "soŌware", "Desaİo"):
        assert word in wrong
    [page] = read_document(file)
    assert page.text == (
        "El contratista, tiempo, septiembre y anti."
        " Artículo, título, software, Microsoft, Desafío y İzmir"
    )
    assert (page.unread, page.recognised) == (False, False)
