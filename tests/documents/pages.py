"""Turns the real announcement of the gazette into the kinds of PDF that a program cannot read.

The drawn letters, the codes, the pasted table and the photos have been seen in real tender
documents, which are not published (D-008).
"""

import ctypes
import random
import re
import struct
from collections.abc import Callable, Iterator, Sequence
from pathlib import Path

import pypdfium2 as pdfium
from pypdfium2 import raw

from tests.repository.files import ROOT

ANNOUNCEMENT = ROOT / "tests/fixtures/BOE-B-2026-41491.pdf"
STAMP = "Documento firmado. Compruebe su validez en la sede con el código de esta copia, página 1"


def _photo(document: pdfium.PdfDocument, page: pdfium.PdfPage, source: pdfium.PdfPage,
           share: float = 1.0, dots: int = 200, noise: int = 0, clean: float = 0.0,
           ) -> None:  # fmt: skip
    """Pastes a photo of the top of a page, as a scanner does, with some dots for each inch.

    With noise, one of every so many dots is lost, except in the first lines, which stay clean.
    """
    width, height = source.get_size()
    bitmap = source.render(scale=dots / 72, grayscale=True, crop=(0, height * (1 - share), 0, 0))
    if noise:
        spoiled = bytearray(bitmap.buffer)
        first = int(bitmap.height * clean) * bitmap.stride
        lost = len(range(first, len(spoiled), noise))
        spoiled[first::noise] = random.Random(0).randbytes(lost)  # noqa: S311
        ctypes.memmove(bitmap.buffer, bytes(spoiled), len(spoiled))
    photo = pdfium.PdfImage.new(document)
    photo.set_bitmap(bitmap)
    width, height = page.get_size()
    place = pdfium.PdfMatrix().scale(width, height * share).translate(0, height * (1 - share))
    photo.set_matrix(place)
    page.insert_obj(photo)


def _shapes(page: pdfium.PdfPage, source: pdfium.PdfPage) -> None:
    """Draws the ink of a page with small rectangles, as a printer to PDF does with each letter."""
    bitmap = source.render(scale=1, grayscale=True)
    dots = bytes(bitmap.buffer)
    for row in range(bitmap.height):
        line = dots[row * bitmap.stride :][: bitmap.width]
        start = None
        for column, dot in enumerate(line + b"\xff"):
            if dot < 128 and start is None:
                start = column
            elif dot >= 128 and start is not None:
                box = raw.FPDFPageObj_CreateNewRect(
                    start, bitmap.height - row - 1, column - start, 1
                )
                raw.FPDFPath_SetDrawMode(box, raw.FPDF_FILLMODE_WINDING, 0)
                raw.FPDFPage_InsertObject(page, box)
                start = None


def _write(document: pdfium.PdfDocument, page: pdfium.PdfPage, words: str, lines: int) -> None:
    for line in range(lines):
        _line(document, page, words, 7, (1, 0, 0, 1, 40, 20 + 8 * line))


