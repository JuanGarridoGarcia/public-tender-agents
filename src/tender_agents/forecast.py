"""What the price model says about a tender, without the libraries that trained it.

The chance of a single bid is asked to the engine of CatBoost (`engine.py`, D-040). The discount
and its range are read here (D-037): LightGBM learns
outside the image (`training/model.py`) and leaves a file with its trees. Each tree is a chain of
questions that ends in a number, and the answer of a model is the sum of all of them. So here it
is enough to follow the questions and add. A test checks that both say the same as the libraries.
"""

import gzip
import json
import math
from array import array
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from tender_agents.engine import LIBRARY, Engine
from tender_agents.prices import MOST
from tender_agents.titles import Titles

# The names, in the order in which the model learns them, and the numbers, which go after them.
NAMES = (
    "cpv2", "cpv3", "cpv5", "buyer", "buyer_type", "region", "contract_type", "procedure",
    "funding", "urgency",
)  # fmt: skip
NUMBERS = (
    "budget", "days", "has_lots", "over_threshold", "month", "price_weight",
    "sector_discount", "sector_single", "sector_awards",
    "buyer_discount", "buyer_single", "buyer_awards", "earlier_bids", "earlier_discount",
)  # fmt: skip
# What only the range uses (D-038). It goes after all the others.
TOGETHER = "buyer_and_sector"
# How the file writes an empty name: it is one more value, and the model learns from it.
EMPTY = "none"

# What LightGBM writes about each question, in the bits of one number.
_IS_LIST, _EMPTY_GOES_LEFT, _HAS_EMPTY = 1, 2, 8


@dataclass(frozen=True)
class Forecast:
    """The chance of a single bid, and the winning discount. They are shares, from 0 to 1."""

    single: float
    low: float  # the range is right eight times in ten (D-035)
    middle: float
    high: float


class Trees:
    """All the trees of a model, one after another. A negative place is the end of a branch."""

    def __init__(self, saved: Mapping[str, Any]) -> None:
        self.starts: array[int] = array("i", saved["starts"])
        self.fact: array[int] = array("b", saved["fact"])
        self.kind: array[int] = array("b", saved["kind"])
        self.limit: array[float] = array("d", saved["limit"])
        self.left: array[int] = array("i", saved["left"])
        self.right: array[int] = array("i", saved["right"])
        self.ends: array[float] = array("d", saved["ends"])
        # The list of codes of a question is a number whose bits are the codes that it has.
        self.lists: list[int] = [int(codes, 16) for codes in saved["lists"]]

    def add(self, facts: Sequence[float]) -> float:
        total = 0.0
        for place in self.starts:
            while place >= 0:
                side = self.left if self._goes_left(place, facts[self.fact[place]]) else self.right
                place = side[place]
            total += self.ends[~place]
        return total

    def _goes_left(self, place: int, value: float) -> bool:
        kind, limit = self.kind[place], self.limit[place]
        if kind & _IS_LIST:
            return not math.isnan(value) and bool(self.lists[int(limit)] >> int(value) & 1)
        if math.isnan(value):
            if kind & _HAS_EMPTY:
                return bool(kind & _EMPTY_GOES_LEFT)
            value = 0.0  # as LightGBM does when nothing was empty while it learnt
        return value <= limit


def whole_points(share: float, up: bool) -> float:
    """The end of a range in whole points, always away from the middle."""
    points = 100 * min(max(share, 0), MOST)
    return (math.ceil(points - 1e-6) if up else math.floor(points + 1e-6)) / 100


@dataclass(frozen=True)
class Facts:
    """What the models look at. CatBoost takes the names as they are written."""

    numbers: list[float]  # the code of each name, the numbers, the hints of the title, TOGETHER
    names: list[str]


class PriceModel:
    def __init__(self, folder: Path, library: Path = LIBRARY) -> None:
        self.engine = Engine(folder / "single.cbm", library)
        saved = json.loads(gzip.decompress((folder / "discount.json.gz").read_bytes()))
        self.codes: dict[str, dict[str, int]] = saved["codes"]
        self.titles = Titles(saved["titles"])
        self.move: list[float] = saved["move"]
        self.trees = {name: Trees(trees) for name, trees in saved["trees"].items()}
        # Some real tenders of IT, which every explanation is compared with (D-041).
        self.usual = [Facts(numbers, names) for numbers, names in saved["usual"]]

    def facts(self, example: Mapping[str, Any]) -> Facts:
        """The numbers of a row of the table `examples` (`prices.py`)."""
        if not example["budget"] or not 0 < example["budget"] < math.inf:
            raise ValueError("the price model needs a budget over zero")
        names = {
            name: str(EMPTY if example[name] is None else example[name]) for name in self.codes
        }
        found = {name: float(self.codes[name].get(x, math.nan)) for name, x in names.items()}
        together = found.pop(TOGETHER)
        numbers = list(found.values())
        for name in NUMBERS:
            value = math.nan if example[name] is None else float(example[name])
            numbers.append(math.log(value) if name == "budget" else value)
        numbers += [*self.titles.hints(example["title"], example["lot_title"]), together]
        return Facts(numbers, [names[name] for name in found])

    def single(self, facts: Facts) -> float:
        """The chance of a single bid."""
        # It does not look at the last number, which is only for the range.
        added = self.engine.ask(facts.numbers[len(facts.names) : -1], facts.names)
        return 1 / (1 + math.exp(-added))

    def middle(self, facts: Facts) -> float:
        """The middle of the discount, which can still be out of its range."""
        return self.trees["middle"].add(facts.numbers)

    def forecast(self, example: Mapping[str, Any]) -> Forecast:
        facts = self.facts(example)
        said = {name: self.trees[name].add(facts.numbers) for name in self.trees}
        low = whole_points(said["low"], up=False)
        # When the low end is 0 %, all the misses are left above.
        end = said["one_in_five"] + self.move[0] if low == 0 else said["one_in_ten"] + self.move[1]
        high = whole_points(end, up=True)
        # They are different trees, and one time in 1,600 the middle fell outside the range.
        middle = min(max(said["middle"], low), high)
        return Forecast(self.single(facts), low, middle, high)
