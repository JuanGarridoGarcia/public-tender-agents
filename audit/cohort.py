"""Follow the tenders first published in one month through all the later files.

Usage: python audit/cohort.py 202501 ROWS_FOLDER audit/results/cohort.json

Measuring the time to award on awarded tenders alone hides the slow ones. Here every tender published in
the month counts, awarded or not. Entries repeated with the same time are counted once.
"""

import datetime
import glob
import gzip
import json
import sys
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from functools import partial

from measure_month import first_notice, is_it

LIMITS = (30, 60, 90, 120, 180, 270, 365)


def read(month_dash, path):
    out = []
    with gzip.open(path, "rt") as f:
        for line in f:
            if month_dash not in line:
                continue
            r = json.loads(line)
            notice = first_notice(r)
            if notice[:7] == month_dash:
                dates = [t["date"] for t in r["res"] if t["date"] and t["code"] in ("8", "9")]
                out.append(
                    (
                        r["id"],
                        r["upd"],
                        r["st"],
                        is_it(r),
                        notice,
                        min(dates, default=""),
                        r["dl"] or "",
                        any(t["code"] in ("3", "4", "5") for t in r["res"]),
                    )
                )
    return out


def describe(tenders):
    n = len(tenders)
    day = datetime.date.fromisoformat
    waits = []
    for h in tenders:
        award = next((v[5] for v in reversed(h) if v[5]), "")
        if award:
            waits.append((day(award[:10]) - day(h[-1][4])).days)
    return dict(
        tenders=n,
        first_seen_as_published=sum(h[0][2] == "PUB" for h in tenders) / n,
        has_original_version=sum(any(v[2] == "PUB" for v in h) for h in tenders) / n,
        versions=sum(map(len, tenders)) / n,
        last_state=Counter(h[-1][2] for h in tenders),
        without_award=sum(h[-1][7] and not h[-1][5] for h in tenders),
        awarded_within={k: sum(0 <= w <= k for w in waits) / n for k in LIMITS},
        awarded=len(waits) / n,
    )


def main(month, rows, out):
    files = [
        f for f in sorted(glob.glob(f"{rows}/2*.jsonl.gz")) if f.rsplit("/", 1)[-1][:6] >= month
    ]
    tenders = defaultdict(list)
    with ProcessPoolExecutor(3) as pool:
        for part in pool.map(partial(read, f"{month[:4]}-{month[4:]}"), files):
            for v in part:
                tenders[v[0]].append(v)
    history = [sorted(set(h), key=lambda v: v[1]) for h in tenders.values()]
    json.dump(
        dict(
            month=month,
            files=len(files),
            last_file=files[-1].rsplit("/", 1)[-1][:6],
            all=describe(history),
            it=describe([h for h in history if h[0][3]]),
        ),
        open(out, "w"),
        indent=0,
    )


if __name__ == "__main__":
    main(*sys.argv[1:4])
