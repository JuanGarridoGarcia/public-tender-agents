"""Compares a loaded month with its original, counted in another way.

Usage: python -m ci.recount 202611.zip STORE

The original is read as plain text, without the reader of the system, so that both cannot be
wrong in the same way. It takes about a minute for a recent month, so it is not part of CI.
"""

import re
import sys
import zipfile
from collections import Counter
from datetime import UTC, datetime
from pathlib import Path

import duckdb

ENTRY = re.compile(rb"<entry>.*?</entry>", re.DOTALL)
KEY = re.compile(rb"<id>[^<]*/(\d+)</id>.*?<updated>([^<]+)</updated>", re.DOTALL)
PARTS = {
    "lots": re.compile(rb"<[\w-]+:ProcurementProjectLot>"),
    "results": re.compile(rb"<[\w-]+:TenderResult>"),
    "documents": re.compile(rb"<[\w-]+:(?:Legal|Technical|Additional)DocumentReference>"),
}


def recount(file: Path, month: Path) -> list[str]:
    """The differences found. Tables are compared on the entries that are not repeated."""
    times: Counter[tuple[int, datetime]] = Counter()
    parts: dict[tuple[int, datetime], list[int]] = {}
    with zipfile.ZipFile(file) as z:
        for name in z.namelist():
            for entry in ENTRY.findall(z.read(name)):
                found = KEY.search(entry)
                if not found:
                    return [f"{name} has an entry without its number or its time"]
                when = datetime.fromisoformat(found[2].decode()).astimezone(UTC)
                key = (int(found[1]), when)
                times[key] += 1
                parts[key] = [len(p.findall(entry)) for p in PARTS.values()]
    with duckdb.connect() as db:

        def keys(table: str) -> Counter[tuple[int, datetime]]:
            rows = db.execute(
                "SELECT tender, epoch_us(updated) FROM read_parquet(?)",
                [str(month / f"{table}.parquet")],
            ).fetchall()
            return Counter((t, datetime.fromtimestamp(u / 1e6, UTC)) for t, u in rows)

        loaded = keys("versions")
        differences = []
        if loaded.keys() != times.keys():
            missing, extra = len(times.keys() - loaded.keys()), len(loaded.keys() - times.keys())
            differences.append(f"{missing} entries were lost and {extra} appeared")
        once = [key for key, n in times.items() if n == 1]
        for position, table in enumerate(PARTS):
            rows = keys(table)
            wrong = sum(rows[key] != parts[key][position] for key in once)
            if wrong:
                differences.append(f"{wrong} entries have another number of {table}")
    return differences


if __name__ == "__main__":
    original, store = Path(sys.argv[1]), Path(sys.argv[2])
    problems = recount(original, store / original.stem)
    print(f"{original.stem}: {'; '.join(problems) or 'nothing was lost'}")
    sys.exit(bool(problems))
