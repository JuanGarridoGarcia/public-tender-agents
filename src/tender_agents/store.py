"""Keeps the tenders in Parquet files, one folder per month, and reads them with DuckDB (D-022).

A month is written whole or not at all: its folder is prepared aside and then takes the place of
the old one. Loading a month again replaces it, so it can never be there twice.
"""

import json
import shutil
import tempfile
from collections import Counter
from collections.abc import Iterable
from pathlib import Path

import duckdb

from tender_agents.placsp import FileError, Row, read_month

_KEY = "tender BIGINT, updated TIMESTAMPTZ, seen_at TIMESTAMPTZ, content VARCHAR, position INTEGER"
_CRITERIA = 'STRUCT("type" VARCHAR, subtype VARCHAR, weight DOUBLE, description VARCHAR)[]'
_PROJECT = "title VARCHAR, cpv VARCHAR[], budget DOUBLE, region VARCHAR"
# Two rows with the same values here are the same row, sent twice.
_SAME = "tender, updated, content, position"
TABLES = {
    "versions": f"""{_KEY}, state VARCHAR, file_number VARCHAR, {_PROJECT}, contract_type VARCHAR,
        estimated_value DOUBLE, duration DOUBLE, duration_unit VARCHAR, start_date VARCHAR,
        end_date VARCHAR, buyer_name VARCHAR, buyer_dir3 VARCHAR, buyer_nif VARCHAR,
        buyer_type VARCHAR, "procedure" VARCHAR, urgency VARCHAR, deadline_date VARCHAR,
        deadline_time VARCHAR, criteria {_CRITERIA}, technical_solvency VARCHAR[],
        financial_solvency VARCHAR[], appeals DOUBLE, modifications INTEGER, link VARCHAR""",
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


def _recover(store: Path) -> None:
    """Put back a month whose replacement was cut between its two renames."""
    for old in store.glob("*.old"):
        month = old.with_suffix("")
        if month.exists():
            shutil.rmtree(old)
        else:
            old.rename(month)


def write_month(entries: Iterable[dict[str, list[Row]]], folder: Path) -> Counter[str]:
    """Write one month. Exact copies of an entry are kept once, with the first time it was seen."""
    folder.parent.mkdir(parents=True, exist_ok=True)
    _recover(folder.parent)
    old = folder.with_name(folder.name + ".old")
    counts: Counter[str] = Counter()
    with tempfile.TemporaryDirectory(dir=folder.parent, prefix=".loading-") as aside:
        new = Path(aside) / "month"
        new.mkdir()
        files = {t: (Path(aside) / f"{t}.json").open("w") for t in TABLES}
        for entry in entries:
            counts["entries"] += "versions" in entry
            for table, rows in entry.items():
                files[table].writelines(json.dumps(r, ensure_ascii=False) + "\n" for r in rows)
        for f in files.values():
            f.close()
        if not counts["entries"]:
            raise FileError("the file has no tenders")
        with duckdb.connect() as db:
            for table in TABLES:
                key = "tender, deleted_at" if table == "deletions" else _SAME
                keep, order = f"SELECT DISTINCT ON ({key}) *", f"{key}, seen_at"
                [(rows,)] = db.execute(
                    f"COPY ({keep} FROM read_json('{aside}/{table}.json',"
                    f" format='newline_delimited', columns={_columns(table)}) ORDER BY {order})"
                    f" TO '{new}/{table}.parquet' (FORMAT parquet, COMPRESSION zstd)"
                ).fetchall()
                counts[table] = rows
        if folder.exists():
            folder.rename(old)
        new.rename(folder)
        shutil.rmtree(old, ignore_errors=True)
    return counts


def load_month(file: Path, store: Path) -> Counter[str]:
    return write_month(read_month(file), store / file.stem)


def connect(store: Path) -> duckdb.DuckDBPyConnection:
    """A database with one view per table. The same entry in two months counts once."""
    _recover(store)
    db = duckdb.connect()
    for table in TABLES:
        source = f"read_parquet('{store}/[0-9]*[0-9]/{table}.parquet')"
        if table != "deletions":
            source += f" QUALIFY row_number() OVER (PARTITION BY {_SAME} ORDER BY seen_at) = 1"
        db.execute(f"CREATE VIEW {table} AS SELECT * FROM {source}")  # noqa: S608
    return db
