"""What the price model learns from: the tenders, their answers and what was usual before."""

from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path
from statistics import fmean, median
from typing import Any

import pytest

from tender_agents.past import Database, open_past
from tender_agents.prices import answered, prepare
from tests.ingest.conftest import MONTHS, arrival, load_pages

PAGES = sorted(page for name in ("prices", "exploration") for page in MONTHS.glob(f"{name}/*/*"))
PAST = sorted(MONTHS.glob("past/*/*"))
START = datetime(2018, 1, 1, tzinfo=UTC)
LATE_LOTS = {6352985, 7542539}  # their lots came with the award, months later

type Rows = list[dict[str, Any]]


@pytest.fixture(scope="module")
def store(tiny_months: None, tmp_path_factory: pytest.TempPathFactory) -> Path:
    return load_pages(PAGES + PAST, tmp_path_factory.mktemp("prices") / "store")


def rows(answer: Database) -> Rows:
    names = [column[0] for column in answer.description]
    found = [dict(zip(names, row, strict=True)) for row in answer.fetchall()]
    for row in found:
        if row.get("known_until") == datetime.max:  # it is still so, and comes without a zone
            row["known_until"] = datetime.max.replace(tzinfo=UTC)
    return found


def known(store: Path, moments: list[datetime]) -> list[tuple[Rows, Rows]]:
    """At each moment, the tenders that were published and the answers that were known."""
    with open_past(store) as db:
        prepare(db)
        return [
            (
                rows(
                    db.execute(
                        "SELECT * FROM examples WHERE known_from <= ? ORDER BY tender, lot", [m]
                    )
                ),
                rows(answered(db, START, m, m)),
            )
            for m in moments
        ]


# T3.1
def test_nobody_sees_the_future(tiny_months: None, tmp_path: Path) -> None:
    """The files arrive one by one, as they did. All the data must say the same about each day."""
    moments = sorted({arrival(page) for page in PAGES})
    whole = known(load_pages(PAGES, tmp_path / "all"), moments)
    then = tmp_path / "store"
    waiting: set[int] = set()
    for moment, (tenders, answers) in zip(moments, whole, strict=True):
        now = [p for p in PAGES if arrival(p) <= moment]
        load_pages(now, then, sorted({p.parent.name for p in now if arrival(p) == moment}))
        [(tenders_then, answers_then)] = known(then, [moment])
        # The only thing that is copied from a later file are the lots of the old tenders (D-026).
        late = {row["tender"] for row in tenders_then if row["lot"] is None} & LATE_LOTS
        waiting |= late
        tenders = [row for row in tenders if row["tender"] not in late]
        tenders_then = [row for row in tenders_then if row["tender"] not in late]
        assert tenders_then == tenders, f"at {moment}"
        assert answers_then == answers, f"at {moment}"
    assert waiting == LATE_LOTS
    # A month later the codes of 6352985 were changed. The first list of lots counts.
    codes = [row["cpv"] for row in whole[-1][0] if row["tender"] == 6352985]
    with open_past(tmp_path / "all") as db:
        [(lots,)] = db.execute("SELECT lots FROM published WHERE tender = 6352985").fetchall()
    assert codes == [lot["cpv"][0] for lot in lots] == ["45330000", "45330000"]


