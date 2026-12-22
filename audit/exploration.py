"""What the number of bids and the discount depend on (step 2.6).

Usage: python -m audit.exploration STORE/state audit/results

It only looks at tenders published before June 2026. The ones of the exam came later (D-028).

exploration.json   counts, medians by factor, and how much each factor helps to predict
"""

import json
import sys
from pathlib import Path
from typing import Any

import duckdb

from tender_agents.past import LOTS_SINCE, open_past

EXAM = "2026-06-01"
LEARN_UNTIL = "2025-01-01"
VERSION = "tender, updated, content"
FIELDS = (
    "tender, updated, content, known_from, cpv, budget, region, contract_type, buyer_dir3,"
    " buyer_nif, buyer_name, buyer_type, procedure, system, over_threshold, funding, urgency,"
    " deadline_date, criteria"
)
TABLES = {
    # The view `published` with only these columns: with all of them it fills the memory.
    "published": f"""
        WITH first AS (
            SELECT {FIELDS} FROM timeline WHERE state = 'PUB'
            QUALIFY row_number() OVER (PARTITION BY tender ORDER BY known_from) = 1
        ), awarded AS (
            SELECT tender, min(known_from) AS day FROM awards WHERE code IN ('8', '9') GROUP BY 1
        )
        SELECT first.* FROM first LEFT JOIN awarded USING (tender)
        WHERE (day IS NULL OR day > known_from) AND known_from < '{EXAM}'""",
    # A budget can be corrected while the tender is open: the discount is on the last one.
    "last": """
        SELECT t.tender, t.updated, t.content, t.known_from, t.budget
        FROM timeline t JOIN published p ON p.tender = t.tender
        LEFT JOIN (SELECT tender, min(known_from) AS day FROM awards WHERE code IN ('8', '9')
            GROUP BY 1) a ON a.tender = t.tender
        WHERE t.state = 'PUB' AND (a.day IS NULL OR t.known_from < a.day)
        QUALIFY row_number() OVER (PARTITION BY t.tender ORDER BY t.known_from DESC) = 1""",
    "their_lots": f"""
        SELECT p.tender, max_by(o.lots, (len(o.lots), o.updated, o.content)) AS lots
        FROM published p JOIN own_lots o ON o.tender = p.tender
            AND (p.known_from < '{LOTS_SINCE}'
                OR (o.updated = p.updated AND o.content = p.content))
        GROUP BY 1""",
    "last_lots": """
        SELECT l.tender, unnest(o.lots) AS y FROM last l JOIN own_lots o
            ON o.tender = l.tender AND o.updated = l.updated AND o.content = l.content""",
    # `day` is when the award was known for the first time. Most come again when they are signed.
    "result": """
        WITH each AS (
            SELECT *, min(known_from) OVER (PARTITION BY tender, lots) AS day
            FROM awards WHERE code IN ('8', '9')
        )
        SELECT tender, lots, bids, lowest_bid, highest_bid, price, day,
            count(*) OVER (PARTITION BY tender) AS in_tender,
            count(*) OVER (PARTITION BY tender, lots) AS in_lot
        FROM each WHERE known_until = 'infinity'""",
    # One row for each award that can be paired with one budget: a whole tender, or one lot.
    "paired": """
        WITH lot AS (SELECT tender, unnest(lots) AS x FROM their_lots), rows AS (
            SELECT p.* EXCLUDE (cpv, budget, criteria), r.* EXCLUDE (tender, lots),
                r.lots[1] AS lot, l.tender IS NOT NULL AS has_lots,
                coalesce(lot.x.cpv[1], p.cpv[1]) AS cpv,
                if(has_lots, lot.x.budget, p.budget) AS budget,
                if(has_lots, coalesce(y.budget, lot.x.budget), coalesce(last.budget, p.budget))
                    AS last_budget,
                if(len(lot.x.criteria) > 0, lot.x.criteria, p.criteria) AS criteria,
                CASE WHEN NOT has_lots AND in_tender = 1 THEN 'one award'
                    WHEN has_lots AND len(r.lots) = 1 AND in_lot = 1 AND lot.x.lot IS NOT NULL
                        THEN 'one lot'
                    WHEN NOT has_lots THEN 'several awards, no lots'
                    ELSE 'several awards for a lot, or no lot' END AS pair
            FROM published p JOIN result r USING (tender)
            LEFT JOIN their_lots l ON l.tender = p.tender
            LEFT JOIN lot ON lot.tender = p.tender AND lot.x.lot = r.lots[1]
            LEFT JOIN last ON last.tender = p.tender
            LEFT JOIN last_lots ON last_lots.tender = p.tender AND y.lot = r.lots[1]
        )
        SELECT *, 1 - price / last_budget AS raw, cpv[:2] IN ('72', '48') AS it,
            year(known_from) AS year, coalesce(buyer_nif, buyer_dir3, buyer_name) AS buyer,
            date_diff('day', known_from::DATE, try_cast(deadline_date AS DATE)) AS days,
            list_sum(list_transform(list_filter(criteria, lambda k: k.type = 'OBJ'
                AND k.subtype = '1'), lambda k: k.weight)) AS price_weight
        FROM rows""",
    # The population of the model: open tenders with a budget, a price and bids.
    "own": """
        SELECT *, if(raw BETWEEN 0 AND 0.95, raw, NULL) AS discount, (bids = 1)::INT AS single,
            cpv[:2] AS cpv2, cpv[:3] AS cpv3, cpv[:5] AS cpv5,
            CASE WHEN budget < 15e3 THEN '1. under 15,000 €' WHEN budget < 4e4 THEN '2. to 40,000 €'
                WHEN budget < 1e5 THEN '3. to 100,000 €' WHEN budget < 25e4 THEN '4. to 250,000 €'
                WHEN budget < 1e6 THEN '5. to 1 million €' WHEN budget < 5e6 THEN
                '6. to 5 million €' ELSE '7. over 5 million €' END AS size,
            CASE WHEN days < 8 THEN '1. under 8' WHEN days < 15 THEN '2. 8 to 14'
                WHEN days < 22 THEN '3. 15 to 21' WHEN days < 31 THEN '4. 22 to 30'
                WHEN days < 45 THEN '5. 31 to 44' ELSE '6. 45 or more' END AS deadline,
            CASE WHEN price_weight IS NULL THEN 'not given' WHEN price_weight < 30
                THEN '1. under 30' WHEN price_weight < 45 THEN '2. 30 to 44' WHEN price_weight < 60
                THEN '3. 45 to 59' WHEN price_weight < 80 THEN '4. 60 to 79'
                WHEN price_weight < 100 THEN '5. 80 to 99' ELSE '6. only price' END AS weight
        FROM paired WHERE pair IN ('one award', 'one lot') AND coalesce(system, '0') = '0'
            AND procedure IN ('1', '9') AND contract_type IN ('1', '2', '3') AND cpv IS NOT NULL
            AND price > 0 AND budget > 0 AND last_budget > 0 AND bids > 0 AND known_from >= '2021-01-01'""",
}
MEASURES = """count(*) AS awards, avg(single) AS single_bid, median(bids) AS bids,
    median(discount) AS discount, quantile_cont(discount, 0.25) AS low,
    quantile_cont(discount, 0.75) AS high, avg((discount < 1e-6)::INT) AS no_discount"""
