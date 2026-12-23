"""The two rivals of the price model, how they are compared, and the locks of the exam.

They use real awards, drawn by `tests/fixtures/awards/make.py`.
"""

import ast
import csv
import json
from datetime import UTC, datetime, timedelta
from pathlib import Path
from statistics import fmean
from typing import Any

import duckdb
import numpy as np
import pytest

from tender_agents.prices import NOW
from tests.ingest.conftest import MONTHS, load_pages
from training import rivals
from training.rivals import EXAM, LEARN, RIVALS, TUNE, Guess, Table, compare, errors, margin, read

AWARDS = Path(__file__).parents[1] / "fixtures" / "awards"
TEXTS = {
    "lot", "cpv", "cpv2", "cpv3", "cpv5", "buyer", "region", "contract_type", "buyer_type",
    "procedure", "funding", "urgency",
}  # fmt: skip
ANSWERS = ("bids", "single", "discount", "day")


def table(name: str) -> Table:
    with (AWARDS / f"{name}.csv").open() as file:
        lines = list(csv.DictReader(file))
    found: Table = {}
    for column in lines[0]:
        values = [line[column] for line in lines]
        if column in TEXTS:
            found[column] = np.array(values)
        else:
            kind = "datetime64[us]" if column in ("known_from", "day") else "float64"
            found[column] = np.array(values, dtype=kind)
    return found


@pytest.fixture(scope="module")
def learn() -> Table:
    return table("learn")


@pytest.fixture(scope="module")
def ask() -> Table:
    return table("ask")


def some(rows: Table, which: Any) -> Table:
    return {name: column[which] for name, column in rows.items()}


def said(guess: Guess) -> np.ndarray[Any, np.dtype[np.float64]]:
    return np.column_stack([guess.single, guess.low, guess.middle, guess.high])


# T3.4
def test_the_rule_is_the_one_written_by_hand(learn: Table, ask: Table) -> None:
    found = RIVALS["rule of three"](learn, ask)
    three = ("sector_discount", "buyer_discount", "earlier_discount")

    def usual(rows: Table, i: int) -> float:
        return fmean(rows[name][i] for name in three if not np.isnan(rows[name][i]))

    distances = sorted(
        real - usual(learn, i)
        for i, real in enumerate(learn["discount"].tolist())
        if not np.isnan(real)
    )
    low, high = (distances[round(share * (len(distances) - 1))] for share in (0.1, 0.9))
    without_earlier = 0
    for i in range(len(ask["tender"])):
        single = (ask["sector_single"][i] + ask["buyer_single"][i]) / 2
        if np.isnan(ask["earlier_bids"][i]):
            without_earlier += 1
        else:
            single = 0.8 * single + 0.2 * (ask["earlier_bids"][i] == 1)
        middle = usual(ask, i)
        assert found.single[i] == pytest.approx(single)
        assert found.middle[i] == pytest.approx(middle)
        # The ends fall between two awards, so they can differ in what separates them.
        assert found.low[i] == pytest.approx(max(middle + low, 0), abs=0.002)
        assert found.high[i] == pytest.approx(min(middle + high, 0.95), abs=0.002)
    assert 0 < without_earlier < len(ask["tender"])


# T3.4
@pytest.mark.parametrize("name", RIVALS)
def test_a_rival_does_not_see_what_it_is_asked(name: str, learn: Table, ask: Table) -> None:
    """Neither the answers nor the other tenders that are asked with it."""
    rival = RIVALS[name]
    whole = said(rival(learn, ask))
    backwards = ask | {column: ask[column][::-1] for column in ANSWERS}
    assert np.array_equal(said(rival(learn, backwards)), whole)
    few = np.arange(0, len(whole), 7)
    assert said(rival(learn, some(ask, few))) == pytest.approx(whole[few])

    assert np.isfinite(whole).all()
    assert ((whole >= 0) & (whole <= 1)).all()
    assert (np.diff(whole[:, 1:]) >= 0).all(), "the range is not in order"


# T3.4
def test_the_regression_uses_every_fact(learn: Table, ask: Table) -> None:
    """A rival that does not look at something is weak, and any model would look good next to it."""
    rival = RIVALS["linear regression"]
    whole = said(rival(learn, ask))
    draw = np.random.default_rng(0).permutation(len(whole))
    facts = [
        *rivals.NAMES, "budget", "days", "has_lots", "earlier_bids", "earlier_discount",
        "sector_discount", "sector_single", "buyer_discount", "buyer_single",
    ]  # fmt: skip
    for fact in facts:
        moved = np.abs(said(rival(learn, ask | {fact: ask[fact][draw]})) - whole).max(axis=0)
        assert moved[0] > 0.001, f"{fact} does not count for a single bid"
        assert moved[2] > 0.0001, f"{fact} does not count for the discount"


