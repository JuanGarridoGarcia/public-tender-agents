"""Reads the text of a PDF page by page, and says what could not be read (D-027).

A person can see a page full of words where the program finds none: a photo of a paper, letters
drawn as shapes, a font without its alphabet, or a table pasted as a picture. Nothing fails, so
each page carries a mark:

- `unread`: most of what is printed on the page is not in the text.
- `pictures`: the page was read, but it has pictures of its own. A price table can be one of them.

Usage: python -m tender_agents.pdf document.pdf
"""

import re
import sys
from collections import Counter
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path
from unicodedata import category

import pypdfium2
from pypdfium2.raw import FPDF_PAGEOBJ_IMAGE

# The limits come from the 4,228 pages of the first 103 documents.
DARK = 128  # of 255. Paler ink is a background
UNREAD_INK = 500  # changes between paper and ink: some 7 words
OWN_PICTURE = 0.03  # of the page. Smaller ones are icons and signatures
REPEATED = 3  # a picture in the same place of three pages is a logo or a stamp
GARBLED = 0.01  # of the characters. A page that is read well has no control characters
LONGEST_SIDE = 1200  # points. A sheet can declare a size that would fill the memory

_BINARY = bytes(1 if value < DARK else 0 for value in range(256))
_WORD = re.compile(r"\w+")
Box = tuple[float, float, float, float]


class DocumentError(Exception):
    """The file is not a PDF that can be opened."""


@dataclass(frozen=True)
class Page:
    number: int  # the first page is 1
    text: str
    unread: bool
    pictures: int


def _clean(text: str) -> str:
    # The reader marks a hyphen at the end of a line with a character that is not one.
    return text.replace("\ufffe", "-")


def _ink(page: pypdfium2.PdfPage, words: pypdfium2.PdfTextPage) -> tuple[int, int]:
    """How many times paper and ink alternate along the lines: under the text, and elsewhere."""
    width, height = page.get_size()
    scale = min(1.0, LONGEST_SIDE / max(width, height, 1))
    bitmap = page.render(scale=scale, grayscale=True)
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
    """Some files do not say which letter each drawing is, and the text comes as control codes."""
    printed = [letter for letter in text if not letter.isspace()]
    return sum(category(letter) == "Cc" for letter in printed) > GARBLED * len(printed)


def read_document(path: Path) -> list[Page]:
    """Every page, in order."""
    texts: list[str] = []
    inks: list[tuple[int, int]] = []
    boxes: list[list[tuple[int, ...]]] = []
    try:
        with pypdfium2.PdfDocument(path) as document:
            for page in document:
                words = page.get_textpage()
                texts.append(_clean(words.get_text_range()))
                inks.append(_ink(page, words))
                boxes.append([_place(box) for box in _pictures(page, words)])
                words.close()
                page.close()
    except pypdfium2.PdfiumError as error:
        raise DocumentError(f"{path.name}: {error}") from error
    # Stamps, bar codes and logos are ink too. What every page with text has is not counted.
    stamps = min((out for (under, out) in inks if under > out), default=0)
    places = Counter(box for page_boxes in boxes for box in set(page_boxes))
    return [
        Page(
            number,
            text,
            unread=_garbled(text) or (out - stamps > UNREAD_INK and out - stamps > under),
            pictures=sum(places[box] < REPEATED for box in page_boxes),
        )
        for number, (text, (under, out), page_boxes) in enumerate(
            zip(texts, inks, boxes, strict=True), 1
        )
    ]


def read_pages(path: Path) -> list[str]:
    """Only the text of each page, in order."""
    return [page.text for page in read_document(path)]


if __name__ == "__main__":
    for page in read_document(Path(sys.argv[1])):
        marks = " UNREAD" * page.unread + f" {page.pictures} pictures" * bool(page.pictures)
        print(f"--- page {page.number}{marks}\n{page.text}")
