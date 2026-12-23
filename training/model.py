"""The price model (D-036): what LightGBM learns, and whether it beats the two rivals.

Usage: python -m training.model STORE/state

It learns and checks with the same months as training/rivals.py. The exam is not read (D-034).

training/results/model.json   its error, and the margin of its advantage over each rival
"""

import json
import sys
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import lightgbm as lgb
import numpy as np

from tender_agents.past import open_past
from tender_agents.prices import MOST, NOW, prepare
from training.rivals import (
    EXAM,
    LEARN,
    RIVALS,
    TUNE,
    Guess,
    Numbers,
    Table,
    compare,
    errors,
    margin,
    read,
)

RESULTS = Path(__file__).parent / "results" / "model.json"
# The high end is corrected with the last twelve months of what is learnt (D-035).
YEAR_BEFORE = datetime(2023, 6, 1, tzinfo=UTC)

# How many awards a value needs to be told apart. The rest count as unknown.
NAMES = {
    "cpv2": 30, "cpv3": 30, "cpv5": 30, "buyer": 100, "buyer_type": 30, "region": 30,
    "contract_type": 30, "procedure": 30, "funding": 30, "urgency": 30,
}  # fmt: skip
NUMBERS = (
    "budget", "days", "has_lots", "over_threshold", "month", "price_weight",
    "sector_discount", "sector_single", "sector_awards",
    "buyer_discount", "buyer_single", "buyer_awards", "earlier_bids", "earlier_discount",
)  # fmt: skip

ALWAYS = {"seed": 1, "deterministic": True, "force_row_wise": True, "verbose": -1}
# The best of 40 variants for each answer, chosen with the twelve months of adjustment.
SINGLE = {
    "objective": "binary", "num_iterations": 215, "num_leaves": 127, "min_data_in_leaf": 300,
    "learning_rate": 0.08, "feature_fraction": 0.8, "bagging_fraction": 0.8, "bagging_freq": 1,
    "lambda_l2": 50, "cat_smooth": 200, "cat_l2": 50, "max_cat_threshold": 32,
}  # fmt: skip
MIDDLE = {
    "objective": "quantile", "alpha": 0.5, "num_iterations": 812, "num_leaves": 127,
    "min_data_in_leaf": 300, "learning_rate": 0.08, "feature_fraction": 0.4,
    "bagging_fraction": 0.8, "bagging_freq": 1,
    "lambda_l2": 50, "cat_smooth": 10, "cat_l2": 10, "max_cat_threshold": 64,
}  # fmt: skip
# The ends of the range come from a calmer model: the other one was too sure of itself.
END = MIDDLE | {
    "num_iterations": 300, "num_leaves": 31, "min_data_in_leaf": 1000, "learning_rate": 0.05,
}  # fmt: skip


@dataclass(frozen=True)
class Facts:
    """How the facts of a tender become numbers. The names seen when learning get a code."""

    codes: dict[str, dict[str, int]]

    @classmethod
    def learn(cls, table: Table) -> "Facts":
        codes = {}
        for name, least in NAMES.items():
            values, times = np.unique(table[name], return_counts=True)
            codes[name] = {str(value): code for code, value in enumerate(values[times >= least])}
        return cls(codes)

    def numbers(self, table: Table) -> Numbers:
        columns = [
            np.array([codes.get(value, np.nan) for value in table[name].tolist()], float)
            for name, codes in self.codes.items()
        ]
        columns += [np.log(table[n]) if n == "budget" else table[n] for n in NUMBERS]
        return np.column_stack(columns)


def grow(settings: dict[str, Any], facts: Numbers, answer: Numbers) -> lgb.Booster:
    known = ~np.isnan(answer)
    data = lgb.Dataset(facts[known], answer[known], categorical_feature=list(range(len(NAMES))))
    return lgb.train(ALWAYS | settings, data)


def whole_points(share: Numbers, up: bool) -> Numbers:
    """The end of a range in whole points, always away from the middle."""
    points = 100 * np.clip(share, 0, MOST)
    return (np.ceil(points - 1e-6) if up else np.floor(points + 1e-6)) / 100


@dataclass(frozen=True)
class Ends:
    """The range that is right eight times in ten (D-035)."""

    low: lgb.Booster  # one winner in ten has a smaller discount
    one_in_five: lgb.Booster  # one in five has a larger one
    one_in_ten: lgb.Booster

    @classmethod
    def learn(cls, facts: Numbers, discount: Numbers) -> "Ends":
        return cls(*(grow(END | {"alpha": part}, facts, discount) for part in (0.1, 0.8, 0.9)))

    def of(self, facts: Numbers, move: tuple[float, float] = (0, 0)) -> tuple[Numbers, Numbers]:
        """When the low end is 0 %, all the misses are left above."""
        low = whole_points(np.asarray(self.low.predict(facts)), up=False)
        five = whole_points(np.asarray(self.one_in_five.predict(facts)) + move[0], up=True)
        ten = whole_points(np.asarray(self.one_in_ten.predict(facts)) + move[1], up=True)
        return low, np.where(low == 0, five, ten)

    def missing(self, facts: Numbers, discount: Numbers) -> tuple[float, float]:
        """How much each high end has to go up to be passed as many times as it says."""
        real = ~np.isnan(discount)
        facts, discount = facts[real], discount[real]
        found = []
        for from_zero, goal in ((True, 0.2), (False, 0.1)):
            for move in np.arange(-0.05, 0.2, 0.0025):
                low, high = self.of(facts, (move, move))
                chosen = (low == 0) == from_zero
                if np.mean(discount[chosen] > high[chosen] + 1e-9) <= goal:
                    found.append(float(move))
                    break
            else:
                raise ValueError("the high end is too far from what happened")
        return found[0], found[1]


def lightgbm(learn: Table, ask: Table) -> Guess:
    coder = Facts.learn(learn)
    known, asked = coder.numbers(learn), coder.numbers(ask)
    # The correction is measured with a model that had not seen that year.
    cut = np.datetime64(YEAR_BEFORE.replace(tzinfo=None))
    before, after = learn["day"] < cut, learn["known_from"] >= cut
    move = Ends.learn(known[before], learn["discount"][before]).missing(
        known[after], learn["discount"][after]
    )
    low, high = Ends.learn(known, learn["discount"]).of(asked, move)
    single = np.asarray(grow(SINGLE, known, learn["single"]).predict(asked))
    middle = np.asarray(grow(MIDDLE, known, learn["discount"]).predict(asked))
    return Guess(single, low, np.clip(middle, 0, MOST), high)


def main(store: str) -> None:
    with open_past(Path(store)) as db:
        prepare(db)
        learn, ask = read(db, LEARN, TUNE, TUNE), read(db, TUNE, EXAM, NOW)
    guesses = {name: rival(learn, ask) for name, rival in RIVALS.items()}
    guesses["lightgbm"] = lightgbm(learn, ask)
    found = compare(learn, ask, guesses)
    ours = errors(ask, guesses["lightgbm"])
    for who, chosen in {"all": np.ones(len(ask["it"]), bool), "IT": ask["it"] == 1}.items():
        found[who]["advantage"] = {
            name: {
                answer: margin((error - ours[answer])[chosen], ask["tender"][chosen])
                for answer, error in errors(ask, guesses[name]).items()
            }
            for name in RIVALS
        }
    RESULTS.write_text(json.dumps(found, indent=1, default=float) + "\n")


if __name__ == "__main__":
    main(*sys.argv[1:2])
