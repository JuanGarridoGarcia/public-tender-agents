"""Why the price model says what it says about a tender (D-041).

The facts go in six groups. Each group is changed for the one of other real tenders, in all the
combinations, and what the answer moves is shared among the groups (Shapley values). So it is a sum
that starts in what the model says of those tenders and ends in what it says of this one.

It explains the model and not the market: a reason here is not a cause.
"""

from collections.abc import Mapping
from dataclasses import dataclass
from itertools import combinations
from math import comb
from statistics import fmean as mean
from typing import Any

from tender_agents.forecast import NAMES, NUMBERS, TOGETHER, Facts, Forecast, PriceModel
from tender_agents.titles import HINTS

GROUPS = {
    "title": HINTS,
    "buyer": (
        "buyer", "buyer_type", "region", "buyer_discount", "buyer_single", "buyer_awards",
    ),
    "purchase": (
        "cpv2", "cpv3", "cpv5", "sector_discount", "sector_single", "sector_awards", TOGETHER,
    ),
    "earlier contract": ("earlier_bids", "earlier_discount"),
    "size and dates": ("budget", "days", "has_lots", "month"),
    "rules": (
        "contract_type", "procedure", "over_threshold", "price_weight", "funding", "urgency",
    ),
}  # fmt: skip
# Where each fact is in `Facts.numbers`. The names are in the same place in `Facts.names`.
PLACE = {name: i for i, name in enumerate((*NAMES, *NUMBERS, *HINTS, TOGETHER))}


@dataclass(frozen=True)
class Effect:
    """Shares, from -1 to 1, that are added to each answer."""

    single: float
    discount: float


@dataclass(frozen=True)
class Explanation:
    forecast: Forecast
    start: Effect  # what the model says on average of the tenders it is compared with
    groups: dict[str, Effect]
    # The middle of the discount cannot leave its range. It is almost always zero.
    range: float
    # What each known word adds to the two hints of the title. It is not on the scale of the answer.
    words: dict[str, Effect]


def explain(model: PriceModel, example: Mapping[str, Any]) -> Explanation:
    """It takes a few seconds: the model answers 64 times for each tender it is compared with."""
    forecast, here = model.forecast(example), model.facts(example)
    names, said = list(GROUPS), {}
    for size in range(len(names) + 1):
        for chosen in combinations(names, size):
            own = {PLACE[fact] for name in chosen for fact in GROUPS[name]}
            mixed = [_mix(here, other, own) for other in model.usual]
            said[frozenset(chosen)] = Effect(
                mean(map(model.single, mixed)), mean(map(model.middle, mixed))
            )
    groups = {}
    for name in names:
        single = discount = 0.0
        for without in (some for some in said if name not in some):
            weight = 1 / (len(names) * comb(len(names) - 1, len(without)))
            before, after = said[without], said[without | {name}]
            single += weight * (after.single - before.single)
            discount += weight * (after.discount - before.discount)
        groups[name] = Effect(single, discount)
    words = model.titles.weights(example["title"], example["lot_title"])
    return Explanation(
        forecast,
        start=said[frozenset()],
        groups=groups,
        range=forecast.middle - said[frozenset(names)].discount,
        words={word: Effect(single, discount) for word, (discount, single, _) in words.items()},
    )


def _mix(here: Facts, other: Facts, own: set[int]) -> Facts:
    """The facts of this tender in some places, and the ones of another in the rest."""
    return Facts(
        [
            x if i in own else y
            for i, (x, y) in enumerate(zip(here.numbers, other.numbers, strict=True))
        ],
        [
            x if i in own else y
            for i, (x, y) in enumerate(zip(here.names, other.names, strict=True))
        ],
    )