# T3.4
def test_the_regression_does_not_depend_on_luck(learn: Table, ask: Table) -> None:
    """E-022: with the awards in another order, its error in IT moved by 0.14 points."""
    draw = np.random.default_rng(0)
    orders = [np.arange(len(learn["tender"]))]
    orders += [draw.permutation(orders[0]) for _ in range(8)]
    rival = RIVALS["linear regression"]
    found = [errors(ask, rival(some(learn, order), ask)) for order in orders]
    for name in ("discount", "single"):
        values = [np.nanmean(one[name]) for one in found]
        assert max(values) - min(values) < 0.1, name


# T3.5
def test_the_score_is_the_one_calculated_by_hand(learn: Table, ask: Table) -> None:
    found = compare(learn, ask)
    assert found["learnt"] == len(learn["tender"])
    for who, chosen in {"all": range(len(ask["it"])), "IT": np.flatnonzero(ask["it"])}.items():
        rows = [int(i) for i in chosen]
        part = found[who]
        assert part["awards"] == len(rows)
        assert part["tenders"] == len({ask["tender"][i] for i in rows})
        for name, rival in RIVALS.items():
            guess = rival(learn, ask)
            real = [i for i in rows if not np.isnan(ask["discount"][i])]
            assert len(real) < len(rows) or who == "IT"
            by_hand = {
                "discount": fmean(100 * abs(ask["discount"][i] - guess.middle[i]) for i in real),
                "single": fmean(100 * (guess.single[i] - (ask["bids"][i] == 1)) ** 2 for i in rows),
                "inside the range": fmean(
                    guess.low[i] <= ask["discount"][i] <= guess.high[i] for i in real
                ),
            }
            assert part[name] == pytest.approx(by_hand), (who, name)
        share = np.mean(learn["bids"] == 1)
        nothing = fmean(100 * (share - (ask["bids"][i] == 1)) ** 2 for i in rows)
        assert part["nothing"]["single"] == pytest.approx(nothing)


# T3.5
def test_the_margin_is_not_fooled(ask: Table) -> None:
    tender = ask["tender"]
    _, group = np.unique(tender, return_inverse=True)
    difference = ask["discount"] - ask["buyer_discount"]
    low, high = margin(difference, tender)
    assert low < np.nanmean(difference) < high
    # More lots of the same tenders do not add anything.
    assert margin(np.tile(difference, 5), np.tile(tender, 5)) == pytest.approx((low, high))
    # Between two models that are the same it is wrong about 5 % of the times.
    draw = np.random.default_rng(0)
    size = np.abs(np.nan_to_num(difference))
    alarms = []
    for _ in range(400):
        low, high = margin(size * draw.choice([-1, 1], group.max() + 1)[group], tender, times=200)
        alarms.append(low > 0 or high < 0)
    assert 0.02 < np.mean(alarms) < 0.10


# T3.6
def test_the_exam_cannot_be_opened() -> None:
    """The months of the exam are refused before anything is read (D-034)."""
    with duckdb.connect() as empty:
        for since, until in [
            (TUNE, EXAM + timedelta(microseconds=1)),
            (EXAM, datetime(2026, 6, 1, tzinfo=UTC)),
            (LEARN, NOW),
        ]:
            with pytest.raises(ValueError, match="exam"):
                read(empty, since, until, NOW)


# T3.6
def test_it_does_not_learn_from_what_was_not_known(learn: Table, ask: Table) -> None:
    first = ask["known_from"].min()
    compare(learn, ask)
    for day in (first, first + np.timedelta64(400, "D")):
        late = learn | {"day": learn["day"].copy()}
        late["day"][5] = day
        with pytest.raises(ValueError, match="not known"):
            compare(late, ask)


# T3.6
def test_no_other_program_of_training_skips_the_locks() -> None:
    """All of them have to read with `training.rivals.read`, which has the locks."""
    programs = [p for p in Path(rivals.__file__).parent.rglob("*.py") if p.name != "rivals.py"]
    assert programs
    for program in programs:
        for node in ast.walk(ast.parse(program.read_text())):
            names = {getattr(node, key, None) for key in ("id", "attr", "name", "module")}
            wrong = names & {"answered", "duckdb", "execute", "sql", "read_parquet", "connect"}
            assert not wrong, f"{program.name} reads the data by itself: {wrong}"


# T3.6
def test_the_whole_program_reads_only_what_it_can(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr("tender_agents.store.check", lambda *_: ([], []))
    monkeypatch.setattr(rivals, "RESULTS", tmp_path / "results" / "rivals.json")
    folders = ("past", "prices", "exploration")
    pages = sorted(page for name in folders for page in MONTHS.glob(f"{name}/*/*"))
    rivals.main(str(load_pages(pages, tmp_path / "store")))
    found = json.loads((tmp_path / "results" / "rivals.json").read_text())
    # Two lots of 6960404, two of 7542539, 8619205, three of 9297953, 12870425, 13689318, one lot
    # of 14133026 and 14395403.
    # The award of 14870356, published in May 2024, was not known until June.
    assert found["learnt"] == 12
    # 15667375, 16051904, 16264501, 16559659, 16616258 and 17275270. 18812355 is of the exam.
    assert (found["all"]["awards"], found["IT"]["awards"]) == (6, 5)