# Tender, lot, what is bought, budget when it was published, last budget before the award, price
# and bids. Read by hand in the original records.
AWARDS = [
    (6142194, None, "72000", 42_000, 42_000, 33_600, 2),  # 4 bids at first
    (6352985, "1", "45330", 124_000, 124_000, 95_542.92, 2),
    (6352985, "2", "45330", 68_000, 68_000, 62_144.68, 4),
    (6960404, "1", "50312", 5_508, 5_508, 5_498, 1),
    (6960404, "2", "50312", 2_978.10, 2_978.10, 2_978.10, 1),  # without discount
    (7542539, "1", "48000", 38_421, 38_421, 35_318.80, 2),
    (7542539, "3", "48000", 5_830, 5_830, 5_087.64, 6),
    (8619205, None, "48000", 28_600, 28_600, 20_550.40, 4),
    (9297953, "1", "72200", 450_000, 450_000, 369_581.80, 2),
    (9297953, "2", "72200", 1_500_000, 1_500_000, 1_095_000, 5),
    (9297953, "3", "72000", 1_350_000, 1_350_000, 1_050_300, 4),
    (12870425, None, "33141", 44_160, 44_160, 0.38, 3),  # the price of a unit
    (13689318, None, "72000", 133_472.48, 133_472.48, 345_720.66, 1),  # over the budget
    (14133026, "1", "09100", 133_760.33, 133_760.33, 0.12, 2),  # the price of a unit
    (14395403, None, "71000", 58_500, 58_500, 41_245, 3),  # withdrawn a year later
    (14870356, "1", "85311", 22_861.83, 23_684.08, 21_777.77, 5),  # the budgets were corrected
    (14870356, "2", "85311", 13_684.83, 14_127.58, 11_830, 4),
    (15667375, None, "72220", 72_000, 120_000, 110_880, 2),  # the same
    (16051904, None, "72220", 111_375, 111_375, 88_357.50, 7),
    (16559659, None, "72220", 83_325, 83_325, 72_880.50, 5),
]
NO_DISCOUNT = {12870425, 13689318, 14133026}
WITHOUT_ANSWER = {
    8027306,  # nobody won it
    11284743,  # the award is of one lot, and the budget is of all of them
    13327482,  # two winners, each with its price
    13943943,  # it does not say how many bids there were
    14860932,  # the price is zero
}
OUT = {
    5603539,  # published again when its award was already known
    13689504,  # the budget is zero
    14799321,  # the sale of the wood of a forest
    14989563,  # a concert, agreed with the only one who could give it
    15481118,  # a framework agreement (D-033)
}
PUBLISHED_16051904 = datetime(2024, 11, 13, 17, 15, 37, 711000, UTC)
BEFORE_IT_IS_WITHDRAWN = datetime(2025, 3, 31, tzinfo=UTC)


# T3.2
@pytest.mark.parametrize("clock", ["UTC", "Pacific/Auckland"])
def test_the_answers_are_what_happened(store: Path, clock: str) -> None:
    with open_past(store) as db:
        db.execute(f"SET TimeZone = '{clock}'")  # the one of the machine
        prepare(db)
        # The first day asked enters, and the last one does not.
        first, last = datetime(2024, 9, 17, 16, 17, 24, 411000, UTC), PUBLISHED_16051904
        between = rows(answered(db, first, last))
        found = rows(answered(db, START, BEFORE_IT_IS_WITHDRAWN, BEFORE_IT_IS_WITHDRAWN))
        asked = rows(db.execute("SELECT * FROM questions"))
        later = rows(answered(db, START, BEFORE_IT_IS_WITHDRAWN))
    found.sort(key=lambda row: (row["tender"], row["lot"] or ""))
    assert [(r["tender"], r["lot"], r["cpv5"], r["budget"], r["bids"]) for r in found] == [
        (tender, lot, cpv, budget, bids) for tender, lot, cpv, budget, _, _, bids in AWARDS
    ]
    for row, (tender, _, _, _, budget, price, bids) in zip(found, AWARDS, strict=True):
        assert row["single"] == (bids == 1)
        right = None if tender in NO_DISCOUNT else pytest.approx(1 - price / budget)
        assert row["discount"] == right, tender

    # It was known for the first time a month before it came again, already signed.
    [day] = [row["day"] for row in found if row["tender"] == 16051904]
    assert day.astimezone(UTC).isoformat() == "2025-01-25T10:38:10.997000+00:00"
    assert [row["tender"] for row in between] == [15667375]

    # The title of the tender and the one of the lot. Without lots, there is only the first.
    titles = {(row["tender"], row["lot"]): (row["title"], row["lot_title"]) for row in asked}
    assert titles[14870356, "2"] == (
        "Escuela de Verano y Jornadas Deportivas 2024",
        "Jornadas Deportivas",
    )
    assert all((lot is None) == (title[1] is None) for (_, lot), title in titles.items())

    tenders = {row["tender"] for row in asked}
    assert tenders > WITHOUT_ANSWER
    assert not OUT & tenders
    assert {row["tender"] for row in found} - {row["tender"] for row in later} == {14395403}
    # Published on 21 February 2024 at 16:50 in UTC, which is already the 22nd in Auckland.
    [one] = [row for row in asked if row["tender"] == 14395403]
    assert (one["month"], one["days"], one["it"], one["price_weight"]) == (2, 7, False, 45)
    # Each lot has its own criteria.
    lots = {row["lot"]: row["price_weight"] for row in asked if row["tender"] == 14133026}
    assert lots == {"1": 95, "2": 100}


