"""The minimum of covered branches in the whole code (D-016).

coverage.py mixes lines and branches in its percentage, and the lines hide the branches that
nobody tried. This counts branches only.

Usage: python -m ci.branches coverage.json 85
"""

import json
import sys
from pathlib import Path


def covered_branches(report: Path) -> float:
    """The percentage of branches that the tests take, or 100 when there are none."""
    totals = json.loads(report.read_text())["totals"]
    every = totals["num_branches"]
    return 100 * totals["covered_branches"] / every if every else 100.0


def main(report: str, minimum: str) -> int:
    covered = covered_branches(Path(report))
    print(f"Branches covered: {covered:.1f} %, minimum {minimum} %")
    return 0 if covered >= float(minimum) else 1


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:]))