BY = ["year", "size", "deadline", "weight", "procedure", "contract_type", "buyer_type", "cpv2"]
FACTORS = {
    "nothing": [],
    "size of the budget": ["size"],
    "days to bid": ["deadline"],
    "weight of the price": ["weight"],
    "procedure": ["procedure"],
    "kind of contract": ["contract_type"],
    "lot or whole tender": ["has_lots"],
    "kind of buyer": ["buyer_type"],
    "region": ["region"],
    "European funds": ["funding"],
    "what is bought, 2 digits": ["cpv2"],
    "what is bought, 3 digits": ["cpv3"],
    "what is bought, 5 digits": ["cpv5"],
    "buyer": ["buyer"],
    "buyer and 2 digits": ["buyer", "cpv2"],
}
# Each group learns its median and its share of single bids from the past. A group with few awards
# is pulled to the general value, as if it had 20 more awards like the average.
SCORE = """
WITH general AS (
    SELECT median(discount) AS usual, avg(single) AS share FROM learn
), groups AS (
    SELECT {keys} median(discount) AS usual, avg(single) AS share, count(*) AS n,
        count(discount) AS m
    FROM learn GROUP BY {group}
), guess AS (
    SELECT now.discount, now.single, coalesce(g.n, 0) AS n,
        (coalesce(g.m * g.usual, 0) + 20 * general.usual) / (coalesce(g.m, 0) + 20) AS usual,
        (coalesce(g.n * g.share, 0) + 20 * general.share) / (coalesce(g.n, 0) + 20) AS share
    FROM now CROSS JOIN general LEFT JOIN groups g ON {same} WHERE {which}
)
SELECT count(*) AS awards, avg(abs(discount - usual)) AS error,
    avg(-ln(if(single = 1, share, 1 - share))) AS log_loss, avg((n > 0)::INT) AS known
FROM guess"""
BEFORE = """
SELECT if(last.bids > 4, 4, last.bids)::INT AS bids_before, count(*) AS awards,
    avg(o.single) AS single_bid, median(o.discount) AS discount
FROM own o LEFT JOIN LATERAL (
    SELECT bids FROM own x WHERE x.buyer = o.buyer AND x.cpv5 = o.cpv5 AND x.tender <> o.tender
        AND x.day < o.known_from ORDER BY x.day DESC, x.tender, x.lot LIMIT 1
) last ON true WHERE o.known_from >= '{since}' AND {which} GROUP BY ALL ORDER BY ALL"""


