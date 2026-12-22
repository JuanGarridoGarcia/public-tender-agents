"""Measure at which state of a tender each field of the record is filled in.

Usage: python audit/field_presence.py 202611 ZIP_FOLDER audit/results/fields.json [EVERY]

Reads one entry out of EVERY (default 5) and counts, for each path of the record and each state, the share
of entries that carry it. A field that is empty when the tender is published and full later cannot be used
to predict anything at publication time.
"""

import json
import sys
from collections import Counter, defaultdict

from parse_month import child, entries, name, text

STATES = ["PUB", "EV", "ADJ", "RES"]


def paths(e, prefix=""):
    """All paths under an element that hold a value, each counted once."""
    found = set()
    for c in e:
        n = name(c)
        if not n:
            continue
        p = f"{prefix}/{n}" if prefix else n
        if c.text and c.text.strip():
            found.add(p)
        found |= paths(c, p)
    return found


def main(month, zips, out, every=5):
    total, seen = Counter(), defaultdict(Counter)
    for i, e in enumerate(entries(f"{zips}/{month}.zip")):
        if i % int(every):
            continue
        status = child(e, "ContractFolderStatus")
        state = text(status, "ContractFolderStatusCode")
        total[state] += 1
        for p in paths(status):
            seen[p][state] += 1
    share = {
        p: {s: round(c[s] / total[s], 4) for s in STATES}
        for p, c in sorted(seen.items())
        if max(c[s] / total[s] for s in STATES) >= 0.005
    }
    json.dump(
        dict(month=month, one_in=int(every), entries=total, share=share), open(out, "w"), indent=0
    )


if __name__ == "__main__":
    main(*sys.argv[1:])
