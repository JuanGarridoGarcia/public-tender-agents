"""The two simple rivals that the price model has to beat (D-032), and how they are compared.

Usage: python -m training.rivals STORE/state

It learns from what was known before June 2024 and checks with the twelve months after it. The
months of the exam, from June 2025 on, are not read here (D-034).

training/results/rivals.json   the error of each rival, with all the sectors and only with IT
"""

import json
import sys
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import numpy as np
import numpy.typing as npt
from scipy import sparse
from sklearn.linear_model import LogisticRegression, SGDRegressor
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from tender_agents.past import Database, open_past
from tender_agents.prices import MOST, NOW, answered, prepare
from training.titles import learn_titles

LEARN = datetime(2021, 1, 1, tzinfo=UTC)
TUNE = datetime(2024, 6, 1, tzinfo=UTC)
EXAM = datetime(2025, 6, 1, tzinfo=UTC)
AFTER = datetime(2026, 6, 1, tzinfo=UTC)  # the second exam, with a model that is already fixed
RESULTS = Path(__file__).parent / "results" / "rivals.json"

type Numbers = npt.NDArray[np.float64]
type Table = dict[str, npt.NDArray[Any]]

NAMES = ("cpv2", "cpv3", "cpv5", "buyer", "buyer_type", "region", "contract_type", "procedure")
# How much the earlier contract of the buyer says about a single bid, next to the usual shares.
EARLIER = 0.2


@dataclass(frozen=True)
class Guess:
    """What is said about each tender: the chance of a single bid, and the discount."""

    single: Numbers
    low: Numbers  # one winner in ten has a smaller discount
    middle: Numbers
    high: Numbers  # and one in ten a larger one


def read(
    db: Database, since: datetime, until: datetime, moment: datetime, last: datetime = EXAM
) -> Table:
    """The awards of the tenders published in those months, as they were known at a moment.

    Only `training/exam.py` and `training/latest.py` change the last day.
    """
    if until > last:
        raise ValueError("these months are the exam, which is opened once and at the end (D-034)")
    return _table(answered(db, since, until, moment))


def waiting(db: Database, since: datetime, until: datetime) -> tuple[Table, int]:
    """The IT tenders and lots of those months that have no winner yet, and how many have one.

    An award counts even if it is not used to learn, for example with several winners.
    """
    asked = "FROM examples e WHERE it AND e.known_from >= $since AND e.known_from < $until"
    won = """(SELECT 1 FROM awards a WHERE a.tender = e.tender
        AND (coalesce(len(a.lots), 0) = 0 OR e.lot IS NULL OR list_contains(a.lots, e.lot)))"""
    days = {"since": since, "until": until}
    [[known]] = db.execute(f"SELECT count(*) {asked} AND EXISTS {won}", days).fetchall()
    found = db.execute(
        f"SELECT e.* {asked} AND NOT EXISTS {won} ORDER BY e.known_from, e.tender, e.lot", days
    )
    return _table(found), int(known)


def _table(found: Database) -> Table:
    table: Table = {}
    for name, column in found.fetchnumpy().items():
        empty = np.ma.getmaskarray(column)
        if name in ("title", "lot_title"):  # some are very long: each one with its own size
            table[name] = np.where(empty, "", np.ma.getdata(column))
        elif column.dtype == object:
            table[name] = np.where(empty, "none", np.ma.getdata(column)).astype(str)
        elif column.dtype.kind == "M":
            table[name] = np.ma.getdata(column)
        else:
            table[name] = np.where(empty, np.nan, np.ma.getdata(column).astype(float))
    return table


def newest(db: Database) -> datetime:
    """When the last tender or award of the store was known."""
    [[found]] = db.execute(
        "SELECT greatest((SELECT max(known_from) FROM questions),"
        " (SELECT max(known_from) FROM answers))"
    ).fetchall()
    day: datetime = found
    return day


def published(db: Database, since: datetime, until: datetime) -> int:
    """How many tenders or lots were published in those months, also without an award."""
    [[found]] = db.execute(
        "SELECT count(*) FROM questions WHERE known_from >= ? AND known_from < ?", [since, until]
    ).fetchall()
    return int(found)


def rule_of_three(learn: Table, ask: Table) -> Guess:
    """The mean of the kind of purchase, the buyer and its earlier contract for the same thing."""

    def middle(table: Table) -> Numbers:
        three = ("sector_discount", "buyer_discount", "earlier_discount")
        return np.asarray(np.nanmean([table[name] for name in three], axis=0))

    usual = (ask["sector_single"] + ask["buyer_single"]) / 2
    alone = (ask["earlier_bids"] == 1).astype(float)
    weight = np.where(np.isnan(ask["earlier_bids"]), 0, EARLIER)
    return _with_range(learn, middle(learn), middle(ask), (1 - weight) * usual + weight * alone)