def rows(db: duckdb.DuckDBPyConnection, question: str) -> list[dict[str, Any]]:
    answer = db.execute(question)
    names = [column[0] for column in answer.description]
    # Sums of decimals change in the last figures from one run to another.
    return [
        {n: round(v, 6) if isinstance(v, float) else v for n, v in zip(names, row, strict=True)}
        for row in answer.fetchall()
    ]


def explore(db: duckdb.DuckDBPyConnection) -> dict[str, Any]:
    for name, question in TABLES.items():
        db.execute(f"CREATE TEMP TABLE {name} AS {question}")
    db.execute(f"""CREATE TEMP TABLE learn AS FROM own
        WHERE known_from < '{LEARN_UNTIL}' AND day < '{LEARN_UNTIL}'""")
    db.execute(f"CREATE TEMP TABLE now AS FROM own WHERE known_from >= '{LEARN_UNTIL}'")
    everybody = {"all": "true", "IT": "it"}
    found: dict[str, Any] = {
        "pairs": rows(db, "SELECT pair, count(*) AS awards FROM paired GROUP BY 1 ORDER BY 2 DESC"),
        "published": rows(
            db, "SELECT system, count(*) AS tenders FROM published GROUP BY 1 ORDER BY 1"
        ),
        "strange": rows(
            db,
            """SELECT it, count(*) AS awards, avg((raw < -1e-3)::INT) AS over_budget,
                avg((raw > 0.95)::INT) AS price_of_a_unit,
                avg((bids >= 5 AND abs(raw) < 1e-6)::INT) / avg((bids >= 5)::INT)
                    AS no_discount_with_five_bids
            FROM own GROUP BY 1 ORDER BY 1""",
        ),
        "weights without a type": rows(
            db,
            """SELECT year, avg((price_weight IS NULL AND len(list_filter(criteria,
                lambda k: k.weight IS NOT NULL AND k.type IS NULL)) > 0)::INT) AS share
            FROM own GROUP BY 1 ORDER BY 1""",
        ),
        "by bids": rows(
            db, f"SELECT least(bids, 10)::INT AS up_to, {MEASURES} FROM own GROUP BY 1 ORDER BY 1"
        ),
    }
    for who, which in everybody.items():
        found[f"total, {who}"] = rows(db, f"SELECT {MEASURES} FROM own WHERE {which}")
        for factor in BY:
            question = f"SELECT {factor}, {MEASURES} FROM own WHERE {which} GROUP BY 1 ORDER BY 1"
            found[f"{factor}, {who}"] = rows(db, question)
        found[f"factors, {who}"] = [
            {"factor": name}
            | rows(
                db,
                SCORE.format(
                    keys="".join(f"{k}, " for k in keys),
                    group=", ".join(keys) or "()",
                    same=" AND ".join(f"now.{k} IS NOT DISTINCT FROM g.{k}" for k in keys)
                    or "true",
                    which=which,
                ),
            )[0]
            for name, keys in FACTORS.items()
        ]
        found[f"before, {who}"] = rows(db, BEFORE.format(which=which, since=LEARN_UNTIL))
    return found


def main(store: str, results: str) -> None:
    with open_past(Path(store)) as db:
        db.execute("SET memory_limit = '10GB'")
        found = explore(db)
    text = json.dumps(found, indent=1, ensure_ascii=False)
    Path(results, "exploration.json").write_text(text + "\n")


if __name__ == "__main__":
    main(*sys.argv[1:3])
