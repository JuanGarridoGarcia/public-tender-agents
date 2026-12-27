"""Reads the text of a PDF page by page, and says what could not be read (D-027, D-052).

A person can see a page full of words where the program finds none: a photo of a paper, letters
drawn as shapes, a font without its alphabet, or a table pasted as a picture. Nothing fails, so
those pages are read again from their picture, and each page carries a mark:

- `recognised`: the text comes from the picture. Some figures can be wrong.
- `unread`: most of what is printed on the page is not in the text, and the picture did not help.
- `pictures`: the page was read, but it has pictures of its own. A price table can be one of them.

Usage: python -m tender_agents.pdf document.pdf
"""

import re
import sys
from collections import Counter
from collections.abc import Iterator
from dataclasses import dataclass, replace
from pathlib import Path
from threading import Lock
from unicodedata import category

import pypdfium2
from pypdfium2.raw import FPDF_PAGEOBJ_IMAGE

from tender_agents.alphabet import is_wrong, put_back
from tender_agents.ocr import DOTS_PER_INCH, Picture, recognise

# The limits come from the 4,228 pages of the first 103 documents.
DARK = 128  # of 255. Paler ink is a background
UNREAD_INK = 500  # changes between paper and ink: some 7 words
OWN_PICTURE = 0.03  # of the page. Smaller ones are icons and signatures
REPEATED = 3  # a picture in the same place of three pages is a logo or a stamp
INK_PER_WORD = 250  # changes. A normal page has 85 for each word; the emptiest cover, 197
GARBLED = 0.01  # of the characters. A page that is read well has no control characters
LONGEST_SIDE = 1200  # points. A sheet can declare a size that would fill the memory
POINTS_PER_INCH = 72

_BINARY = bytes(1 if value < DARK else 0 for value in range(256))
_WORD = re.compile(r"\w+")
# Word can print two letters as a single drawing, which the file says is a letter that Spanish does
# not have, or a code that is not a letter.
_JOINED = {"Ɵ": "ti", "\x1c": "ti", "ơ": "tí", "Ō": "ft", "İ": "fí"}
_DRAWN_AS_ONE = re.compile(r"[Ɵơ]|(?<=[^\W\d_])[\x1cŌİ]|\x1c(?=[^\W\d_])")
Box = tuple[float, float, float, float]
# The library that opens the files stops the whole program if two threads use it at once (E-063).
_ONE_AT_A_TIME = Lock()


class DocumentError(Exception):
    """The file is not a PDF that can be opened."""


@dataclass(frozen=True)
class Page:
    number: int  # the first page is 1
    text: str
    unread: bool
    recognised: bool
    pictures: int


def _clean(text: str) -> str:
    # The reader marks a hyphen at the end of a line with a character that is not one.
    return _DRAWN_AS_ONE.sub(lambda found: _JOINED[found[0]], text.replace("\ufffe", "-"))


def _render(page: pypdfium2.PdfPage, scale: float = 1.0) -> pypdfium2.PdfBitmap:
    """The page in greys, with one dot for each point if the scale is 1."""
    return page.render(
        scale=scale * min(1.0, LONGEST_SIDE / max(*page.get_size(), 1)), grayscale=True
    )


def _picture_of(page: pypdfium2.PdfPage) -> Picture:
    bitmap = _render(page, DOTS_PER_INCH / POINTS_PER_INCH)
    return Picture(bytes(bitmap.buffer), bitmap.width, bitmap.height, bitmap.stride)


def _ink(page: pypdfium2.PdfPage, words: pypdfium2.PdfTextPage) -> tuple[int, int]:
    """How many times paper and ink alternate along the lines: under the text, and elsewhere."""
    bitmap = _render(page)
    dots = bytearray(bytes(bitmap.buffer).translate(_BINARY))
    across, down, stride = bitmap.width, bitmap.height, bitmap.stride

    def changes() -> int:
        total = 0
        for start in range(0, down * stride, stride):
            line = int.from_bytes(dots[start : start + across])
            total += ((line ^ (line >> 8)) & ((1 << 8 * (across - 1)) - 1)).bit_count()
        return total

    everything = changes()
    position = bitmap.get_posconv(page)  # it knows if the page is turned or trimmed
    for index in range(words.count_rects()):
        left, bottom, right, top = words.get_rect(index)
        (x1, y1), (x2, y2) = position.to_bitmap(left, bottom), position.to_bitmap(right, top)
        first, last = max(0, min(x1, x2) - 2), min(across, max(x1, x2) + 3)
        for row in range(max(0, min(y1, y2) - 2), min(down, max(y1, y2) + 3)):
            if first < last:
                dots[row * stride + first : row * stride + last] = bytes(last - first)
    outside = changes()
    return everything - outside, outside


