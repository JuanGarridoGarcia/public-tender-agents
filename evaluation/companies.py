"""Writes the public contracts of the company that won each practice tender (D-078). It is free.

Usage: python -m evaluation.companies STORES OUTPUT.json, with the two stores in STORES/state and
STORES/regions. The contracts are the ones known on the day the tender was published (D-029).
Only companies: a person who works alone is left out.
"""

import json
import re
import sys
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Any

from tender_agents.company import Contract, Tender
from tender_agents.past import Database, contracts_at, open_past

PRACTICE = Path(__file__).parent / "practice.txt"
# B88888888 is what a buyer writes when there is no number yet (E-020).
_COMPANY = re.compile(r"[A-HJNP-SUVW](?!(\d)\1{6})\d{7}[0-9A-J]")
_WINNERS = """
    SELECT DISTINCT w.nif FROM (SELECT unnest(winners) AS w FROM awards
        WHERE tender = ? AND code IN ('8', '9') AND known_until = 'infinity') ORDER BY 1"""


@dataclass(frozen=True)
class Case:
    tender: Tender
    companies: dict[str, list[Contract]]


def is_company(nif: str) -> bool:
    return bool(_COMPANY.fullmatch(nif))


def practice() -> list[str]:
    return PRACTICE.read_text(encoding="utf-8").split()


def winners(db: Database, tender: int) -> list[str]:
    """The companies that won it, as the last record says it."""
    found = db.execute(_WINNERS, [tender]).fetchall()
    return [nif for (nif,) in found if nif and is_company(nif)]


def case_of(stores: Path, tender: str) -> dict[str, Any]:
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
        days = {"ANN": 365.25, "MON": 30.4375, "DAY": 1}.get(unit, 0) * (duration or 0)
        return {
            "tender": tender,
            "title": title,
            "cpv": cpv,
            "value": value,
            "budget": budget,
            "day": moment.date(),
            "days": round(days) or None,
            "companies": {
                nif: contracts_at(state, nif, moment) + contracts_at(regions, nif, moment)
                for nif in winners(state, int(tender))
            },
        }


def read_cases(path: Path) -> dict[str, Case]:
    """The cases of the file. A tender that is not for practice is refused."""
    cases = {}
    for one in json.loads(path.read_text(encoding="utf-8")):
        number, companies = str(one.pop("tender")), one.pop("companies")
        if number not in practice():
            raise ValueError(f"{number} is not one of the practice tenders")
        for contracts in companies.values():
            for contract in contracts:
                contract["awarded"] = date.fromisoformat(contract["awarded"])
        cases[number] = Case(Tender(**one | {"day": date.fromisoformat(one["day"])}), companies)
    return cases


def main(stores: Path, output: Path) -> None:
    tenders = practice()
    with ProcessPoolExecutor(4) as pool:
        cases = list(pool.map(case_of, [stores] * len(tenders), tenders))
    text = json.dumps(cases, ensure_ascii=False, indent=1, default=str)
    output.write_text(text + "\n", encoding="utf-8")
    without = [case["tender"] for case in cases if not case["companies"]]
    print(f"{len(cases)} tenders, without a company: {without}")


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]))