def regression(learn: Table, ask: Table) -> Guess:
    """A sum: each fact of the tender adds or takes a fixed amount. Also the hints of its title."""
    titles, own = learn_titles(learn)
    both = zip(ask["title"], ask["lot_title"], strict=True)
    hints = np.array([titles.hints(*one) for one in both])
    encoder = OneHotEncoder(handle_unknown="infrequent_if_exist", min_frequency=20)
    scaler = StandardScaler()
    encoder.fit(_names(learn))
    known_numbers = np.column_stack([_numbers(learn), own])
    asked_numbers = np.column_stack([_numbers(ask), hints])
    scaler.fit(known_numbers)

    def facts(table: Table, numbers: Numbers) -> Any:
        parts = [encoder.transform(_names(table)), scaler.transform(numbers)]
        return sparse.hstack(parts).tocsr()

    known, asked = facts(learn, known_numbers), facts(ask, asked_numbers)
    real = ~np.isnan(learn["discount"])
    # Without a margin (epsilon) it looks for the median, which is what makes the error smallest.
    # The mean of all its steps: the last one alone depends on the order of the awards (E-022).
    discount = SGDRegressor(
        loss="epsilon_insensitive", epsilon=0, alpha=1e-6, learning_rate="invscaling", eta0=0.01,
        power_t=0.25, max_iter=30, tol=None, random_state=0, average=True,
    ).fit(known[real], learn["discount"][real])  # fmt: skip
    single = LogisticRegression(alpha=100, max_iter=300).fit(known, learn["single"])
    return _with_range(
        learn, discount.predict(known), discount.predict(asked), single.predict_proba(asked)[:, 1]
    )


RIVALS = {"rule of three": rule_of_three, "linear regression": regression}


def _names(table: Table) -> npt.NDArray[Any]:
    return np.column_stack([table[name] for name in NAMES])


def _numbers(table: Table) -> Numbers:
    first = np.isnan(table["earlier_bids"])
    return np.column_stack(
        [
            np.log(table["budget"]),
            np.nan_to_num(np.clip(table["days"], 0, 120), nan=20),
            table["has_lots"],
            first,
            np.log(np.where(first, 2, table["earlier_bids"])),
            np.where(np.isnan(table["earlier_discount"]), 0.1, table["earlier_discount"]),
            table["sector_discount"],
            table["sector_single"],
            table["buyer_discount"],
            table["buyer_single"],
        ]
    )


def _with_range(learn: Table, before: Numbers, now: Numbers, single: Numbers) -> Guess:
    """The range is the guess and the usual distance to it in what was learnt."""
    low, high = np.nanquantile(learn["discount"] - np.clip(before, 0, MOST), (0.1, 0.9))
    middle = np.clip(now, 0, MOST)
    return Guess(single, np.clip(middle + low, 0, MOST), middle, np.clip(middle + high, 0, MOST))


def errors(real: Table, guess: Guess) -> dict[str, Numbers]:
    """The error of each award: points of discount, and distance to what happened with the bids."""
    return {
        "discount": 100 * np.abs(real["discount"] - guess.middle),
        "single": 100 * (real["single"] - guess.single) ** 2,
    }


def margin(difference: Numbers, tender: npt.NDArray[Any], times: int = 1000) -> tuple[float, float]:
    """Where the mean difference is, with 95 % of confidence.

    The lots of a tender look like each other, so whole tenders are drawn and not awards.
    """
    real = ~np.isnan(difference)
    _, group = np.unique(tender[real], return_inverse=True)
    total, size = np.bincount(group, difference[real]), np.bincount(group)
    draw = np.random.default_rng(0)
    means = []
    for _ in range(times):
        chosen = draw.integers(0, len(size), len(size))
        means.append(total[chosen].sum() / size[chosen].sum())
    low, high = np.quantile(means, (0.025, 0.975))
    return float(low), float(high)


def compare(learn: Table, ask: Table, made: dict[str, Guess] | None = None) -> dict[str, Any]:
    """The error of each guess. Without any, the ones of the two rivals."""
    if learn["day"].max() >= ask["known_from"].min():
        raise ValueError("it would learn from awards that were not known on the first day asked")
    nothing = Guess(
        np.full(len(ask["single"]), np.mean(learn["single"])),
        *(
            np.full(len(ask["single"]), np.nanquantile(learn["discount"], q))
            for q in (0.1, 0.5, 0.9)
        ),
    )
    made = made or {name: rival(learn, ask) for name, rival in RIVALS.items()}
    guesses = {"nothing": nothing} | made
    found: dict[str, Any] = {"learnt": len(learn["single"])}
    for who, chosen in {"all": np.ones(len(ask["it"]), bool), "IT": ask["it"] == 1}.items():
        some = {name: column[chosen] for name, column in ask.items()}
        found[who] = {"awards": len(some["single"]), "tenders": len(set(some["tender"]))}
        for name, guess in guesses.items():
            part = Guess(*(getattr(guess, field)[chosen] for field in Guess.__annotations__))
            mean = {key: float(np.nanmean(value)) for key, value in errors(some, part).items()}
            real = ~np.isnan(some["discount"])
            inside = (some["discount"] >= part.low) & (some["discount"] <= part.high)
            found[who][name] = mean | {"inside the range": float(np.mean(inside[real]))}
    return found


def main(store: str) -> None:
    with open_past(Path(store)) as db:
        prepare(db)
        found = compare(read(db, LEARN, TUNE, TUNE), read(db, TUNE, EXAM, NOW))
    RESULTS.parent.mkdir(exist_ok=True)
    RESULTS.write_text(json.dumps(found, indent=1, default=float) + "\n")


if __name__ == "__main__":
    main(*sys.argv[1:2])