def _pictures(page: pypdfium2.PdfPage, words: pypdfium2.PdfTextPage) -> Iterator[Box]:
    """Where the pictures without words over them are."""
    left_edge, bottom_edge, right_edge, top_edge = page.get_bbox()
    smallest = OWN_PICTURE * (right_edge - left_edge) * (top_edge - bottom_edge)
    for item in page.get_objects(filter=[FPDF_PAGEOBJ_IMAGE], max_depth=5):
        left, bottom, right, top = item.get_bounds()
        box = (
            max(left, left_edge),
            max(bottom, bottom_edge),
            min(right, right_edge),
            min(top, top_edge),
        )
        area = max(0, box[2] - box[0]) * max(0, box[3] - box[1])
        if area > smallest and not _WORD.search(words.get_text_bounded(*box)):
            yield box


def _place(box: Box) -> tuple[int, ...]:
    # The same logo moves a little from one page to another.
    return tuple(round(side / 8) for side in box)


def _garbled(text: str) -> bool:
    """Some files do not say which letter each drawing is: the text is control codes, or others."""
    printed = [letter for letter in text if not letter.isspace()]
    codes = sum(category(letter) == "Cc" for letter in printed)
    return codes > GARBLED * len(printed) or is_wrong(text)


def read_document(path: Path) -> list[Page]:
    """Every page, in order. Only one document at a time, whoever asks."""
    try:
        with _ONE_AT_A_TIME, pypdfium2.PdfDocument(path) as document:
            pages, inks = _read(document)
            blind = [page.number for page in pages if page.unread]
            pictures = (_picture_of(document[number - 1]) for number in blind)
            for number, seen in zip(blind, recognise(pictures), strict=True):
                # A few words from a page full of ink are not the page.
                if seen and len(_WORD.findall(seen.body)) * INK_PER_WORD > inks[number - 1]:
                    page = pages[number - 1]
                    # A stamp or a heading can have its own text, with its figures right.
                    own = "" if _garbled(page.text) else page.text.strip()
                    text = f"{own}\n{seen.text}".strip()
                    pages[number - 1] = replace(page, text=text, unread=False, recognised=True)
    except pypdfium2.PdfiumError as error:
        raise DocumentError(f"{path.name}: {error}") from error
    return pages


def _read(document: pypdfium2.PdfDocument) -> tuple[list[Page], list[int]]:
    """What the text of the file says, without looking at the pictures, and the ink of each page."""
    texts: list[str] = []
    inks: list[tuple[int, int]] = []
    boxes: list[list[tuple[int, ...]]] = []
    for page in document:
        words = page.get_textpage()
        texts.append(_clean(words.get_text_range()))
        inks.append(_ink(page, words))
        boxes.append([_place(box) for box in _pictures(page, words)])
        words.close()
        page.close()
    if any(map(is_wrong, texts)):
        texts = put_back(document, texts)
    # Stamps, bar codes and logos are ink too. What every page with text has is not counted.
    stamps = min((out for (under, out) in inks if under > out), default=0)
    places = Counter(box for page_boxes in boxes for box in set(page_boxes))
    pages = [
        Page(
            number,
            text,
            unread=_garbled(text) or (out - stamps > UNREAD_INK and out - stamps > under),
            recognised=False,
            pictures=sum(places[box] < REPEATED for box in page_boxes),
        )
        for number, (text, (under, out), page_boxes) in enumerate(
            zip(texts, inks, boxes, strict=True), 1
        )
    ]
    return pages, [under + out for under, out in inks]


def read_pages(path: Path) -> list[str]:
    """Only the text of each page, in order."""
    return [page.text for page in read_document(path)]


# The development tenders were downloaded for the audit, with the short Spanish names.
DOCUMENTS = {
    "administrative": ("administrative.pdf", "pcap.pdf"),
    "technical": ("technical.pdf", "ppt.pdf"),
}


def pages_of(folder: Path) -> dict[str, list[str]]:
    """The two documents of a tender, page by page."""
    pages = {}
    for name, files in DOCUMENTS.items():
        found = [folder / file for file in files if (folder / file).exists()]
        if len(found) != 1:
            raise FileNotFoundError(f"{folder}: it needs one of {files}, and it has {len(found)}")
        pages[name] = read_pages(found[0])
    return pages


if __name__ == "__main__":
    for page in read_document(Path(sys.argv[1])):
        marks = " UNREAD" * page.unread + " RECOGNISED" * page.recognised
        marks += f" {page.pictures} pictures" * bool(page.pictures)
        print(f"--- page {page.number}{marks}\n{page.text}")
