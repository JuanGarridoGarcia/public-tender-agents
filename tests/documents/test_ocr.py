"""The pages that are read from their picture, and those where the program is not sure (D-052)."""

import gc
import os
import re
import weakref
from collections import Counter
from pathlib import Path
from unicodedata import category

import pytest

from tender_agents import pdf
from tender_agents.ocr import Picture
from tender_agents.pdf import read_document
from tests.documents.pages import ANNOUNCEMENT, STAMP, make

FACTS = ["030/26-AF", "13 de enero de 2027", "11 de diciembre de 2026"]  # one on each page
LEAST = 0.9  # of the words. These photos give 0.94 or more


def share_of_words(text: str, original: str) -> float:
    """How many words of the original page are in the text."""
    expected = Counter(re.findall(r"\w+", original.lower()))
    found = Counter(re.findall(r"\w+", text.lower()))
    return (expected & found).total() / expected.total()


# T4.5
@pytest.mark.parametrize(
    "kind",
    [
        "photo",
        "photo with a stamp",
        "photo signed on the left",
        "photo signed on the right",
        "many photos",
        "giant photos",
    ],
)
def test_a_photographed_page_is_read_in_its_place_with_a_mark(
    kind: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(os, "cpu_count", lambda: 2)  # so three pages do not fit in one round
    originals = [page.text for page in read_document(ANNOUNCEMENT)]
    pages = read_document(make(kind, tmp_path))
    assert len(pages) == (9 if kind == "many photos" else 3)
    for index, page in enumerate(pages):
        assert (page.number, page.recognised, page.unread) == (index + 1, True, False)
        assert share_of_words(page.text, originals[index % 3]) >= LEAST, page.number
        found = [fact in " ".join(page.text.split()) for fact in FACTS]
        assert found == [place == index % 3 for place in range(3)], page.number
        # What had its own text keeps it as it was: there the figures are right.
        if kind == "photo with a stamp":
            assert page.text.splitlines()[:4] == [STAMP] * 4


# T4.5
def test_the_pages_that_had_text_do_not_change(tmp_path: Path) -> None:
    before, after = read_document(ANNOUNCEMENT), read_document(make("one photo", tmp_path))
    assert not any(page.recognised for page in before)
    assert [page.recognised for page in after] == [False, True, False]
    assert (after[0], after[2]) == (before[0], before[2])
    assert share_of_words(after[1].text, before[1].text) >= LEAST


# T4.5
def test_the_codes_of_a_page_do_not_mix_with_what_is_seen(tmp_path: Path) -> None:
    [page] = read_document(make("photo with codes", tmp_path))
    assert page.recognised
    assert FACTS[0] in page.text
    assert not [letter for letter in page.text if category(letter) == "Cc" and letter != "\n"]


# T4.6
@pytest.mark.parametrize(
    "kind",
    [
        "blurred photo",
        "photo upside down",
        "dirty photo",
        "photo that is only noise",
        "photo with a clean heading",
        "drawn letters",
        "signed drawing",
    ],
)
def test_a_page_that_is_not_sure_stays_unread_and_without_text(kind: str, tmp_path: Path) -> None:
    pages = read_document(make(kind, tmp_path))
    assert [(page.unread, page.recognised, page.text) for page in pages] == [(True, False, "")] * 3


# T4.7
def test_a_long_document_is_looked_at_a_few_pages_at_a_time(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    alive: list[weakref.ref[Picture]] = []
    most = 0

    class Watched(Picture):
        def __init__(self, dots: bytes, width: int, height: int, line: int) -> None:
            nonlocal most
            super().__init__(dots, width, height, line)
            alive.append(weakref.ref(self))
            gc.collect()
            most = max(most, sum(picture() is not None for picture in alive))

    monkeypatch.setattr(pdf, "Picture", Watched)
    monkeypatch.setattr(os, "cpu_count", lambda: 2)
    read_document(make("many photos", tmp_path))
    assert len(alive) == 9
    assert most <= 2 * 2  # those being read, and the next ones


# T4.7
def test_the_picture_of_a_giant_sheet_is_reduced(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    sizes: list[int] = []

    class Watched(Picture):
        def __init__(self, dots: bytes, width: int, height: int, line: int) -> None:
            super().__init__(dots, width, height, line)
            sizes.append(len(dots))

    monkeypatch.setattr(pdf, "Picture", Watched)
    read_document(make("giant photos", tmp_path))
    assert len(sizes) == 3
    assert max(sizes) <= 5000 * 5000  # a normal page takes 9 million; this one asked for 3,500
