"""Checks the months of tenders, with two levels (D-024).

A fault shows that the file is broken: a field that nearly stops arriving, a strange value that is
suddenly everywhere, or codes that nobody knows. Then the month is refused. A strange value in one
tender refuses nothing and is never changed: the view `problems` says which ones there are, and
whoever uses the data decides.
"""

from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path
from statistics import median

import duckdb

# The codes of the platform until November 2026. One that is not here is looked at and added.
CODES = {
    ("versions", "state"): "PRE PUB EV ADJ RES ANUL CERR",
    ("versions", "contract_type"): "1 2 3 7 8 21 22 31 32 40 50 999",
    ("versions", "procedure"): "1 2 3 4 5 7 8 9 10 11 12 13 14 100 999",
    ("versions", "system"): "0 1 2 3 4",
    ("versions", "urgency"): "1 2 3",
    ("versions", "duration_unit"): "DAY MON ANN",
    ("results", "code"): "1 2 3 4 5 6 7 8 9 10",
}
MOST_UNKNOWN = 0.01
# A field is watched if at least half of the records usually have it, and it is lost if its share
# falls to less than half of what is usual in the months around.
USUAL, LOST = 0.5, 0.5
# A strange value is a fault if it takes this share of the records more than usual.
SUDDEN = 0.25
AROUND = 12
FEWEST = 6

TABLES = ("versions", "results", "lots", "documents", "notices")

_ENTRY = "tender, updated, seen_at, content"
_KEYS = {"tender", "updated", "seen_at", "content", "position"}
_WEIGHTS = "list_sum([c.weight for c in criteria])"
_BUDGET = "CASE len(r.lots) WHEN 0 THEN v.budget WHEN 1 THEN l.budget END"
_IN_VERSIONS = {
    "budget is zero": "budget = 0",
    "estimated value under the budget": "estimated_value < budget * 0.99",
    "weights do not add up to 100": f"{_WEIGHTS} NOT BETWEEN 99.5 AND 100.5",
    # Some lists of approved suppliers are open until 2080.
    "impossible deadline": "NOT coalesce(try_cast(deadline_date AS DATE) BETWEEN"
    " DATE '2000-01-01' AND DATE '2100-01-01', deadline_date IS NULL)",
}
_IN_RESULTS = {
    "price is zero": "price = 0",
    "price over the budget": "budget > 0 AND price > budget * 1.001",
    "price under 1 % of the budget": "price > 0 AND price < budget * 0.01",
    "price outside the bids": "price > 0 AND lowest_bid > 0"
    " AND price NOT BETWEEN lowest_bid * 0.999 AND highest_bid * 1.001",
    "lowest bid over the highest": "lowest_bid > highest_bid",
    # A contract of 2011 can still have news in 2026.
    "impossible award date": "NOT coalesce(try_cast(award_date AS DATE) BETWEEN"
    " DATE '2000-01-01' AND seen_at::DATE + 1, award_date IS NULL)",
}
_LOTS = "lots do not add up to the budget"
PROBLEMS = (*_IN_VERSIONS, _LOTS, *_IN_RESULTS)


def problems() -> str:
    """The question that gives one row per strange value. `position` is the result, if any."""
    parts = [
        f"SELECT {_ENTRY}, NULL::INTEGER AS position, '{name}' AS problem FROM versions"
        f" WHERE {rule}"
        for name, rule in _IN_VERSIONS.items()
    ]
    parts.append(
        f"SELECT {_ENTRY}, NULL, '{_LOTS}' FROM versions JOIN"
        " (SELECT tender, updated, content, sum(budget) AS total FROM lots GROUP BY ALL)"
        " USING (tender, updated, content) WHERE abs(total - budget) > budget * 0.01"
    )
    awards = (
        f"SELECT r.*, {_BUDGET} AS budget FROM results r JOIN versions v"
        " USING (tender, updated, content) LEFT JOIN lots l ON l.tender = r.tender"
        " AND l.updated = r.updated AND l.content = r.content AND l.lot = r.lots[1]"
        " WHERE r.code IN ('8', '9')"
    )
    parts += [
        f"SELECT {_ENTRY}, position, '{name}' FROM awards WHERE {rule}"
        for name, rule in _IN_RESULTS.items()
    ]
    return f"WITH awards AS ({awards}) " + " UNION ALL ".join(parts)


