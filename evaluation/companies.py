"""Writes the public contracts of the company that won each practice tender (D-078). It is free.

Usage: python -m evaluation.companies STORES OUTPUT.json [--excluded | --rehearsal], with the two
stores in STORES/state and STORES/regions. The contracts are the ones known on the day the tender
was published (D-029). Only companies: a person who works alone is left out. With `--excluded` it
writes the companies of `excluded.json` instead, which did not meet a requirement (D-084), and with
`--rehearsal` the ones that won the five tenders of the rehearsal (D-076, D-100).
"""

import argparse
import json
import re
import sys
from collections.abc import Collection, Sequence
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass
from datetime import date
from hashlib import sha256
from itertools import repeat
from pathlib import Path
from typing import Any

from evaluation.keys import REHEARSAL
from tender_agents import past
from tender_agents.company import Contract, Tender, is_company
from tender_agents.past import Database, contracts_at, open_past

PRACTICE = Path(__file__).parent / "practice.txt"
EXCLUDED = Path(__file__).parent / "excluded.json"
MISSING = ("experience", "not public")
_PERSON = re.compile(r"[XYZ\d]\d{7}[A-Z]")
_WINNERS = """
    SELECT DISTINCT w.nif FROM (SELECT unnest(winners) AS w FROM awards
        WHERE tender = ? AND code IN ('8', '9') AND known_until = 'infinity') ORDER BY 1"""


@dataclass(frozen=True)
class Case:
    tender: Tender
    companies: dict[str, list[Contract]]


@dataclass(frozen=True)
class Excluded:
    """A company that was left out because it lacked something, as an official document says."""

    tender: str
    company: str  # its number, or its name if it has never won a public contract
    missing: str  # "experience" can be seen in the public contracts, and the rest cannot
    why: str
    source: str
    page: str = ""  # the official register has no pages
    lot: str = ""
    warnings: tuple[str, ...] = ()  # what the report has to name, if it is not public

    def __post_init__(self) -> None:
        if self.missing not in MISSING or (self.missing == "not public") != bool(self.warnings):
            raise ValueError(f"{self.tender}: what it lacked is not well said")
        if not self.company or _PERSON.fullmatch(self.company):
            raise ValueError(f"{self.tender}: {self.company} is not a company")


def made_by() -> str:
    """The fingerprint of the programs that take the contracts from the public record (E-058)."""
    programs = (Path(__file__), Path(past.__file__))
    return sha256(b"".join(one.read_bytes() for one in programs)).hexdigest()


def read_excluded(path: Path | None = None) -> list[Excluded]:
    cases = json.loads((path or EXCLUDED).read_text(encoding="utf-8"))
    return [Excluded(**one | {"warnings": tuple(one.get("warnings", ()))}) for one in cases]


def practice() -> list[str]:
    return PRACTICE.read_text(encoding="utf-8").split()


def rehearsal() -> list[str]:
    """Only the ones that have their key, so it is written before anything reads them (D-076)."""
    return sorted(path.stem for path in REHEARSAL.glob("*.json"))


def winners(db: Database, tender: int) -> list[str]:
    """The companies that won it, as the last record says it."""
    found = db.execute(_WINNERS, [tender]).fetchall()
    return [nif for (nif,) in found if nif and is_company(nif)]


def case_of(stores: Path, tender: str, companies: Sequence[str] = ()) -> dict[str, Any]:
    """With the companies that won it, or with the ones that are given."""
    with open_past(stores / "state") as state, open_past(stores / "regions") as regions:
        for db in (state, regions):
            db.execute("SET threads = 1")
        about = state.execute(
            "SELECT title, cpv, estimated_value, budget, known_from, duration, duration_unit"
            " FROM timeline WHERE tender = ? AND state = 'PUB' ORDER BY known_from LIMIT 1",
            [int(tender)],
        ).fetchone()
        if not about:
            raise ValueError(f"{tender} was never published")
        title, cpv, value, budget, moment, duration, unit = about
        # The first announcement can come without its lots, and another one brings them days later.
        [lots] = state.execute(
            "SELECT lots FROM tenders WHERE tender = ? AND state = 'PUB' AND len(lots) > 0"
            " ORDER BY known_from LIMIT 1",
            [int(tender)],
        ).fetchone() or [[]]
        days = {"ANN": 365.25, "MON": 30.4375, "DAY": 1}.get(unit, 0) * (duration or 0)
        return {
            "tender": tender,
            "title": title,
            "cpv": cpv,
            "value": value,
            "budget": budget,
            "day": moment.date(),
            "days": round(days) or None,
            "lots": {one["lot"]: one["title"] for one in lots if one["title"]},
            "companies": {
                nif: contracts_at(state, nif, moment) + contracts_at(regions, nif, moment)
                for nif in companies or winners(state, int(tender))
            },
        }


def write_cases(stores: Path, wanted: dict[str, list[str]], path: Path) -> list[str]:
    """Writes the cases of those tenders, and gives the ones that have no company."""
    with ProcessPoolExecutor(4) as pool:
        cases = list(pool.map(case_of, repeat(stores), wanted, wanted.values()))
    text = json.dumps(
        {"made by": made_by(), "cases": cases}, ensure_ascii=False, indent=1, default=str
    )
    path.write_text(text + "\n", encoding="utf-8")
    return [case["tender"] for case in cases if not case["companies"]]


def read_cases(path: Path, known: Collection[str] = ()) -> dict[str, Case]:
    """The cases of the file. A tender that is not for practice is refused, and an old file too.

    Only the program that opens the exam says which others it can read (D-102).
    """
    known = known or {*practice(), *rehearsal(), *(one.tender for one in read_excluded())}
    cases = {}
    content = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(content, dict) or content["made by"] != made_by():
        raise ValueError(f"{path} was made with another version of the program: make it again")
    for one in content["cases"]:
        number, companies = str(one.pop("tender")), one.pop("companies")
        if number not in known:
            raise ValueError(f"{number} is not one of the practice tenders")
        for contracts in companies.values():
            for contract in contracts:
                contract["awarded"] = date.fromisoformat(contract["awarded"])
        cases[number] = Case(Tender(**one | {"day": date.fromisoformat(one["day"])}), companies)
    return cases


def main(arguments: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stores", type=Path)
    parser.add_argument("output", type=Path)
    which = parser.add_mutually_exclusive_group()
    which.add_argument("--excluded", action="store_true")
    which.add_argument("--rehearsal", action="store_true", help="the companies that won those five")
    options = parser.parse_args(arguments)
    wanted: dict[str, list[str]] = {
        tender: [] for tender in (rehearsal() if options.rehearsal else practice())
    }
    if options.excluded:
        wanted = {}
        for one in read_excluded():
            wanted.setdefault(one.tender, []).append(one.company)
    without = write_cases(options.stores, wanted, options.output)
    print(f"{len(wanted)} tenders, without a company: {without}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
