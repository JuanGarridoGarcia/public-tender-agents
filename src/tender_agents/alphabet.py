"""Puts back the accented letters that the PDF reader takes for others (E-031).

Some files keep the number of each letter and do not say which alphabet it belongs to. PDFium then
uses the one of old Macs, and "contratación" comes as "contrataciÛn". The page looks right to a
person and nothing fails. The programs that make these files write the numbers of Windows.
"""

import ctypes
import re
from collections import defaultdict
from collections.abc import Iterable

import pypdfium2
from pypdfium2.raw import FPDFText_GetFontInfo, FPDFText_GetUnicode

# No Spanish word has one of these letters inside: they are "ó" and "ú" in the wrong alphabet.
_WRONG = re.compile(r"[a-z][Û˙][a-z]")
_RIGHT = re.compile(r"[a-z][áéíóúñ]|[áéíóúñ][a-z]")
_NO_ALPHABET = 4  # the mark of a font whose file does not say which letters it has

# What PDFium gives for each letter, measured with a file that has them all.
_LETTERS = str.maketrans(
    "⁄Û˙Ò¸·Ì»…Õ”—‹£¡‡ËÚÔÁ¿Èœ«ÄÖëíìîïñó™∫´ªø",  # noqa: RUF001
    "ÚóúñüáíÈÉÍÓÑÜÁÁàèòïçÀéÏÇ€…‘’“”•–—ªº«»¿",  # noqa: RUF001
)
# These two can also be what they seem: a pound, a dot that starts a line, or a Catalan "l·l".
_AS_IT_IS = re.compile(r"(?<![^\W\d_])(?:£(?![^\W\d_])|·(?![a-z]))|(?<=l)·(?=l)")


def is_wrong(text: str) -> bool:
    return bool(_WRONG.search(text))


def _spanish(pieces: Iterable[str]) -> int:
    return sum(bool(_RIGHT.search(piece)) for piece in pieces)


def _fonts(words: pypdfium2.PdfTextPage, text: str) -> dict[int, str]:
    """The font of each letter that can be wrong, if the file does not say its alphabet."""
    # The text and the page do not count their letters in the same way, but the order is the same.
    printed = [
        index
        for index in range(words.count_chars())
        if FPDFText_GetUnicode(words, index) in _LETTERS
    ]
    places = [place for place, letter in enumerate(text) if ord(letter) in _LETTERS]
    if len(printed) != len(places):
        return {}
    name, flags = ctypes.create_string_buffer(256), ctypes.c_int()
    fonts = {}
    for index, place in zip(printed, places, strict=True):
        FPDFText_GetFontInfo(words, index, name, len(name), flags)
        if flags.value & _NO_ALPHABET:
            fonts[place] = name.value.decode(errors="replace")
    return fonts


def put_back(document: pypdfium2.PdfDocument, texts: list[str]) -> list[str]:
    """The same texts, with their letters in the alphabet of Windows where the file has none."""
    pages = [_fonts(document[number].get_textpage(), text) for number, text in enumerate(texts)]
    pieces: dict[str, list[str]] = defaultdict(list)
    for text, fonts in zip(texts, pages, strict=True):
        for place, font in fonts.items():
            pieces[font].append(text[max(0, place - 1) : place + 2])
    # A file can join pages of several programs, and one of its fonts can be right as it is.
    wrong = {
        font
        for font, found in pieces.items()
        if _spanish(piece.translate(_LETTERS) for piece in found) >= _spanish(found)
    }
    fixed = []
    for text, fonts in zip(texts, pages, strict=True):
        letters = list(text)
        as_it_is = {match.start() for match in _AS_IT_IS.finditer(text)}
        for place, font in fonts.items():
            if font in wrong and place not in as_it_is:
                letters[place] = letters[place].translate(_LETTERS)
        fixed.append("".join(letters))
    return fixed
