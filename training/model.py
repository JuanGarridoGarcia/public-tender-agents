"""The price model (D-036, D-040): what it learns, and whether it beats the two rivals.

CatBoost gives the chance of a single bid, and LightGBM the discount and its range.

Usage: python -m training.model STORE/state [MODEL]

It learns and checks with the same months as training/rivals.py. The exam is not read (D-034).

training/results/model.json   its error, and the margin of its advantage over each rival
MODEL                         the folder with the two files that `tender_agents.forecast` reads
"""

import gzip
import json
import sys
from dataclasses import dataclass
from datetime import datetime
from itertools import pairwise
from pathlib import Path
from typing import Any

import lightgbm as lgb
import numpy as np
from catboost import CatBoostClassifier, FeaturesData, Pool

from tender_agents.forecast import NUMBERS, TOGETHER
from tender_agents.past import open_past
from tender_agents.prices import MOST, NOW, prepare
from tender_agents.titles import HINTS, Titles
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
from training.titles import learn_titles

RESULTS = Path(__file__).parent / "results" / "model.json"
# How many tenders each explanation is compared with (D-041).
USUAL = 40
# A group with fewer awards says too little about whether the range is right.
ENOUGH = 150

# How many awards a value needs to be told apart. The rest count as unknown.
NAMES = {
    "cpv2": 30, "cpv3": 30, "cpv5": 30, "buyer": 100, "buyer_type": 30, "region": 30,
    "contract_type": 30, "procedure": 30, "funding": 30, "urgency": 30, TOGETHER: 30,
}  # fmt: skip

