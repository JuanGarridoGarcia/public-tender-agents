"""What the words of a title suggest about the bids and the discount (D-039).

A linear regression learns outside the image (`training/titles.py`) how much each word adds or
takes. Here the words of a title are added. It is a hint for the price model and not an answer:
the sum does not understand the sentence.
"""

import math
import re
import unicodedata
from collections.abc import Mapping
from itertools import pairwise
from typing import Any

# The hints, in the order in which they are saved: the discount, the chance of a single bid, and
# the logarithm of the number of bids.
HINTS = ("title_discount", "title_single", "title_bids")
# Between the title of the tender and the one of the lot.
LOT = "|"


def words(title: str | None, lot_title: str | None) -> list[str]:
    """The words and the pairs of words, once each. Without accents, numbers or single letters."""
    found = [*_plain(title), LOT, *_plain(lot_title)]
    pairs = [f"{one} {two}" for one, two in pairwise(found)]
    return list(dict.fromkeys(found + pairs))


def _plain(text: str | None) -> list[str]:
    letters = unicodedata.normalize("NFKD", (text or "").lower())
    return re.findall("[a-z]{2,}", "".join(x for x in letters if not unicodedata.combining(x)))


class Titles:
    """How rare each word is, and how much it adds to each hint."""

    def __init__(self, saved: Mapping[str, Any]) -> None:
        self.base: list[float] = saved["base"]
        self.words: dict[str, list[float]] = saved["words"]

    def hints(self, title: str | None, lot_title: str | None) -> list[float]:
        known = [self.words[word] for word in words(title, lot_title) if word in self.words]
        # A long title does not say more than a short one: its words share the same weight.
        size = math.sqrt(sum(rare * rare for rare, *_ in known)) or 1
        # Rounded, so that the order of the sum does not matter.
        return [
            round(base + sum(rare * adds[i] for rare, *adds in known) / size, 4)
            for i, base in enumerate(self.base)
        ]