def _line(
    document: pdfium.PdfDocument, page: pdfium.PdfPage, words: str, size: int, place: Sequence[int]
) -> None:
    font = raw.FPDFText_LoadStandardFont(document, b"Helvetica")
    text = raw.FPDFPageObj_CreateTextObj(document, font, size)
    letters = (words + "\0").encode("utf-16-le")
    raw.FPDFText_SetText(text, (ctypes.c_ushort * (len(letters) // 2)).from_buffer_copy(letters))
    raw.FPDFPageObj_Transform(text, *place)
    raw.FPDFPage_InsertObject(page, text)


def _every_page(
    draw: Callable[..., None], stamp: bool = False, size: int = 1, copies: int = 1
) -> Iterator[pdfium.PdfDocument]:
    document = pdfium.PdfDocument.new()
    with pdfium.PdfDocument(ANNOUNCEMENT) as source:
        for original in [*source] * copies:
            width, height = original.get_size()
            page = document.new_page(width * size, height * size)
            draw(document, page, original)
            if stamp:
                _write(document, page, STAMP, 4)
            page.gen_content()
    yield document


def _by_hand(content: str, font: str = "/Subtype /Type1 /BaseFont /Helvetica", *more: str) -> bytes:
    """The smallest PDF: one page, and a font that says nothing about its letters."""
    parts = [
        "<< /Type /Catalog /Pages 2 0 R >>",
        "<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        "<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Contents 4 0 R"
        " /Resources << /Font << /F1 5 0 R >> >> >>",
        f"<< /Length {len(content)} >>\nstream\n{content}\nendstream",
        f"<< /Type /Font {font} >>",
        *more,
    ]
    body, places = "%PDF-1.4\n", []
    for number, part in enumerate(parts, 1):
        places.append(f"{len(body):010d} 00000 n \n")
        body += f"{number} 0 obj\n{part}\nendobj\n"
    table = f"xref\n0 {len(parts) + 1}\n0000000000 65535 f \n" + "".join(places)
    end = f"trailer << /Size {len(parts) + 1} /Root 1 0 R >>\nstartxref\n{len(body)}\n%%EOF"
    return (body + table + end).encode("latin-1")


def _numbered_letters() -> bytes:
    """The smallest font that gives a drawing, which is empty, to each number and no alphabet."""
    tables = {
        "cmap": struct.pack(">4HI3H256B", 0, 1, 1, 0, 12, 0, 262, 0, *[1] * 256),
        "glyf": bytes(4),
        "head": struct.pack(">4I2H2Q9h", 1 << 16, 1 << 16, 0, 0x5F0F3CF5, 0, 1000, 0, 0,
                            0, 0, 600, 800, 0, 8, 2, 0, 0),
        "hhea": struct.pack(">I3hH11hH", 1 << 16, 800, -200, 0, 600, *[0] * 11, 1),
        "hmtx": struct.pack(">H2h", 600, 0, 0),
        "loca": bytes(6),
        "maxp": struct.pack(">I14H", 1 << 16, 2, *[0] * 13),
    }  # fmt: skip
    first, body = 12 + 16 * len(tables), b""
    index = struct.pack(">I4H", 1 << 16, len(tables), 0, 0, 0)
    for name, table in tables.items():
        index += name.encode() + struct.pack(">3I", 0, first + len(body), len(table))
        body += table.ljust(-(-len(table) // 4) * 4, b"\0")
    return index + body


def typed(
    text: str,
    *,
    name: str = "Typed",
    taken_for_others: bool = True,
    says_its_alphabet: bool = False,
    windows: bool = False,
    stamp: str = "",
) -> pdfium.PdfDocument:
    """A page whose file gives the number of each letter and does not say its alphabet.

    PDFium takes the letters for others only if the drawings of the font are in the file. If the
    file mentions the alphabet of Windows too, PDFium takes some letters for other ones. A stamp has
    another font, which is right.
    """
    flags = 32 if says_its_alphabet else 4
    encoding = "/Encoding /WinAnsiEncoding" * (windows or says_its_alphabet)
    lines = [line.encode("cp1252").decode("latin-1") for line in text.splitlines()]
    shown = " ".join(f"({re.sub(r'([()\\])', r'\\\1', line)}) '" for line in lines)
    drawings = _numbered_letters().decode("latin-1")
    document = pdfium.PdfDocument(
        _by_hand(
            f"BT /F1 9 Tf 12 TL 20 800 Td {shown} ET",
            f"/Subtype /TrueType /BaseFont /{name} {encoding} /FirstChar 0 /LastChar 255"
            f" /Widths [{'600 ' * 256}] /FontDescriptor 6 0 R",
            f"<< /Type /FontDescriptor /FontName /{name} /Flags {flags} /FontBBox [0 0 600 800]"
            " /ItalicAngle 0 /Ascent 800 /Descent -200 /CapHeight 700 /StemV 80"
            f"{' /FontFile2 7 0 R' * taken_for_others} >>",
            f"<< /Length {len(drawings)} >>\nstream\n{drawings}\nendstream",
        )
    )
    if stamp:
        _write(document, page := document[0], stamp, 1)
        page.gen_content()
    return document


def _another_alphabet() -> bytes:
    """The file says that its letters are the ones of old Macs, and they are not."""
    text = "Contratación pública: número máximo".encode("cp1252").decode("latin-1")
    font = "/Subtype /Type1 /BaseFont /Helvetica /Encoding /MacRomanEncoding"
    return _by_hand(f"BT /F1 12 Tf 50 700 Td ({text}) Tj ET", font)


def _joined_letters(ti: str) -> bytes:
    """Word draws two letters as one, and the file says that it is another thing."""
    text = (
        "El contra\\001sta, \\001empo, sep\\001embre y an\\001."
        " Ar\\002culo, \\002tulo, so\\003ware, Microso\\003, Desa\\004o y \\004zmir"
    )
    meaning = f"4 beginbfchar <01> <{ti}> <02> <01A1> <03> <014C> <04> <0130> endbfchar"
    return _by_hand(
        f"BT /F1 12 Tf 50 700 Td ({text}) Tj ET",
        "/Subtype /Type1 /BaseFont /Helvetica /ToUnicode 6 0 R",
        f"<< /Length {len(meaning)} >>\nstream\n{meaning}\nendstream",
    )


def _upside_down(
    document: pdfium.PdfDocument, page: pdfium.PdfPage, source: pdfium.PdfPage
) -> None:
    _photo(document, page, source)
    page.set_rotation(180)


def _drawing(document: pdfium.PdfDocument, page: pdfium.PdfPage, source: pdfium.PdfPage) -> None:
    """The heading of the page and, under it, a plan without words."""
    _photo(document, page, source, 0.1)
    for line in range(10):
        for box in (
            raw.FPDFPageObj_CreateNewRect(100 + 40 * line, 100, 1, 600),
            raw.FPDFPageObj_CreateNewRect(100, 100 + 60 * line, 400, 1),
        ):
            raw.FPDFPath_SetDrawMode(box, raw.FPDF_FILLMODE_WINDING, 0)
            raw.FPDFPage_InsertObject(page, box)


def _signed_and_scanned(
    draw: Callable[..., None], right: bool = False
) -> Iterator[pdfium.PdfDocument]:
    """The signature goes up a side margin, small, as many offices print it."""
    start, height, lines = (541, 250, 3) if right else (12, 100, 5)
    words = f"{STAMP}  {STAMP}"

    def scan(document: pdfium.PdfDocument, page: pdfium.PdfPage, source: pdfium.PdfPage) -> None:
        with pdfium.PdfDocument.new() as paper:
            sheet = paper.new_page(*source.get_size())
            draw(paper, sheet, source)
            for line in range(lines):
                _line(paper, sheet, words, 5, (0, 1, -1, 0, start + 6 * line, height))
            sheet.gen_content()
            _photo(document, page, sheet)

    return _every_page(scan)


def _codes() -> bytes:
    """A font that does not say which letter each drawing is: the text comes as control codes."""
    with pdfium.PdfDocument(ANNOUNCEMENT) as source:
        words = source[0].get_textpage().get_text_range()[:600]
    codes = "".join(f"\\{1 + ord(letter) % 29:03o}" for letter in words)
    return _by_hand(f"BT /F1 12 Tf 50 700 Td ({codes}) Tj ET")


def _photo_with_codes() -> Iterator[pdfium.PdfDocument]:
    """The page can be seen well, and the text that the file gives for it is only codes."""
    document = pdfium.PdfDocument(_codes())
    with pdfium.PdfDocument(ANNOUNCEMENT) as source:
        _photo(document, page := document[0], source[0])
        page.gen_content()
    yield document


def _two_lines() -> bytes:
    return _by_hand("BT /F1 12 Tf 50 700 Td (relacion calidad-) Tj 0 -14 Td (precio) Tj ET")


def _mixed() -> Iterator[pdfium.PdfDocument]:
    """The second page is a photo and the others are text."""
    document = pdfium.PdfDocument.new()
    with pdfium.PdfDocument(ANNOUNCEMENT) as source:
        document.import_pages(source, [0])
        _photo(document, page := document.new_page(*source[1].get_size()), source[1])
        page.gen_content()
        document.import_pages(source, [2])
    yield document


def _with_table() -> Iterator[pdfium.PdfDocument]:
    """The first page is text, and a piece of another page is pasted over its margin as a photo."""
    document = pdfium.PdfDocument(ANNOUNCEMENT)
    page = document[0]
    width, height = page.get_size()
    photo = pdfium.PdfImage.new(document)
    photo.set_bitmap(document[1].render(scale=1, crop=(100, height / 2, 100, 250)))
    photo.set_matrix(pdfium.PdfMatrix().scale(width * 0.5, height * 0.07).translate(150, 5))
    page.insert_obj(photo)
    page.gen_content()
    yield document


def _with_logo_and_bar_code() -> Iterator[pdfium.PdfDocument]:
    """The same logo and bar code in the margin of every page, and a last page with only a title."""
    document = pdfium.PdfDocument(ANNOUNCEMENT)
    width, height = document[0].get_size()
    _write(document, last := document.new_page(width, height), "ANEXO II", 1)
    logo = document[1].render(scale=1, crop=(100, height / 2, 100, 250))
    for page in [document[0], document[1], document[2], last]:
        photo = pdfium.PdfImage.new(document)
        photo.set_bitmap(logo)
        photo.set_matrix(pdfium.PdfMatrix().scale(70, 260).translate(500, 300))
        page.insert_obj(photo)
        for bar in range(35):
            box = raw.FPDFPageObj_CreateNewRect(500 + 2 * bar, 250, 1, 40)
            raw.FPDFPath_SetDrawMode(box, raw.FPDF_FILLMODE_WINDING, 0)
            raw.FPDFPage_InsertObject(page, box)
        page.gen_content()
    icon = pdfium.PdfImage.new(document)
    icon.set_bitmap(logo)
    icon.set_matrix(pdfium.PdfMatrix().scale(20, 20).translate(530, 600))
    last.insert_obj(icon)
    last.gen_content()
    yield document


def _with_its_text() -> Iterator[pdfium.PdfDocument]:
    """The first page is a scan that already went through a program that recognises letters."""
    document = pdfium.PdfDocument(ANNOUNCEMENT)
    with pdfium.PdfDocument(ANNOUNCEMENT) as source:
        _photo(document, page := document[0], source[0])
        page.gen_content()
    yield document


def _changed(change: Callable[[pdfium.PdfPage], None]) -> Iterator[pdfium.PdfDocument]:
    document = pdfium.PdfDocument(ANNOUNCEMENT)
    for page in document:
        change(page)
    yield document


KINDS: dict[str, Callable[[], bytes | Iterator[pdfium.PdfDocument]]] = {
    "photo": lambda: _every_page(_photo),
    "photo with a stamp": lambda: _every_page(_photo, stamp=True),
    "photo signed on the left": lambda: _signed_and_scanned(_photo),
    "photo signed on the right": lambda: _signed_and_scanned(_photo, right=True),
    "signed drawing": lambda: _signed_and_scanned(_drawing),
    "photo of a few lines": lambda: _every_page(lambda d, p, s: _photo(d, p, s, 0.2)),
    "many photos": lambda: _every_page(_photo, copies=3),
    "giant photos": lambda: _every_page(_photo, size=20),
    "blurred photo": lambda: _every_page(lambda d, p, s: _photo(d, p, s, dots=72)),
    "photo upside down": lambda: _every_page(_upside_down),
    "dirty photo": lambda: _every_page(lambda d, p, s: _photo(d, p, s, noise=10)),
    "photo that is only noise": lambda: _every_page(lambda d, p, s: _photo(d, p, s, noise=3)),
    "photo with a clean heading": lambda: _every_page(
        lambda d, p, s: _photo(d, p, s, noise=3, clean=0.2)
    ),
    "drawn letters": lambda: _every_page(lambda _, page, source: _shapes(page, source)),
    "codes": _codes,
    "photo with codes": _photo_with_codes,
    "another alphabet": _another_alphabet,
    "joined letters": lambda: _joined_letters("019F"),
    "joined letters as a code": lambda: _joined_letters("001C"),
    "two lines": _two_lines,
    "one photo": _mixed,
    "pasted table": _with_table,
    "logo and bar code": _with_logo_and_bar_code,
    "photo with its text": _with_its_text,
    "turned": lambda: _changed(lambda page: page.set_rotation(90)),
    "trimmed": lambda: _changed(lambda page: page.set_cropbox(50, 60, 560, 800)),
}


def make(kind: str, folder: Path) -> Path:
    file = folder / f"{kind}.pdf"
    made = KINDS[kind]()
    if isinstance(made, bytes):
        file.write_bytes(made)
    else:
        for document in made:
            document.save(file)
            document.close()
    return file