ALWAYS = {"seed": 1, "deterministic": True, "force_row_wise": True, "verbose": -1}
# The best of 40 variants for each answer, chosen with the twelve months of adjustment. They were
# searched again with the hints of the title, and only the single bid changed (D-045).
# The chance of a single bid comes from CatBoost (D-040). Joining four names instead of three
# made a file twice as large that was right as many times.
SINGLE = {
    "iterations": 660, "depth": 7, "learning_rate": 0.06, "l2_leaf_reg": 30, "rsm": 0.8,
    "random_strength": 1, "bagging_temperature": 0, "max_ctr_complexity": 2,
    "one_hot_max_size": 25, "border_count": 64,
    "random_seed": 1, "verbose": False, "allow_writing_files": False,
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
    titles: Titles

    @classmethod
    def learn(cls, table: Table) -> tuple["Facts", Numbers]:
        """Also the numbers to learn from: there, no award has a hint that knew how it ended."""
        codes = {}
        for name, least in NAMES.items():
            values, times = np.unique(table[name], return_counts=True)
            codes[name] = {str(value): code for code, value in enumerate(values[times >= least])}
        titles, hints = learn_titles(table)
        facts = cls(codes, titles)
        return facts, facts._join(table, hints)

    def numbers(self, table: Table) -> Numbers:
        both = zip(table["title"], table["lot_title"], strict=True)
        return self._join(table, np.array([self.titles.hints(*titles) for titles in both]))

    def _join(self, table: Table, hints: Numbers) -> Numbers:
        names = {
            name: np.array([codes.get(value, np.nan) for value in table[name].tolist()], float)
            for name, codes in self.codes.items()
        }
        together = names.pop(TOGETHER)
        numbers = [np.log(table[n]) if n == "budget" else table[n] for n in NUMBERS]
        return np.column_stack([*names.values(), *numbers, hints, together])


# Only the range looks at the last fact. It did not help the two answers (D-038).
ANSWERS_USE = len(NAMES) - 1 + len(NUMBERS) + len(HINTS)


def as_written(table: Table, numbers: Numbers) -> FeaturesData:
    """The facts of the two answers for CatBoost, which takes the names without a code."""
    names = [table[name] for name in NAMES if name != TOGETHER]
    return FeaturesData(
        numbers[:, len(names) : ANSWERS_USE].astype(np.float32),
        np.char.encode(np.column_stack(names), "utf-8").astype(object),
    )


def grow_single(table: Table, numbers: Numbers) -> CatBoostClassifier:
    found = CatBoostClassifier(**SINGLE).fit(Pool(as_written(table, numbers), table["single"]))
    # It writes the date and a random name. Without them, the same model is the same file.
    written = found.get_metadata()
    for name in list(written.keys()):
        del written[name]
    return found


def grow(settings: dict[str, Any], facts: Numbers, answer: Numbers) -> lgb.Booster:
    known = ~np.isnan(answer)
    names = [*range(len(NAMES) - 1), *range(ANSWERS_USE, facts.shape[1])]
    data = lgb.Dataset(facts[known], answer[known], categorical_feature=names)
    return lgb.train(ALWAYS | settings, data)


def whole_points(share: Numbers, up: bool) -> Numbers:
    """The end of a range in whole points, always away from the middle."""
    points = 100 * np.clip(share, 0, MOST)
    return (np.ceil(points - 1e-6) if up else np.floor(points + 1e-6)) / 100


@dataclass(frozen=True)
class Model:
    """The two answers, and the range that is right eight times in ten (D-035)."""

    facts: Facts
    single: CatBoostClassifier  # None in the model that only corrects the range
    trees: dict[str, lgb.Booster]  # of the discount
    # How much each high end goes up: when the low end is 0 %, and when it is not.
    move: tuple[float, float] = (0, 0)
    usual: tuple[tuple[list[float], list[str]], ...] = ()

    @classmethod
    def learn(cls, table: Table, until: datetime = TUNE) -> "Model":
        """From what was known on a day, which is the first one that will be asked about."""
        # The high end is corrected with the last twelve months (D-035). It is measured with a
        # model that had not seen that year.
        cut = np.datetime64(until.replace(year=until.year - 1, tzinfo=None))
        before, after = (
            {name: column[rows] for name, column in table.items()}
            for rows in (table["day"] < cut, table["known_from"] >= cut)
        )
        old, numbers = Facts.learn(before)
        move = cls(old, None, _ends(numbers, before["discount"])).missing(
            old.numbers(after), after["discount"]
        )
        facts, numbers = Facts.learn(table)
        discount = table["discount"]
        middle = {"middle": grow(MIDDLE, numbers[:, :ANSWERS_USE], discount)}
        single = grow_single(table, numbers)
        return cls(facts, single, middle | _ends(numbers, discount), move, _usual(facts, table))

    def guess(self, table: Table) -> Guess:
        numbers = self.facts.numbers(table)
        single = self.single.predict_proba(as_written(table, numbers))[:, 1]
        middle = self._say("middle", numbers)
        low, high = self.ends(numbers, self.move)
        # They are different trees, and one time in 1,600 the middle fell outside the range.
        return Guess(single, low, np.clip(middle, low, high), high)

    def ends(self, numbers: Numbers, move: tuple[float, float]) -> tuple[Numbers, Numbers]:
        """When the low end is 0 %, all the misses are left above."""
        low = whole_points(self._say("low", numbers), up=False)
        five = whole_points(self._say("one_in_five", numbers) + move[0], up=True)
        ten = whole_points(self._say("one_in_ten", numbers) + move[1], up=True)
        return low, np.where(low == 0, five, ten)

    def missing(self, numbers: Numbers, discount: Numbers) -> tuple[float, float]:
        """How much each high end has to go up to be passed as many times as it says."""
        real = ~np.isnan(discount)
        numbers, discount = numbers[real], discount[real]
        low = whole_points(self._say("low", numbers), up=False)
        found = []
        for name, chosen, goal in (
            ("one_in_five", low == 0, 0.2),
            ("one_in_ten", low > 0, 0.1),
        ):
            if not chosen.any():
                found.append(0.0)  # no award to measure it with
                continue
            said = self._say(name, numbers)[chosen]
            for move in np.arange(-0.05, 0.5, 0.0025):
                over = discount[chosen] > whole_points(said + move, up=True) + 1e-9
                if np.mean(over) <= goal:
                    found.append(float(move))
                    break
            else:
                raise ValueError(f"{name} is too far from what happened")
        return found[0], found[1]

    def save(self, folder: Path) -> None:
        folder.mkdir(exist_ok=True)
        self.single.save_model(str(folder / "single.cbm"))
        saved = {
            "codes": self.facts.codes,
            "titles": vars(self.facts.titles),
            "move": self.move,
            "usual": self.usual,
            "trees": {name: _flat(trees) for name, trees in self.trees.items()},
        }
        # Without the date, the same model is always the same file.
        (folder / "discount.json.gz").write_bytes(
            gzip.compress(json.dumps(saved).encode(), mtime=0)
        )

    def _say(self, name: str, numbers: Numbers) -> Numbers:
        trees = self.trees[name]
        return np.asarray(trees.predict(numbers[:, : trees.num_feature()]))


def _usual(facts: Facts, table: Table) -> tuple[tuple[list[float], list[str]], ...]:
    """Some tenders of IT, drawn from what was learnt, as `tender_agents.forecast.Facts`."""
    computing = np.flatnonzero(table["it"] == 1)
    chosen = np.random.default_rng(0).permutation(computing)[:USUAL]
    some = {name: column[chosen] for name, column in table.items()}
    names = np.column_stack([some[name] for name in NAMES if name != TOGETHER])
    return tuple(zip(facts.numbers(some).tolist(), names.tolist(), strict=True))


def _ends(numbers: Numbers, discount: Numbers) -> dict[str, lgb.Booster]:
    """One winner in ten has a smaller discount than the first, and so on."""
    parts = {"low": 0.1, "one_in_five": 0.8, "one_in_ten": 0.9}
    return {name: grow(END | {"alpha": x}, numbers, discount) for name, x in parts.items()}


def _flat(trees: lgb.Booster) -> dict[str, list[Any]]:
    """The trees one after another, as `tender_agents.forecast.Trees` reads them."""
    flat: dict[str, list[Any]] = {
        name: [] for name in ("starts", "fact", "kind", "limit", "left", "right", "ends", "lists")
    }
    for text in trees.model_to_string().split("\nTree=")[1:]:
        lines = text.split("end of trees")[0].splitlines()
        tree = dict(line.split("=", 1) for line in lines if "=" in line)

        def numbers(name: str, tree: dict[str, str] = tree) -> list[float]:
            return [float(x) for x in tree.get(name, "").split()]

        first, end, lists = len(flat["fact"]), len(flat["ends"]), len(flat["lists"])
        kinds = [int(x) for x in numbers("decision_type")]
        flat["starts"].append(first if kinds else ~end)  # a tree can have no questions
        flat["fact"] += [int(x) for x in numbers("split_feature")]
        flat["kind"] += kinds
        flat["limit"] += [
            x + lists if kind & 1 else x
            for x, kind in zip(numbers("threshold"), kinds, strict=True)
        ]
        for side in ("left", "right"):
            places = [int(x) for x in numbers(f"{side}_child")]
            flat[side] += [x + first if x >= 0 else x - end for x in places]
        flat["ends"] += numbers("leaf_value")
        words = [int(x) for x in numbers("cat_threshold")]
        limits = [int(x) for x in numbers("cat_boundaries")]
        for start, stop in pairwise(limits):
            flat["lists"].append(f"{sum(w << 32 * i for i, w in enumerate(words[start:stop])):x}")
    return flat


def advantage(real: Table, guesses: dict[str, Guess]) -> dict[str, dict[str, Any]]:
    """How much more each rival misses than the model, with 95 % of confidence."""
    found: dict[str, dict[str, Any]] = {}
    ours = errors(real, guesses["model"])
    for who, chosen in {"all": np.ones(len(real["it"]), bool), "IT": real["it"] == 1}.items():
        found[who] = {
            name: {
                answer: margin((error - ours[answer])[chosen], real["tender"][chosen])
                for answer, error in errors(real, guesses[name]).items()
            }
            for name in RIVALS
        }
    return found


def groups(real: Table, guess: Guess) -> dict[str, dict[str, dict[str, Any]]]:
    """Whether the model is right in each kind of IT tender, and not only on average."""
    earlier = np.digitize(real["earlier_bids"], (2, 4))  # a mean, if it had lots
    budget = np.digitize(real["budget"], (40_000, 140_000, 500_000, 2_000_000))
    limits = ("under 40,000", "40,000 to 140,000", "140,000 to 500,000", "500,000 to 2 million")
    kinds = {
        "buyer": np.where(real["buyer_type"] == "3", "local", "not local"),
        "region": np.array([region[:4] for region in real["region"]]),
        "budget": np.array([*limits, "over 2 million"])[budget],
        "lots": np.where(real["has_lots"] == 1, "with lots", "without lots"),
        "earlier contract": np.where(
            np.isnan(real["earlier_bids"]),
            "none",
            np.array(["under 2 bids", "2 to 4 bids", "4 bids or more"])[earlier],
        ),
    }
    inside = np.where(
        np.isnan(real["discount"]),
        np.nan,
        (real["discount"] >= guess.low) & (real["discount"] <= guess.high),
    )
    found: dict[str, dict[str, dict[str, Any]]] = {kind: {} for kind in kinds}
    for kind, values in kinds.items():
        for value in np.unique(values):
            chosen = (values == value) & (real["it"] == 1)
            if (~np.isnan(real["discount"][chosen])).sum() < ENOUGH:
                continue
            found[kind][str(value)] = {
                "awards": int(chosen.sum()),
                "discount": float(np.nanmean(errors(real, guess)["discount"][chosen])),
                "inside the range": float(np.nanmean(inside[chosen])),
                "margin": margin(inside[chosen], real["tender"][chosen]),
                "single said": float(guess.single[chosen].mean()),
                "single real": float(real["single"][chosen].mean()),
            }
    return found


def measure(trained: Model, learn: Table, ask: Table) -> tuple[dict[str, Guess], dict[str, Any]]:
    """What the model and its rivals say of some tenders, and how much each one misses."""
    guesses = {name: rival(learn, ask) for name, rival in RIVALS.items()}
    guesses["model"] = trained.guess(ask)
    found = compare(learn, ask, guesses) | {"advantage": advantage(ask, guesses)}
    return guesses, found | {"groups": groups(ask, guesses["model"])}


def main(store: str, model: str | None = None) -> None:
    with open_past(Path(store)) as db:
        prepare(db)
        learn, ask = read(db, LEARN, TUNE, TUNE), read(db, TUNE, EXAM, NOW)
    trained = Model.learn(learn)
    _, found = measure(trained, learn, ask)
    RESULTS.write_text(json.dumps(found, indent=1, default=float) + "\n")
    if model:
        trained.save(Path(model))


if __name__ == "__main__":
    main(*sys.argv[1:3])
