"""What was known about the tenders at each moment. The model and the tools only read from here.

A version of a tender is known from the moment in which a file of the platform brought it (D-025),
until another version replaces it or the platform takes the tender off. So "what was known at a
moment" is always the same condition:

    known_from <= moment AND moment < known_until

`open_past` gives a database with three tables:

- `tenders`: every version, with the fields of `TENDER`, its lots and its documents.
- `published`: the tenders as they were published, one row for each. It is what a model learns from.
- `awards`: who won and for how much, for the history of companies and buyers.
"""

import re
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
# What the history needs to know about the tender of each award.
ABOUT = (
    "title cpv budget region duration duration_unit start_date end_date"
    " buyer_name buyer_dir3 buyer_nif procedure system"
)
# Before this day the first version did not say that a tender had lots (D-026).
LOTS_SINCE = "2022-08-01"

type Database = duckdb.DuckDBPyConnection

_ONE = "tender, updated, content"  # what tells a version apart


def _columns(fields: str, table: str) -> str:
    return ", ".join(f'{table}."{field}"' for field in fields.split())


def _listed(table: str, fields: str) -> str:
    row = ", ".join(f'"{field}" := "{field}"' for field in fields.split())
    return (
        f"SELECT {_ONE}, list(struct_pack({row}) ORDER BY position) AS {table}"
        f" FROM main.{table} GROUP BY ALL"
    )


_VIEWS = {
    # A file can bring several versions of a tender. Only the last one was ever known.
    "timeline": """
        SELECT * EXCLUDE (seen_at, next), seen_at AS known_from,
            coalesce(next, 'infinity'::TIMESTAMPTZ) AS known_until
        FROM (
            SELECT *, lead(seen_at) OVER (
                PARTITION BY tender ORDER BY seen_at, updated, content) AS next
            FROM (FROM versions UNION ALL BY NAME
                SELECT tender, deleted_at AS updated, seen_at FROM deletions)
        ) WHERE content IS NOT NULL AND known_from < known_until""",
    "own_lots": _listed("lots", LOT),
    "own_documents": _listed("documents", DOCUMENT),
    "tenders": f"""
        SELECT t.tender, t.known_from, t.known_until, {_columns(TENDER, "t")},
            coalesce(l.lots, []) AS lots, coalesce(d.documents, []) AS documents
        FROM timeline t
        LEFT JOIN own_lots l USING ({_ONE}) LEFT JOIN own_documents d USING ({_ONE})""",
    "awards": f"""
        SELECT t.tender, t.known_from, t.known_until, {_columns(AWARD, "r")},
            {_columns(ABOUT, "t")}
        FROM timeline t JOIN results r USING ({_ONE})""",
    # In 2021 the lots appeared as each one was awarded, so the longest list is the whole one.
    # If several are as long, the first of them: a later one can bring codes that were changed.
    # When a version stopped being known is hidden here, because it was not known then. A tender
    # that nobody won can be published again, but one with a winner has already shown its price.
    "published": f"""
        WITH first AS (
            SELECT * EXCLUDE known_until FROM tenders WHERE state = 'PUB'
            QUALIFY row_number() OVER (PARTITION BY tender ORDER BY known_from) = 1
        ), later AS (
            SELECT tender, max_by(lots, (len(lots), -epoch_us(known_from))) AS lots
            FROM timeline JOIN own_lots USING ({_ONE}) GROUP BY tender
        ), joined AS (
            SELECT first.*, later.lots AS later_lots, len(first.lots) = 0
                AND known_from < '{LOTS_SINCE}' AND later.lots IS NOT NULL AS lots_from_later
            FROM first LEFT JOIN later USING (tender)
        )
        SELECT * EXCLUDE later_lots REPLACE (if(lots_from_later, later_lots, lots) AS lots)
        FROM joined j WHERE NOT EXISTS (
            FROM awards a WHERE a.tender = j.tender AND a.known_from <= j.known_from
                AND a.code IN ('8', '9'))""",
}


