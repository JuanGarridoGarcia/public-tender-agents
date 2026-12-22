"""Adds framework agreements to the list of tenders that examine the agents (D-028).

In a framework agreement the budget is a maximum, and winning only gives the right to later orders.
They are groups of their own, so their marks are not mixed with the ones of normal contracts.

Usage: python -m evaluation.frameworks STORE/state evaluation/tenders.csv
"""

import csv
import sys
from pathlib import Path

from evaluation.choose import Tender, candidates, draw, shares, write

AUTOMATIC = 8


def choose(agreements: list[Tender], examined: set[str]) -> dict[str, list[Tender]]:
    """All the ones that can be in the exam, and some of the others at random.

    No buyer has two agreements, and none of the others has a buyer of the exam (`examined`). With
    so few to choose from, a buyer can also have a normal contract in the automatic group.
    """
    test = [tender for tender in agreements if tender.exam]
    others = [tender for tender in agreements if not tender.exam]
    used = examined | {tender.buyer for tender in test}
    return {
        "framework test": test,
        "framework automatic": draw(others, others, AUTOMATIC, used),
    }


if __name__ == "__main__":
    store, out = map(Path, sys.argv[1:])
    with out.open(newline="") as text:
        rows = list(csv.DictReader(text))
    if any(row["group"].startswith("framework") for row in rows):
        sys.exit("the list already has the framework agreements")
    exam = {int(row["tender"]) for row in rows if row["group"] == "test"}
    examined = {tender.buyer for tender in candidates(store) if tender.tender in exam}
    agreements = candidates(store, system="1")
    groups = choose(agreements, examined)
    write(out, groups, more=True)
    for name, tenders in {"all": agreements, **groups}.items():
        print(f"{name}: {len(tenders)} tenders")
        print("  ", shares(tenders, "kind"))
        print("  ", shares(tenders, "look"))
