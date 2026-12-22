"""Check whether the first CPV code of a tender is its main one, in different periods.

Usage: python audit/main_code.py ROWS_FOLDER audit/results/main_code.json

Takes the tenders with two or more codes that appear in two periods with the same set of codes, and counts how
often the same code comes first. If the first place means something, it should not depend on the period.
"""

import gzip
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from functools import partial

PAIRS = {
    "both before the change": (["202206", "202207", "202208"], ["202306", "202307", "202308"]),
    "one on each side": (["202306", "202307", "202308"], ["202406", "202407", "202408"]),
    "both after the change": (["202406", "202407", "202408"], ["202506", "202507", "202508"]),
}
IT = ("72", "48")


def codes(rows, month):
    """Codes of each tender in the last version of the month."""
    last = {}
    with gzip.open(f"{rows}/{month}.jsonl.gz", "rt") as f:
        for line in f:
            r = json.loads(line)
            if len(r["cpv"]) > 1 and (r["id"] not in last or r["upd"] > last[r["id"]][0]):
                last[r["id"]] = (r["upd"], r["cpv"])
    return {i: c for i, (_, c) in last.items()}


def main(rows, out):
    months = sorted({m for pair in PAIRS.values() for side in pair for m in side})
    with ProcessPoolExecutor(3) as pool:
        by_month = dict(zip(months, pool.map(partial(codes, rows), months)))
    results = {}
    for name, sides in PAIRS.items():
        a, b = ({i: c for m in side for i, c in by_month[m].items()} for side in sides)
        both = [
            (a[i], b[i])
            for i in a.keys() & b.keys()
            if sorted(a[i]) == sorted(b[i]) and len(set(a[i])) > 1
        ]
        results[name] = dict(
            tenders=len(both),
            same_first_code=sum(x[0] == y[0] for x, y in both) / len(both),
            expected_by_chance=sum(1 / len(x) for x, _ in both) / len(both),
            it_label_changes=sum((x[0][:2] in IT) != (y[0][:2] in IT) for x, y in both) / len(both),
        )
    json.dump(results, open(out, "w"), indent=0)


if __name__ == "__main__":
    main(*sys.argv[1:3])
