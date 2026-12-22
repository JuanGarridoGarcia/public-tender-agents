"""Downloads months of public tenders and loads them: `make ingest MONTH=202611`.

A month that is already loaded is replaced, and never repeated.
"""

import argparse
import re
import sys
from pathlib import Path

from tender_agents.download import DATASETS, DownloadError, download_month
from tender_agents.placsp import FileError
from tender_agents.store import load_month


def main(arguments: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("months", nargs="+", help="such as 202611")
    parser.add_argument("--dataset", choices=DATASETS, default="state")
    parser.add_argument("--originals", type=Path, default=Path("data/originals"))
    parser.add_argument("--store", type=Path, default=Path("data/store"))
    parser.add_argument("--accept", default="", help="the reason to load a month with faults")
    options = parser.parse_args(arguments)
    if wrong := [m for m in options.months if not re.fullmatch(r"20\d\d(0[1-9]|1[0-2])", m)]:
        parser.error(f"not a month: {', '.join(wrong)}")
    failed = 0
    for month in options.months:
        try:
            file = download_month(
                DATASETS[options.dataset], month, options.originals / options.dataset
            )
            rows, notices = load_month(file, options.store / options.dataset, options.accept)
        except (DownloadError, FileError) as error:
            print(f"{month}: NOT loaded. {error}", file=sys.stderr)
            failed += 1
        else:
            print(f"{month}: " + ", ".join(f"{n} {table}" for table, n in rows.items()))
            print(*(f"  {notice}" for notice in notices), sep="\n")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
