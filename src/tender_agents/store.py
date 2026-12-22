"""Keeps the tenders in Parquet files, one folder per month, and reads them with DuckDB (D-022).

A month is written whole or not at all: its folder is prepared aside and then takes the place of
the old one. Loading a month again replaces it, so it can never be there twice.
"""

import json
import shutil
from collections import Counter
from collections.abc import Iterable
from contextlib import ExitStack
from pathlib import Path
from typing import NamedTuple

import duckdb

from tender_agents.checks import check, problems
from tender_agents.placsp import FileError, Row, read_month

_KEY = "tender BIGINT, updated TIMESTAMPTZ, seen_at TIMESTAMPTZ, content VARCHAR, position INTEGER"
_ENTRY = "tender, updated, content, position"
_CRITERIA = 'STRUCT("type" VARCHAR, subtype VARCHAR, weight DOUBLE, description VARCHAR)[]'
_PROJECT = "title VARCHAR, cpv VARCHAR[], budget DOUBLE, region VARCHAR"
# Two rows with the same values here are the same row, sent twice.
_SAME = dict.fromkeys(("versions", "lots", "results", "documents", "notices"), _ENTRY) | {
    "deletions": "tender, deleted_at"
}
TABLES = {
    "versions": f"""{_KEY}, state VARCHAR, file_number VARCHAR, {_PROJECT}, contract_type VARCHAR,
        contract_subtype VARCHAR, estimated_value DOUBLE, duration DOUBLE, duration_unit VARCHAR,
        start_date VARCHAR, end_date VARCHAR, buyer_name VARCHAR, buyer_dir3 VARCHAR,
        buyer_nif VARCHAR, buyer_type VARCHAR, "procedure" VARCHAR, system VARCHAR,
        over_threshold BOOLEAN, legislation VARCHAR, funding VARCHAR, urgency VARCHAR,
        deadline_date VARCHAR, deadline_time VARCHAR, criteria {_CRITERIA},
        technical_solvency VARCHAR[], financial_solvency VARCHAR[], appeals DOUBLE,
        modifications INTEGER, link VARCHAR""",
    "lots": f"{_KEY}, lot VARCHAR, {_PROJECT}, criteria {_CRITERIA}",
    "results": f"""{_KEY}, lots VARCHAR[], code VARCHAR, award_date VARCHAR, bids DOUBLE,
        lowest_bid DOUBLE, highest_bid DOUBLE, price DOUBLE,
        winners STRUCT(nif VARCHAR, "name" VARCHAR, scheme VARCHAR)[]""",
    "documents": f"{_KEY}, kind VARCHAR, name VARCHAR, address VARCHAR, hash VARCHAR",
    "notices": f'{_KEY}, "type" VARCHAR, date VARCHAR, medium VARCHAR',
    "deletions": "tender BIGINT, deleted_at TIMESTAMPTZ, seen_at TIMESTAMPTZ",
}


def _columns(table: str) -> str:
    """The columns of a table, as DuckDB wants them to read JSON."""
    with duckdb.connect() as db:
        db.execute(f"CREATE TABLE t ({TABLES[table]})")
        kinds = db.execute("SELECT column_name, column_type FROM (DESCRIBE t)").fetchall()
    return "{" + ", ".join(f"'{n}': '{k}'" for n, k in kinds) + "}"


def _recover(store: Path, month: str = "*") -> None:
    """Put back a month whose replacement was cut between its two renames."""
    for old in store.glob(f"{month}.old"):
        folder = old.with_suffix("")
        if folder.exists():
            shutil.rmtree(old)
        else:
            old.rename(folder)


def _write_rows(entries: Iterable[dict[str, list[Row]]], folder: Path) -> int:
    """Write each table as JSON, which DuckDB can then sort without filling the memory."""
    count = 0
    with ExitStack() as opened:
        files = {t: opened.enter_context((folder / f"{t}.json").open("w")) for t in TABLES}
        for entry in entries:
            count += "versions" in entry
            for table, rows in entry.items():
                files[table].writelines(json.dumps(r, ensure_ascii=False) + "\n" for r in rows)
    return count


class Loaded(NamedTuple):
    rows: Counter[str]
    notices: list[str]


def write_month(entries: Iterable[dict[str, list[Row]]], folder: Path, accept: str = "") -> Loaded:
    """Write one month. Exact copies of an entry are kept once, with the first time it was seen.

    A month with a fault (D-024) is refused, unless `accept` has the reason to take it.
    """
    aside, old = folder.with_name(f".loading-{folder.name}"), folder.with_name(f"{folder.name}.old")
    # What a load that was killed left here.
    shutil.rmtree(aside, ignore_errors=True)
    _recover(folder.parent, folder.name)
    new = aside / "month"
    new.mkdir(parents=True)
    try:
        counts = Counter({"entries": _write_rows(entries, aside)})
        if not counts["entries"]:
            raise FileError("the file has no tenders")
        with duckdb.connect() as db:
            for table, same in _SAME.items():
                kind = f"format='newline_delimited', columns={_columns(table)}"
                source = f"read_json('{aside}/{table}.json', {kind})"
                [(counts[table],)] = db.execute(
                    f"COPY (SELECT DISTINCT ON ({same}) * FROM {source}"
                    f" ORDER BY {same}, seen_at)"
                    f" TO '{new}/{table}.parquet' (FORMAT parquet, COMPRESSION zstd)"
                ).fetchall()
        faults, notices = check(new, folder.parent, folder.name)
        if faults and not accept:
            raise FileError("it looks broken: " + "; ".join(faults))
        if faults:
            notices = [f"ACCEPTED, {accept}: {fault}" for fault in faults] + notices
        if folder.exists():
            folder.rename(old)
        new.rename(folder)
        shutil.rmtree(old, ignore_errors=True)
    finally:
        shutil.rmtree(aside, ignore_errors=True)
    return Loaded(counts, notices)


def load_month(file: Path, store: Path, accept: str = "") -> Loaded:
    return write_month(read_month(file), store / file.stem, accept)


def connect(store: Path) -> duckdb.DuckDBPyConnection:
    """A database with one view per table, and `problems`. An entry in two months counts once."""
    _recover(store)
    db = duckdb.connect()
    for table, same in _SAME.items():
        db.execute(
            f"CREATE VIEW {table} AS"
            f" SELECT * FROM read_parquet('{store}/[0-9]*[0-9]/{table}.parquet')"
            f" QUALIFY row_number() OVER (PARTITION BY {same} ORDER BY seen_at) = 1"
        )
    db.execute(f"CREATE VIEW problems AS {problems()}")
    return db