def usual(known: Rows, alike: Rows, what: str) -> Any:
    """The usual value of some awards, pulled to the one of all as if there were 20 more."""
    middle: Callable[[list[float]], float] = median if what == "discount" else fmean
    general, own = ([a[what] for a in some if a[what] is not None] for some in (known, alike))
    pulled = 20 * middle(general) + len(own) * middle(own or [0])
    return pytest.approx(pulled / (20 + len(own)))


# T3.3
def test_what_was_usual_is_well_calculated(store: Path) -> None:
    """The same figures, calculated apart in Python."""
    with open_past(store) as db:
        prepare(db)
        history = rows(db.execute("SELECT * FROM history"))
        examples = rows(db.execute("SELECT * FROM examples"))
        answers = rows(db.execute("SELECT * FROM answers"))

    def at(moment: datetime) -> Rows:
        return [a for a in answers if a["known_from"] <= moment < a["known_until"]]

    found = {(row["start"], row["buyer"], row["cpv5"]): row for row in history}
    assert len(found) == len(history)
    assert max(row["n"] for row in history) >= 4, "a median needs a few awards to be tried"
    for (month, buyer, cpv), row in found.items():
        alike = [a for a in at(month) if buyer in (None, a["buyer"]) and cpv in (None, a["cpv5"])]
        assert row["n"] == len(alike)
        for what in ("discount", "single"):
            assert row[what] == usual(at(month), alike, what), (month, buyer, cpv, what)

    of_the_buyer = earlier = 0
    for row in examples:
        month = row["known_from"].replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        for group, column in {"sector": "cpv5", "buyer": "buyer"}.items():
            alike = [a for a in at(month) if a[column] == row[column]]
            assert row[f"{group}_awards"] == len(alike)
            for what in ("discount", "single"):
                right = usual(at(month), alike, what) if at(month) else None
                assert row[f"{group}_{what}"] == right, (row["tender"], group, what)
        of_the_buyer += row["buyer_awards"] > 0

        same = [
            a
            for a in at(row["known_from"])
            if (a["buyer"], a["cpv5"]) == (row["buyer"], row["cpv5"])
        ]
        tender = max(same, key=lambda a: a["day"], default={"tender": None})["tender"]
        for what in ("bids", "discount"):
            lots = [a[what] for a in same if a["tender"] == tender and a[what] is not None]
            right = pytest.approx(fmean(lots)) if lots else None
            assert row[f"earlier_{what}"] == right, row["tender"]
        earlier += bool(same)
    assert min(of_the_buyer, earlier) >= 5, "these tenders no longer try it"

    # The earlier contract of 8619205 had two lots, with 2 and 6 bids.
    [one] = [row for row in examples if row["tender"] == 8619205]
    assert (one["earlier_bids"], one["it"]) == (4, True)
    # 8027306 was published when the award of 6142194 still said 4 bids, and not 2.
    [one] = [row for row in examples if row["tender"] == 8027306]
    assert (one["earlier_bids"], one["earlier_discount"]) == (4, pytest.approx(0.2))
