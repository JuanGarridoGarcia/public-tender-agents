"""Whether the table of the card counts well each kind of IT tender."""

import math
from collections import defaultdict
from statistics import fmean
from typing import Any

import numpy as np
import pytest

from tests.training.conftest import some
from training import model
from training.rivals import Guess, Table


def kinds(row: dict[str, Any]) -> dict[str, str]:
    """The group of an award in each part of the table, as a person would say it."""
    budget, earlier = row["budget"], row["earlier_bids"]
    if budget < 40_000:
        size = "under 40,000"
    elif budget < 140_000:
        size = "40,000 to 140,000"
    elif budget < 500_000:
        size = "140,000 to 500,000"
    else:
        size = "500,000 to 2 million" if budget < 2_000_000 else "over 2 million"
    if math.isnan(earlier):
        before = "none"
    elif earlier < 2:
        before = "under 2 bids"
    else:
        before = "2 to 4 bids" if earlier < 4 else "4 bids or more"
    return {
        "buyer": "local" if row["buyer_type"] == "3" else "not local",
        "region": row["region"][:4],
        "budget": size,
        "lots": "with lots" if row["has_lots"] else "without lots",
        "earlier contract": before,
    }


# T3.20
@pytest.mark.parametrize("enough", range(6, 16))
def test_each_kind_of_tender_is_well_counted(
    enough: int, learn: Table, ask: Table, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(model, "ENOUGH", enough)
    real = {name: np.concatenate([learn[name], ask[name]]) for name in learn}
    # The limits of the groups, in some of the real awards.
    computing = np.flatnonzero(real["it"] == 1)
    for name, limits in (
        ("budget", (40_000, 140_000, 500_000, 2_000_000)),
        ("earlier_bids", (1.5, 2, 3.5, 4)),
    ):
        real[name][computing[:40]] = np.resize(limits, 40)
    # An impossible discount is left empty (D-033), and none of these awards of IT had one.
    real["discount"][computing[::7]] = np.nan
    draw = np.random.default_rng(0)
    single, middle, up = draw.random((3, len(real["it"])))
    # The winner is sometimes exactly at one of the two ends.
    known = np.nan_to_num(real["discount"], nan=0.3)
    low = np.where(up < 0.2, known, middle / 4)
    high = np.where(up > 0.8, known, low + up / 4)
    guess = Guess(single, low, middle, high)

    expected: Any = defaultdict(lambda: defaultdict(list))
    for i in computing:
        row = {name: column[i] for name, column in real.items()}
        for kind, value in kinds(row).items():
            expected[kind][value].append(i)
    found = model.groups(real, guess)
    assert found.keys() == expected.keys()
    left_out = 0
    for kind, values in expected.items():
        for value, places in values.items():
            with_discount = [i for i in places if not math.isnan(real["discount"][i])]
            if len(with_discount) < enough:
                left_out += 1
                assert value not in found[kind], (kind, value)
                continue
            group = found[kind].pop(value)
            right = [low[i] <= real["discount"][i] <= high[i] for i in with_discount]
            missed = [100 * abs(real["discount"][i] - middle[i]) for i in with_discount]
            assert group["awards"] == len(places)
            assert group["inside the range"] == pytest.approx(fmean(right))
            assert group["discount"] == pytest.approx(fmean(missed))
            assert group["single said"] == pytest.approx(fmean(single[i] for i in places))
            assert group["single real"] == pytest.approx(fmean(real["single"][i] for i in places))
            assert group["margin"][0] <= group["inside the range"] <= group["margin"][1]
        assert not found[kind], "a group that does not exist"
    assert left_out, "every group was large enough"

    others = real["it"] != 1
    nobody = model.groups(some(real, others), Guess(*(x[others] for x in vars(guess).values())))
    assert not any(nobody.values())
