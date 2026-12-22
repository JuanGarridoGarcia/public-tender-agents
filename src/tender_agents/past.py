"""What was known about the tenders at each moment. The model and the tools only read from here.

A version of a tender is known from the moment in which a file of the platform brought it (D-025),
until another version replaces it or the platform takes the tender off. So "what was known at a
moment" is always the same condition:

    known_from <= moment AND moment < known_until

`open_past` gives a database with three tables, all with those two columns:

- `tenders`: every version, with the fields of `TENDER`, its lots and its documents.
- `published`: the tenders as they were published, one row for each. It is what a model learns from.
- `awards`: who won and for how much, for the history of companies and buyers.
"""

from datetime import datetime
from pathlib import Path
from typing import Any

import duckdb

from tender_agents.store import connect

# Nothing else is shown. A new field of the store stays hidden until it is added here.
TENDER = (
    "state file_number title cpv budget region contract_type contract_subtype estimated_value"
    " duration duration_unit start_date end_date buyer_name buyer_dir3 buyer_nif buyer_type"
    " procedure system over_threshold legislation funding urgency deadline_date deadline_time"
    " criteria technical_solvency financial_solvency"
)
LOT = "lot title cpv budget region criteria"
DOCUMENT = "kind name address hash"
AWARD = "position lots code award_date bids lowest_bid highest_bid price winners"
# Until this day the platform did not say in the first version that a tender had lots (D-026).
LOTS_SINCE = "2022-08-01"

_ONE = "tender, updated, content"  # what identifies a version


def _columns(fields: str, table: str) -> str:
    return ", ".join(f'{table}."{field}"' for field in fields.split())


def _listed(table: str, fields: str) -> str:
    row = ", ".join(f'"{field}" := "{field}"' for field in fields.split())
    return (
        f"SELECT {_ONE}, list(struct_pack({row}) ORDER BY position) AS {table}"
        f" FROM main.{table} GROUP BY ALL"
    )


# The versions of a file can replace one another at once. Only the last one was ever known.
_VIEWS = {
    "timeline": f"""
        WITH ends AS (
            SELECT v.*, lead(v.seen_at) OVER (
                PARTITION BY tender ORDER BY v.seen_at, v.updated, content) AS replaced,
                (SELECT min(d.seen_at) FROM deletions d WHERE d.tender = v.tender
                AND (d.seen_at > v.seen_at
                    OR d.seen_at = v.seen_at AND d.deleted_at >= v.updated)) AS taken_off
            FROM versions v
        )
        SELECT * EXCLUDE (seen_at, replaced, taken_off), seen_at AS known_from,
            coalesce(least(replaced, taken_off), 'infinity'::TIMESTAMPTZ) AS known_until
        FROM ends WHERE seen_at < known_until""",
    "own_lots": _listed("lots", LOT),
    "own_documents": _listed("documents", DOCUMENT),
    "tenders": f"""
        SELECT t.tender, t.known_from, t.known_until, {_columns(TENDER, "t")},
            coalesce(l.lots, []) AS lots, coalesce(d.documents, []) AS documents
        FROM timeline t
        LEFT JOIN own_lots l USING ({_ONE}) LEFT JOIN own_documents d USING ({_ONE})""",
    "awards": f"""
        SELECT t.tender, t.known_from, t.known_until, {_columns(AWARD, "r")},
            {_columns("cpv budget buyer_nif buyer_dir3 procedure system", "t")}
        FROM timeline t JOIN results r USING ({_ONE})""",
    "published": f"""
        WITH first AS (
            SELECT * FROM tenders WHERE state = 'PUB'
            QUALIFY row_number() OVER (PARTITION BY tender ORDER BY known_from) = 1
        ), later AS (
            SELECT tender, min_by(lots, known_from) AS lots
            FROM timeline JOIN own_lots USING ({_ONE}) GROUP BY tender
        )
        SELECT first.* REPLACE (if(len(first.lots) = 0 AND first.known_from < '{LOTS_SINCE}', coalesce(later.lots, []), first.lots) AS lots),
            coalesce(len(first.lots) = 0 AND first.known_from < '{LOTS_SINCE}'
                AND len(later.lots) > 0, false) AS borrowed
        FROM first LEFT JOIN later USING (tender)
        WHERE NOT EXISTS (FROM awards a
            WHERE a.tender = first.tender AND a.known_from <= first.known_from)""",
}


def open_past(store: Path) -> duckdb.DuckDBPyConnection:
    db = connect(store)
    for name, question in _VIEWS.items():
        db.execute(f"CREATE VIEW {name} AS {question}")
    return db


def tender_at(
    db: duckdb.DuckDBPyConnection, tender: int, moment: datetime
) -> dict[str, Any] | None:
    """A tender as it was known at a moment, or nothing if it was not known yet."""
    answer = db.execute(
        "SELECT * EXCLUDE (known_from, known_until) FROM tenders"
        " WHERE tender = ? AND known_from <= ? AND ? < known_until",
        [tender, moment, moment],
    )
    names = [column[0] for column in answer.description]
    row = answer.fetchone()
    return dict(zip(names, row, strict=True)) if row else None