def open_past(store: Path) -> duckdb.DuckDBPyConnection:
    db = connect(store)
    for name, question in _VIEWS.items():
        db.execute(f"CREATE VIEW {name} AS {question}")
    return db


def tender_at(
    db: duckdb.DuckDBPyConnection, tender: int, moment: datetime
) -> dict[str, Any] | None:
    """A tender as it was known at a moment, or nothing if it was not known."""
    answer = db.execute(
        "SELECT * EXCLUDE (known_from, known_until) FROM tenders"
        " WHERE tender = ? AND known_from <= ? AND ? < known_until",
        [tender, moment, moment],
    )
    names = [column[0] for column in answer.description]
    rows = answer.fetchall()
    return dict(zip(names, rows[0], strict=True)) if rows else None


# Buyers write B00000000 or U88888888 when a winner has no number yet. It is nobody's (E-020).
_FILLER = re.compile(r".(\d)\1{6}")

# The rows of one company among the awards of its tenders, as they were known at $moment.
_CONTRACTS = """
    WITH won AS (
        SELECT *, min(known_from) OVER (PARTITION BY tender, lots)::DATE AS first_day,
            -- Some buyers write the year with two digits, and 2020 arrives as the year 20.
            try_cast(regexp_replace(award_date, '^00', '20') AS DATE) AS written
        FROM awards WHERE tender IN ({tenders}) AND known_from <= $moment AND code IN ('8', '9')
            AND len(list_filter(winners, lambda w: w.nif = $nif)) > 0
    ), own AS (
        SELECT won.*, coalesce(written BETWEEN DATE '2000-01-01' AND first_day + 1, false)
                AS exact_date,
            list_filter(l.lots, lambda x: list_contains(won.lots, x.lot)) AS parts,
            -- Some records give the length, and others the first and the last day.
            coalesce(round(duration * CASE duration_unit
                    WHEN 'ANN' THEN 365.25 WHEN 'MON' THEN 30.4375 WHEN 'DAY' THEN 1 END),
                try_cast(end_date AS DATE) - try_cast(start_date AS DATE) + 1) AS length
        FROM won LEFT JOIN (
            SELECT tender, known_from, lots FROM (FROM timeline WHERE tender IN ({tenders}))
            JOIN (FROM own_lots WHERE tender IN ({tenders})) USING ({one})
        ) l USING (tender, known_from) WHERE $moment < won.known_until
    )
    SELECT DISTINCT if(exact_date, written, first_day) AS awarded, exact_date, tender, title,
        list_transform(coalesce(parts, []), lambda x: x.title) AS lots,
        coalesce(nullif(flatten(list_transform(parts, lambda x: x.cpv)), []), cpv) AS cpv,
        buyer_name, price, system IN ('1', '2') AS framework,
        if(length > 0, length, NULL)::INTEGER AS days
    FROM own ORDER BY ALL DESC"""


def contracts_at(db: duckdb.DuckDBPyConnection, nif: str, moment: datetime) -> list[dict[str, Any]]:
    """The public contracts that a company had won, as they were known at a moment.

    It is only what can be seen: a company can have private contracts, and others won in a joint
    venture, whose members are not published. `days` is how long the contract lasts, if it says so.
    """
    if _FILLER.match(nif):
        return []
    found = db.execute(
        "SELECT DISTINCT tender FROM results"
        " WHERE len(list_filter(winners, lambda w: w.nif = ?)) > 0",
        [nif],
    ).fetchall()
    tenders = ", ".join(str(tender) for (tender,) in found)
    question = _CONTRACTS.format(tenders=tenders, one=_ONE)
    answer = db.execute(question, {"nif": nif, "moment": moment})
    names = [column[0] for column in answer.description]
    return [dict(zip(names, row, strict=True)) for row in answer.fetchall()]
