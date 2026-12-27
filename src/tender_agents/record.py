"""The public record and the price model, seen from the day each tender was published (D-089).

Nobody gives a date. It looks for the day of the tender, and answers with what was known then. So
nobody can ask for the future, not even by mistake.

A wrong request raises `ToolError`, whose text says how to ask well.
"""

import json
from collections.abc import Sequence
from datetime import UTC, datetime
from pathlib import Path
from threading import Lock
from typing import Any

from tender_agents.company import is_company
from tender_agents.engine import LIBRARY
from tender_agents.forecast import PriceModel
from tender_agents.past import Database, contracts_at, open_past
from tender_agents.prices import prepare
from tender_agents.release import RECORDS, released
from tender_agents.tools import ToolError

STORES = ("state", "regions")


class Record:
    """What the program asks for. Several agents can ask at once."""

    def __init__(
        self,
        stores: Path,
        models: Path,
        library: Path = LIBRARY,
        records: Sequence[Path] = RECORDS,
    ) -> None:
        """`models` has one folder for each version of the price model, such as `version_2`."""
        self._stores, self._models, self._library = stores, models, library
        self._records = records
        self._dbs = [open_past(stores / name) for name in STORES]
        self._examples: Database | None = None  # what the price model asks, when it is needed
        self._versions: dict[int, PriceModel] = {}
        self._lock = Lock()

    def published(self, tender: int) -> datetime:
        """When it was known for the first time that the tender was open."""
        row = (
            self._dbs[0]
            .cursor()  # a connection serves one request at a time
            .execute(
                "SELECT min(known_from) FROM timeline WHERE tender = ? AND state = 'PUB'",
                [_number(tender)],
            )
            .fetchone()
        )
        if row is None or row[0] is None:
            raise ToolError(f"There is no published tender {tender}. Use its number, as 20845616.")
        moment: datetime = row[0]
        return moment

    def contracts(self, tender: int, company: str) -> list[dict[str, Any]]:
        """The public contracts that a company had won when the tender was published."""
        nif = company.strip().upper() if isinstance(company, str) else ""
        if not is_company(nif):
            # What was asked is not repeated: it can be the number of a person, and this is logged.
            raise ToolError("That is not the tax number of a company, such as B82387770.")
        moment = self.published(tender)
        return [one for db in self._dbs for one in contracts_at(db.cursor(), nif, moment)]

    def price(self, tender: int) -> list[dict[str, Any]]:
        """The chance of a single bid and the winning discount, of the tender or of each lot."""
        record = record_for(self.published(tender), self._records)
        with self._lock:  # the first request takes half a minute, and the others wait for it
            if self._examples is None:
                db = open_past(self._stores / STORES[0])
                prepare(db)
                self._examples = db
            rows = self._examples.execute(
                "SELECT * FROM examples WHERE tender = ? ORDER BY lot", [tender]
            )
            names = [column[0] for column in rows.description]
            examples = [dict(zip(names, row, strict=True)) for row in rows.fetchall()]
            model = self._version(record)
        if not examples:
            raise ToolError(
                f"There is no forecast for {tender}: it has no budget, or it is not an open tender"
                " (framework agreements, dynamic systems and negotiated ones are out)."
            )
        marks = record["marks"]  # the newest version has no exam yet (D-046)
        right = round(marks["IT"]["inside the range"], 2) if marks else None
        answers = []
        for one in examples:
            said = model.forecast(one)
            answers.append(
                {
                    "lot": one["lot"],
                    "budget": one["budget"],
                    "single bid": round(said.single, 3),
                    "discount": {
                        "low": said.low,
                        "middle": round(said.middle, 3),
                        "high": said.high,
                    },
                    "range is right": right,
                    "version": record["version"],
                }
            )
        return answers

    def _version(self, record: dict[str, Any]) -> PriceModel:
        version: int = record["version"]
        if version not in self._versions:
            folder = self._models / f"version_{version}"
            self._versions[version] = released(folder, self._library, record["path"])
        return self._versions[version]


def record_for(moment: datetime, records: Sequence[Path] = RECORDS) -> dict[str, Any]:
    """The newest version of the price model that had learnt nothing after a moment."""
    known: list[dict[str, Any]] = [json.loads(one.read_text()) | {"path": one} for one in records]
    fit = [one for one in known if _day(one["learnt until"]) <= moment]
    if not fit:
        first = min(one["learnt until"] for one in known)
        raise ToolError(
            f"There is no forecast for tenders published before {first}: every version of the"
            " price model may have learnt from how they ended."
        )
    return max(fit, key=lambda one: _day(one["learnt until"]))


def _day(written: str) -> datetime:
    return datetime.fromisoformat(written).replace(tzinfo=UTC)


def _number(tender: int) -> int:
    if type(tender) is not int or not 0 < tender < 2**63:
        raise ToolError("That is not the number of a tender, such as 20845616.")
    return tender
