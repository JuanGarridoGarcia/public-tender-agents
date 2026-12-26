"""Reads the letters of a page from its picture, when the page has no text of its own (D-052).

The program is Tesseract, which is free and works without network. It can take one figure for
another, so what it reads always carries a mark. `spa.traineddata` is what it knows of Spanish:
the fast version of the Tesseract project, https://github.com/tesseract-ocr/tessdata_fast, with
the Apache 2.0 license.
"""

import os
from collections.abc import Iterable, Iterator
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from itertools import batched
from pathlib import Path
from statistics import fmean

import tesserocr
from tesserocr import RIL

LANGUAGE = Path(__file__).with_name("spa.traineddata")
DOTS_PER_INCH = 300  # with 200, twice as many figures are read wrong
SURE = 85  # of 100. Pages that a person reads well get 86 or more; blurred ones and drawings, less
# Of the width, at each side. The signature is often printed there from bottom to top, and the
# program reads it badly although the rest of the page is clear.
MARGIN = 0.1


@dataclass(frozen=True)
class Picture:
    """A page in greys, one byte for each dot."""

    dots: bytes
    width: int
    height: int
    line: int  # bytes from one line to the next


@dataclass(frozen=True)
class Seen:
    text: str
    body: str  # without what is printed in the side margins


def _look(picture: Picture) -> Seen | None:
    with tesserocr.PyTessBaseAPI(path=str(LANGUAGE.parent), lang=LANGUAGE.stem) as reader:
        reader.SetImageBytes(picture.dots, picture.width, picture.height, 1, picture.line)
        reader.SetSourceResolution(DOTS_PER_INCH)
        text = reader.GetUTF8Text().strip()
        if not text:
            return None
        body: list[str] = []
        sure: list[float] = []
        for word in tesserocr.iterate_level(reader.GetIterator(), RIL.WORD):
            left, _, right, _ = word.BoundingBox(RIL.WORD)
            if right > MARGIN * picture.width and left < (1 - MARGIN) * picture.width:
                body.append(word.GetUTF8Text(RIL.WORD))
                sure.append(word.Confidence(RIL.WORD))
        return Seen(text, " ".join(body)) if sure and fmean(sure) >= SURE else None


def recognise(pictures: Iterable[Picture]) -> Iterator[Seen | None]:
    """What each picture says, in order, or None if the program is not sure of it."""
    # A few at a time: a page takes 9 MB, and a document can have hundreds.
    workers = os.cpu_count() or 1
    with ThreadPoolExecutor(workers) as pool:
        for some in batched(pictures, workers):
            yield from pool.map(_look, some)
