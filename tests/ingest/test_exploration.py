"""The figures that decide what the price model learns from (`audit/exploration.py`)."""

from math import log
from statistics import fmean, median

import pytest
from audit.exploration import explore

from tender_agents.past import open_past
from tests.ingest.conftest import MONTHS, load_pages

# Tender, lot, what is bought, last budget before the award, price and bids. Read by hand in the
# original records.
AWARDS = [
    (6960404, "1", "50312", 5508.00, 5498.00, 1),
    (6960404, "2", "50312", 2978.10, 2978.10, 1),
    (9297953, "1", "72200", 450_000, 369_581.80, 2),
    (9297953, "2", "72200", 1_500_000, 1_095_000, 5),
    (9297953, "3", "72000", 1_350_000, 1_050_300, 4),
    (13689318, None, "72000", 133_472.48, 345_720.66, 1),  # over the budget: it has no discount
    (15667375, None, "72220", 120_000, 110_880, 2),  # published with 72,000 €, by mistake
    (16051904, None, "72220", 111_375, 88_357.50, 7),  # awarded in 2025, so nothing is learnt
    (16264501, None, "45223", 499_688.23, 429_232.17, 8),  # the same
    (16559659, None, "72220", 83_325, 72_880.50, 5),
    (16616258, None, "72220", 83_325, 81_675, 3),
    (17275270, None, "72000", 671_013.91, 583_782.10, 2),
    (18812355, None, "45223", 74_403.14, 71_500, 2),  # closed and opened again
]
LEARNT = {6960404, 9297953, 13689318, 15667375}
CHECKED = {16559659, 16616258, 17275270, 18812355}
AFTER_ITS_AWARD, FROM_JUNE_2026 = 5603539, {19957503, 20697652}


# T2.22
def test_the_figures_of_the_exploration_are_right(
    tiny_months: None, tmp_path_factory: pytest.TempPathFactory
) -> None:
    pages = sorted(page for name in ("past", "exploration") for page in MONTHS.glob(f"{name}/*/*"))
    with open_past(load_pages(pages, tmp_path_factory.mktemp("exploration") / "store")) as db:
        found = explore(db)
        paired = "SELECT tender, lot, cpv5, last_budget::DOUBLE, price::DOUBLE, bids FROM own"
        assert db.execute(f"{paired} ORDER BY ALL").fetchall() == AWARDS
        published = {tender for (tender,) in db.execute("SELECT tender FROM published").fetchall()}
    assert not published & {AFTER_ITS_AWARD, *FROM_JUNE_2026}

    factors = {row["factor"]: row for row in found["factors, all"]}
    for name, digits in {"nothing": 0, "2 digits": 2, "5 digits": 5}.items():
        row = factors[name if digits == 0 else f"what is bought, {name}"]
        error, log_loss = by_hand(digits)
        assert row["awards"] == len(CHECKED)
        assert row["error"] == pytest.approx(error, abs=1e-6), name
        assert row["log_loss"] == pytest.approx(log_loss, abs=1e-6), name

    # 17275270 had one like it with 1 bid. 16559659 and 16616258 had one with 7, known 3 days
    # before the first of them. 18812355 is the first one of its buyer.
    before = [(row["bids_before"], row["awards"]) for row in found["before, all"]]
    assert before == [(1, 1), (4, 2), (None, 1)]


def by_hand(digits: int) -> tuple[float, float]:
    """The error of the discount and of the single bid, without SQL."""
    rows = [(t, cpv[:digits], 1 - price / budget, n) for t, _, cpv, budget, price, n in AWARDS]
    learnt = [row for row in rows if row[0] in LEARNT]
    usual = median(discount for _, _, discount, _ in learnt if discount >= 0)
    share = fmean(bids == 1 for *_, bids in learnt)
    errors, surprises = [], []
    for tender, code, discount, bids in rows:
        if tender in CHECKED:
            alike = [row for row in learnt if row[1] == code]
            good = [row[2] for row in alike if row[2] >= 0]
            guess = (len(good) * median(good or [0]) + 20 * usual) / (len(good) + 20)
            alone = (sum(row[3] == 1 for row in alike) + 20 * share) / (len(alike) + 20)
            errors.append(abs(discount - guess))
            surprises.append(-log(alone if bids == 1 else 1 - alone))
    return fmean(errors), fmean(surprises)
