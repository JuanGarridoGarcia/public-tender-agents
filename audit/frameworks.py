"""Competition in open procedures, with and without the contracts under a framework agreement.

Usage: python audit/frameworks.py STORE/state audit/results

The first audit took them for open tenders from February 2024 onwards, because the platform stopped
giving them their own procedure code that month. ContractingSystemCode tells them apart.

frameworks.json   shares by year of award and by procedure, from the last version of each tender
"""

import json
import sys
from pathlib import Path

import duckdb

AWARDS = """
CREATE TABLE awards AS
WITH last AS (
    SELECT tender, updated, content, procedure, system, cpv, budget
    FROM read_parquet('{store}/*/versions.parquet')
    QUALIFY row_number() OVER (PARTITION BY tender ORDER BY updated DESC, seen_at DESC, content) = 1
), lots AS (
    SELECT tender, updated, content, count(DISTINCT lot) AS lots
    FROM read_parquet('{store}/*/lots.parquet') GROUP BY ALL
), won AS (
    SELECT DISTINCT tender, updated, content, position, award_date, price, bids
    FROM read_parquet('{store}/*/results.parquet') WHERE code IN ('8', '9')
)
SELECT
    year(try_cast(award_date AS DATE)) AS year,
    procedure,
    coalesce(system, '0') IN ('3', '4') OR procedure = '7' AS under_framework,
    list_filter(cpv, lambda c: c IS NOT NULL)[1][:2] IN ('72', '48') AS it,
    bids,
    CASE WHEN coalesce(lots, 0) = 0 AND count(*) OVER (PARTITION BY tender) = 1
        AND budget > 0 AND price > 0 THEN 1 - price / budget END AS discount
FROM won JOIN last USING (tender, updated, content) LEFT JOIN lots USING (tender, updated, content)
"""
SHARES = """
SELECT {by}, count(*) AS results,
    avg((bids = 1)::INT) FILTER (bids > 0) AS single_bid,
    median(discount) AS median_discount,
    avg((abs(discount) < 1e-6)::INT) AS no_discount
FROM awards WHERE year BETWEEN 2021 AND 2026 AND {rule} GROUP BY ALL ORDER BY {by}
"""
OPEN = "procedure IN ('1', '9', '14')"
GROUPS = {
    "as in the first audit": OPEN,
    "own tenders": f"{OPEN} AND NOT under_framework",
    "own tenders, IT": f"{OPEN} AND NOT under_framework AND it",
    "under a framework agreement": "under_framework",
}
PROCEDURES = {
    "by procedure": "NOT under_framework",
    "by procedure, IT": "NOT under_framework AND it",
    "under a framework agreement, all years": "under_framework",
    "under a framework agreement, all years, IT": "under_framework AND it",
}


def main(store: str, results: str) -> None:
    with duckdb.connect() as db:
        db.execute(AWARDS.format(store=store))
        found = {}
        for name, rule in (GROUPS | PROCEDURES).items():
            by = "procedure" if name in PROCEDURES else "year"
            answer = db.execute(SHARES.format(rule=rule, by=by))
            columns = [c[0] for c in answer.description]
            found[name] = [dict(zip(columns, row, strict=True)) for row in answer.fetchall()]
    Path(results, "frameworks.json").write_text(json.dumps(found, indent=1) + "\n")


if __name__ == "__main__":
    main(*sys.argv[1:3])