def _filled(name: str, kind: str) -> str:
    """The condition for a field to have something. An amount of zero counts as empty."""
    if kind.endswith("[]"):
        return f"len({name}) > 0"
    return f"{name} <> 0" if kind in ("DOUBLE", "INTEGER") else f'"{name}" IS NOT NULL'


@dataclass(frozen=True)
class Summary:
    """A month in a few numbers, to compare it with others."""

    records: int
    fields: dict[str, float]  # share of the records that have each field
    problems: dict[str, float]  # share of the records with each strange value
    unknown: dict[str, float]  # share of the records with each unknown code


def summarise(month: Path) -> Summary:
    fields: dict[str, float] = {}
    unknown: dict[str, float] = {}
    with duckdb.connect() as db:
        for table in TABLES:
            db.execute(f"CREATE VIEW {table} AS FROM '{month / table}.parquet'")
        sizes = {t: db.execute(f"SELECT count(*) FROM {t}").fetchall()[0][0] for t in TABLES}
        for table in TABLES[1:]:
            fields[f"{table} per record"] = sizes[table] / sizes["versions"]
        for table in ("versions", "results"):
            columns = db.execute(f"SELECT column_name, column_type FROM (DESCRIBE {table})")
            conditions = {n: _filled(n, k) for n, k in columns.fetchall() if n not in _KEYS}
            if table == "results":
                conditions["company"] = "winners[1].nif IS NOT NULL"
            asked = ", ".join(f"avg(coalesce({c}, false)::INT)" for c in conditions.values())
            [shares] = db.execute(f"SELECT {asked} FROM {table}").fetchall()
            for name, share in zip(conditions, shares, strict=True):
                fields[f"{table}.{name}"] = share or 0.0
        for (table, column), known in CODES.items():
            codes = db.execute(
                f'SELECT "{column}", count(*) FROM {table}'
                f' WHERE NOT list_contains(?, "{column}") GROUP BY 1',
                [known.split()],
            ).fetchall()
            unknown |= {f"{table}.{column} {code}": n / sizes[table] for code, n in codes}
        strange = db.execute(
            f"SELECT problem, count(*), count(position) FROM ({problems()}) GROUP BY 1"
        ).fetchall()
    found = {p: n / sizes["results" if of_result else "versions"] for p, n, of_result in strange}
    return Summary(sizes["versions"], fields, found, unknown)


def judge(month: Summary, around: list[Summary]) -> tuple[list[str], list[str]]:
    """The faults, which refuse the month, and the notices, which only have to be read."""
    faults = [
        f"unknown code {code} in {share:.1%} of the records"
        for code, share in month.unknown.items()
        if share > MOST_UNKNOWN
    ]
    notices = [f"unknown code {code}" for code, n in month.unknown.items() if n <= MOST_UNKNOWN]
    if len(around) < FEWEST:
        notices.append("too few months around to compare with")
        return faults, notices
    for field, share in month.fields.items():
        usual = median(other.fields.get(field, 0.0) for other in around)
        if usual >= USUAL and share < usual * LOST:
            faults.append(f"{field} fell to {share:.2f}, usually {usual:.2f}")
    for problem, share in sorted(month.problems.items()):
        usual = median(other.problems.get(problem, 0.0) for other in around)
        text = f"{problem} in {share:.1%} of the records, usually {usual:.1%}"
        (faults if share > usual + SUDDEN else notices).append(text)
    records = median(other.records for other in around)
    if month.records < records * LOST:
        notices.append(f"{month.records} records, usually {records:.0f}")
    return faults, notices


def check(month: Path, store: Path, name: str) -> tuple[list[str], list[str]]:
    """Judge a month that is not in the store yet, against the closest ones that are."""
    around = closest(name, [m.name for m in store.glob("[0-9]*[0-9]")])
    return judge(summarise(month), [summarise(store / m) for m in around])


def closest(name: str, months: Iterable[str]) -> list[str]:
    """The months to compare one with, before or after it, because an old one can be loaded late."""

    def order(month: str) -> int:
        return int(month[:4]) * 12 + int(month[4:])

    others = sorted(m for m in months if m != name)
    return sorted(others, key=lambda m: abs(order(m) - order(name)))[:AROUND]
