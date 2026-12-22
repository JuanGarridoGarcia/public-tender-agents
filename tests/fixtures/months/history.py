"""Writes history.json: the summary of every loaded month, and of one month broken in 13 ways.

Usage: python tests/fixtures/months/history.py STORE

It has only shares and counts, nothing of any tender. T2.9 judges it with the rules of D-024.
"""

import json
import shutil
import sys
import tempfile
from pathlib import Path

import duckdb

from tender_agents.checks import PROBLEMS, summarise

BROKEN = "202611"
NOBODY = "[{'nif': NULL::VARCHAR, 'name': NULL::VARCHAR, 'scheme': 'NIF'}]"
# What is broken: the table, how its columns are read and which rows.
WAYS = {
    "no weights": ("versions", "* REPLACE (criteria[:0] AS criteria)", ""),
    "no budget": ("versions", "* REPLACE (0::DOUBLE AS budget)", ""),
    "no weights in 60 %": (
        "versions",
        "* REPLACE (if(tender % 10 < 6, criteria[:0], criteria) AS criteria)",
        "",
    ),
    "no budget in 30 %": ("versions", "* REPLACE (if(tender % 10 < 3, 0, budget) AS budget)", ""),
    "new state in 2 %": ("versions", "* REPLACE (if(tender % 50 = 0, 'NEW', state) AS state)", ""),
    "deadline as text": ("versions", "* REPLACE ('17/11/2026' AS deadline_date)", ""),
    "no winners": ("results", "* REPLACE (winners[:0] AS winners)", ""),
    "winners without number": ("results", f"* REPLACE ({NOBODY} AS winners)", ""),
    "prices x 100": ("results", "* REPLACE (price * 100 AS price)", ""),
    "no documents": ("documents", "*", "LIMIT 0"),
    "no lots": ("lots", "*", "LIMIT 0"),
    "no notices": ("notices", "*", "LIMIT 0"),
    "half of the records": ("versions", "*", "WHERE tender % 2 = 0"),
}
FIELDS: dict[str, None] = {}


def in_short(month: Path) -> list[object]:
    """Without the names of the shares, which are the same in every month."""
    summary = summarise(month)
    FIELDS.update(dict.fromkeys(summary.fields))
    return [
        summary.records,
        [round(share, 3) for share in summary.fields.values()],
        [round(summary.problems.get(problem, 0.0), 3) for problem in PROBLEMS],
        {code: round(share, 3) for code, share in summary.unknown.items()},
    ]


def broken(month: Path, table: str, columns: str, rows: str) -> list[object]:
    with tempfile.TemporaryDirectory() as aside, duckdb.connect() as db:
        copy = Path(aside) / month.name
        shutil.copytree(month, copy)
        source = month / f"{table}.parquet"
        db.execute(f"COPY (SELECT {columns} FROM '{source}' {rows}) TO '{copy / source.name}'")
        return in_short(copy)


def main(store: Path) -> None:
    months = {
        dataset: {m.name: in_short(m) for m in sorted((store / dataset).glob("[0-9]*[0-9]"))}
        for dataset in ("state", "regions")
    }
    ways = {name: broken(store / "state" / BROKEN, *way) for name, way in WAYS.items()}
    text = json.dumps(
        {"fields": [*FIELDS], "problems": PROBLEMS, "months": months, "broken": ways},
        separators=(",", ":"),
    )
    Path(__file__).with_name("history.json").write_text(text.replace("},", "},\n") + "\n")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
