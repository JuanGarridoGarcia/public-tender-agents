"""Turns the advices of a system into the business figures of D-077. It is free.

Usage: python -m evaluation.business RUNS --checked FILE [--excluded RUNS]

RUNS has the reports of `evaluation.run --companies`, with the companies that won. If "there is not
enough public information" is true, or a "bid" has good grounds, only a person can say it: FILE has
those answers, and a figure is not given until they are all there. The second folder has the
reports for the companies of `evaluation/excluded.json`, which did not meet a requirement. Each
case is also told one by one, so that a person can read what the system said (D-084).
"""

import argparse
import json
import math
import re
import sys
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from evaluation.companies import Excluded, read_excluded
from evaluation.score import read_runs
from tender_agents.company import BID, NOT_ENOUGH
from tender_agents.quotes import pieces

Z = 1.959964  # 95 % of the times
ENOUGH = "there is enough public information to advise"
RIGHT = "of those, the advice is right"
TRUE = "'not enough public information' is true"


@dataclass(frozen=True)
class Figure:
    """How many of how many. While some are not checked, it has no share."""

    good: int
    of: int
    left: int = 0

    def interval(self) -> tuple[float, float]:
        """Wilson's: it also works with a few cases, or when all of them are right."""
        share, n = self.good / self.of, self.of
        middle = share + Z**2 / (2 * n)
        width = Z * math.sqrt(share * (1 - share) / n + Z**2 / (4 * n**2))
        return (middle - width) / (1 + Z**2 / n), (middle + width) / (1 + Z**2 / n)

    def __str__(self) -> str:
        if not self.of:
            return "nothing to measure"
        if self.left:
            return f"{self.left} of {self.of} have to be checked by a person first"
        low, high = self.interval()
        return f"{self.good} of {self.of}, {self.good / self.of:.0%} ({low:.0%} to {high:.0%})"


@dataclass(frozen=True)
class Helped:
    """If a company was helped, what it was told, and if that is told in every tender (D-085)."""

    right: bool
    said: str
    always: bool = False


def figures(runs: dict[str, dict[str, Any]], checked: dict[str, dict[str, Any]]) -> dict[str, Any]:
    """The three questions of D-077, for the companies that won. `runs` goes by tender."""
    groups: dict[str, list[bool | None]] = {BID: [], NOT_ENOUGH: []}
    total = sum(len(run["companies"]) for run in runs.values())
    for tender, run in runs.items():
        for nif, one in run["companies"].items():
            given = one["advice"]
            if not given:
                continue  # nothing was said, and the company was waiting for it
            answer = checked.get(f"{tender} {nif}", {})
            right = answer["right"] if answer.get("advice") == given else None
            groups[BID if BID in given.values() else NOT_ENOUGH].append(right)

    def of(answers: Sequence[bool | None]) -> Figure:
        return Figure(answers.count(True), len(answers), answers.count(None))

    enough = Figure(len(groups[BID]), total)
    return {ENOUGH: enough, RIGHT: of(groups[BID]), TRUE: of(groups[NOT_ENOUGH])}


def _own(name: str) -> str:
    """'Lote 2', 'lot 02' and '2' are the same lot."""
    found = re.search(r"\d+", name)
    return found[0].lstrip("0") if found else name


def _text(line: dict[str, Any]) -> str:
    quotes = [place["quote"] for place in line["where"]]
    return " ".join(pieces(" ".join([line["what"], *line.get("data", {}).values(), *quotes])))


def _warned(run: dict[str, Any], one: dict[str, Any], case: Excluded) -> Helped:
    """If each thing that the company lacked is, by its name, among the ones it has to check."""
    lines = run["report"]["requirements"]
    own, always = [], run.get("always", [])
    for check in one["checks"]:
        line = lines[check["requirement"]]
        other = case.lot and "lot" in line and _own(line["lot"]) != _own(case.lot)
        if check["state"] != "shown" and check.get("applies", True) and not other:
            own.append(line)
    said = []
    for name in case.warnings:
        found = [line for line in [*own, *always] if re.search(name, _text(line))]
        if not found:
            return Helped(False, "it did not warn of it")
        said.append(found[0])
    fixed = any(line in always for line in said)
    return Helped(True, "it warned: " + "; ".join(line["what"] for line in said), fixed)


def judged(run: dict[str, Any], case: Excluded) -> Helped:
    """If the system helped a company that did not meet a requirement, and what it said."""
    one = run["companies"][case.company]
    if not one["advice"]:
        return Helped(False, "it said nothing")
    lots = {_own(name): advice for name, advice in one["advice"].items()}
    advice = lots.get(_own(case.lot)) or lots.get("")
    if case.missing == "experience":
        return Helped(advice == NOT_ENOUGH, advice or "it said nothing of that lot")
    return _warned(run, one, case)


def _tell(runs: dict[str, dict[str, Any]], cases: Sequence[Excluded]) -> None:
    if left := [case.tender for case in cases if case.tender not in runs]:
        print(f"  not read: {', '.join(sorted(set(left)))}")
    for missing in ("experience", "not public"):
        own = [case for case in cases if case.missing == missing and case.tender in runs]
        results = [(case, judged(runs[case.tender], case)) for case in own]
        helped = sum(one.right for _, one in results)
        print(
            f"  helped, of the ones that lacked something ({missing}): {Figure(helped, len(own))}"
        )
        if fixed := sum(one.always for _, one in results):
            less = Figure(helped - fixed, len(own))
            print(f"    without the warning that is always given: {less}")
        for case, one in results:
            mark = "yes" if one.right else "NO "
            always = " (always given)" if one.always else ""
            print(f"    {mark} {case.tender} {case.company}: {one.said}{always}")
            print(f"        it lacked: {case.why}")


def _repetitions(folder: Path) -> dict[str, dict[str, dict[str, Any]]]:
    """Each repetition is told apart: the same tender three times is not three tenders."""
    found: dict[str, dict[str, dict[str, Any]]] = {}
    for (tender, repetition), run in read_runs(folder).items():
        found.setdefault(repetition, {})[tender] = run
    return found


def main(arguments: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("runs", type=Path)
    parser.add_argument("--checked", type=Path, required=True)
    parser.add_argument("--excluded", type=Path)
    options = parser.parse_args(arguments)
    checked = json.loads(options.checked.read_text(encoding="utf-8"))
    for repetition, runs in _repetitions(options.runs).items():
        print(f"repetition {repetition}, {len(runs)} tenders")
        for name, figure in figures(runs, checked).items():
            print(f"  {name}: {figure}")
    if options.excluded:
        for repetition, runs in _repetitions(options.excluded).items():
            print(f"repetition {repetition}, companies that did not meet a requirement")
            _tell(runs, read_excluded())
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
