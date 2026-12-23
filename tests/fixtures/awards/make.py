"""Draws the awards that the tests of the price model use.

Usage: python -m tests.fixtures.awards.make STORE/state

Whole tenders are drawn, with all their lots, from the months to learn and the months to adjust.
None is from the months of the exam (D-034).
"""

import csv
import sys
from pathlib import Path

import numpy as np

from tender_agents.past import open_past
from tender_agents.prices import NOW, prepare
from training.rivals import EXAM, LEARN, TUNE, read

HERE = Path(__file__).parent
TENDERS = {"learn": 900, "ask": 300}


def main(store: str) -> None:
    with open_past(Path(store)) as db:
        prepare(db)
        tables = {"learn": read(db, LEARN, TUNE, TUNE), "ask": read(db, TUNE, EXAM, NOW)}
    draw = np.random.default_rng(0)
    for name, table in tables.items():
        tenders = np.unique(table["tender"])
        chosen = np.isin(table["tender"], draw.choice(tenders, TENDERS[name], replace=False))
        with (HERE / f"{name}.csv").open("w", newline="") as file:
            rows = csv.writer(file, lineterminator="\n")
            rows.writerow(table)
            columns = [table[column][chosen] for column in table]
            rows.writerows(
                [f"{x:.10g}" if isinstance(x, float) else x for x in row]
                for row in zip(*columns, strict=True)
            )


if __name__ == "__main__":
    main(sys.argv[1])
