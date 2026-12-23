"""What the price model asks, what really happened, and what was known before (phase F3).

`prepare` adds these tables to a database of `open_past`:

- `questions`: one row for each published tender without lots, or for each lot. Only what was known
  the day it was published. A tender that nobody has won yet is here too.
- `answers`: how many bids each one had and the winning discount, from when and until when that was
  known. An award that is corrected has one row for each version.
- `history`: what had been usual for each kind of purchase and each buyer, on the first day of each
  month.
- `examples`: each question with its history and the earlier contract of the same buyer for the
  same thing.

`answered` joins the examples with their answers, as they were known at a moment. A model that
learns on a day has to use that day, or it would see later corrections.

Framework agreements are out: a discount does not mean the same there (D-033).
"""

from datetime import UTC, datetime

from tender_agents.past import LOTS_SINCE, Database

# A group with few awards is pulled to the general value, as if it had 20 more like the average.
PULL = 20
# Over this the price is the one of a unit, an hour or a kilometre, and not of the contract.
MOST = 0.95
NOW = datetime(9000, 1, 1, tzinfo=UTC)

_AWARDED = "code IN ('8', '9')"
_VERSION = "tender, updated, content"
_FIELDS = (
    "title, cpv, budget, region, contract_type, buyer_dir3, buyer_nif, buyer_name, buyer_type,"
    " procedure, system, over_threshold, funding, urgency, deadline_date, criteria"
)
_TABLES = {
    # The view `published` with only these fields: with all of them it fills the memory.
    "opened": f"""
        WITH first AS (
            SELECT {_VERSION}, known_from, {_FIELDS} FROM timeline WHERE state = 'PUB'
            QUALIFY row_number() OVER (PARTITION BY tender ORDER BY known_from) = 1
        ), awarded AS (
            SELECT tender, min(known_from) AS day FROM awards WHERE {_AWARDED} GROUP BY 1
        )
        SELECT first.*, day FROM first LEFT JOIN awarded USING (tender)
        WHERE (day IS NULL OR day > known_from) AND coalesce(system, '0') = '0'
            AND procedure IN ('1', '9') AND contract_type IN ('1', '2', '3')""",
    # The lots, as in `published`: the longest list, and the first one that had them all (D-026).
    "their_lots": f"""
        SELECT o.tender, max_by(l.lots, (len(l.lots), -epoch_us(l.updated), l.content)) AS lots
        FROM opened o JOIN own_lots l ON l.tender = o.tender AND (o.known_from < '{LOTS_SINCE}'
            OR (l.updated = o.updated AND l.content = o.content))
        GROUP BY 1""",
    "questions": """
        WITH each_lot AS (SELECT tender, unnest(lots) AS x FROM their_lots), whole AS (
            SELECT o.tender, x.lot AS lot, x.lot IS NOT NULL AS has_lots, o.known_from,
                o.title, x.title AS lot_title, coalesce(x.cpv[1], o.cpv[1]) AS cpv,
                if(x.lot IS NULL, o.budget, x.budget)::DOUBLE AS budget,
                coalesce(o.buyer_nif, o.buyer_dir3, o.buyer_name) AS buyer,
                o.region, o.contract_type, o.buyer_type, o.procedure, o.over_threshold, o.funding,
                o.urgency, date_diff('day', o.known_from::DATE, try_cast(deadline_date AS DATE))
                    AS days,
                if(len(x.criteria) > 0, x.criteria, o.criteria) AS criteria
            FROM opened o LEFT JOIN each_lot USING (tender)
        )
        SELECT * EXCLUDE (criteria), cpv[:2] AS cpv2, cpv[:3] AS cpv3, cpv[:5] AS cpv5,
            cpv[:2] IN ('72', '48') AS it, month(known_from) AS month,
            coalesce(buyer_type, 'none') || '-' || cpv[:2] AS buyer_and_sector,
            list_sum(list_transform(list_filter(criteria, lambda k: k.type = 'OBJ'
                AND k.subtype = '1'), lambda k: k.weight))::DOUBLE AS price_weight
        FROM whole WHERE cpv IS NOT NULL AND budget > 0""",
    # A budget can be corrected while the tender is open: the discount is on the last one (E-021).
    "last_budget": """
        WITH last AS (
            SELECT t.tender, t.updated, t.content, t.budget FROM timeline t JOIN opened o
                ON o.tender = t.tender WHERE t.state = 'PUB' AND t.known_from < o.day
            QUALIFY row_number() OVER (PARTITION BY t.tender ORDER BY t.known_from DESC) = 1
        ), of_lots AS (
            SELECT last.tender, unnest(l.lots) AS x FROM last JOIN own_lots l USING (tender,
                updated, content)
        )
        SELECT tender, NULL AS lot, budget::DOUBLE AS budget FROM last
        UNION ALL SELECT tender, x.lot, x.budget::DOUBLE FROM of_lots""",
    # `day` is when the award was known for the first time. Most come again when they are signed.
    "answers": f"""
        WITH won AS (
            SELECT a.*, min(a.known_from) OVER (PARTITION BY a.tender, lots) AS first_day,
                count(*) OVER (PARTITION BY a.tender, a.known_from) AS in_tender,
                count(*) OVER (PARTITION BY a.tender, a.known_from, lots) AS in_lot
            FROM awards a SEMI JOIN opened USING (tender) WHERE {_AWARDED}
        ), paired AS (
            SELECT q.tender, q.lot, q.buyer, q.cpv5, w.first_day AS day, w.known_from,
                w.known_until, w.bids::DOUBLE AS bids,
                1 - w.price::DOUBLE / coalesce(b.budget, q.budget) AS raw
            FROM won w JOIN questions q ON q.tender = w.tender AND if(q.has_lots,
                len(w.lots) = 1 AND w.lots[1] = q.lot AND in_lot = 1,
                in_tender = 1 AND coalesce(len(w.lots), 0) = 0)
            LEFT JOIN last_budget b ON b.tender = q.tender AND b.lot IS NOT DISTINCT FROM q.lot
                AND b.budget > 0
            WHERE w.price > 0 AND w.bids > 0
        )
        SELECT * EXCLUDE (raw), (bids = 1)::INT AS single,
            if(raw BETWEEN 0 AND {MOST}, raw, NULL) AS discount
        FROM paired""",
    "history": f"""
        WITH months AS (
            SELECT unnest(generate_series(date_trunc('month', min(known_from)),
                max(known_from), INTERVAL 1 MONTH)) AS start FROM questions
        ), known AS (
            SELECT start, buyer, cpv5, discount, single FROM months JOIN answers
                ON known_from <= start AND start < known_until
        ), general AS (
            SELECT start, median(discount) AS discount, avg(single) AS single
            FROM known GROUP BY 1
        ), groups AS (
            SELECT start, buyer, cpv5, median(discount) AS usual, avg(single) AS share,
                count(discount) AS m, count(*) AS n
            FROM known GROUP BY GROUPING SETS ((start, buyer), (start, cpv5))
        )
        SELECT start, buyer, cpv5, n, general.discount AS any_discount,
            general.single AS any_single,
            (coalesce(m * usual, 0) + {PULL} * general.discount) / (m + {PULL}) AS discount,
            (n * share + {PULL} * general.single) / (n + {PULL}) AS single
        FROM groups JOIN general USING (start) WHERE buyer IS NOT NULL OR cpv5 IS NOT NULL""",
    "examples": """
        WITH days AS (
            -- Rounded: the last digit of a mean depends on the order of the lots (E-024).
            SELECT buyer, cpv5, tender, day, known_from, known_until, avg(bids) AS bids,
                round(avg(discount), 12) AS discount
            FROM answers WHERE buyer IS NOT NULL GROUP BY ALL
        ), asked AS (SELECT DISTINCT tender, buyer, cpv5, known_from FROM questions
        ), earlier AS (
            SELECT q.tender, q.buyer, q.cpv5, max_by({'bids': d.bids, 'discount': d.discount},
                (d.day, d.tender)) AS last
            FROM asked q JOIN days d ON d.buyer = q.buyer AND d.cpv5 = q.cpv5
                AND d.known_from <= q.known_from AND q.known_from < d.known_until
            GROUP BY ALL
        ), general AS (SELECT DISTINCT start, any_discount, any_single FROM history)
        SELECT q.*, coalesce(s.discount, g.any_discount) AS sector_discount,
            coalesce(s.single, g.any_single) AS sector_single, coalesce(s.n, 0) AS sector_awards,
            coalesce(b.discount, g.any_discount) AS buyer_discount,
            coalesce(b.single, g.any_single) AS buyer_single, coalesce(b.n, 0) AS buyer_awards,
            e.last.bids AS earlier_bids, e.last.discount AS earlier_discount
        FROM questions q
        LEFT JOIN general g ON g.start = date_trunc('month', q.known_from)
        LEFT JOIN history s ON s.start = g.start AND s.cpv5 = q.cpv5
        LEFT JOIN history b ON b.start = g.start AND b.buyer = q.buyer
        LEFT JOIN earlier e ON e.tender = q.tender AND e.cpv5 = q.cpv5 AND e.buyer = q.buyer""",
}


def prepare(db: Database) -> None:
    """Adds the tables. With all the months it takes about half a minute."""
    # The months and the days to bid cannot depend on the clock of the machine.
    db.execute("SET TimeZone = 'UTC'")
    for name, question in _TABLES.items():
        db.execute(f"CREATE TEMP TABLE {name} AS {question}")


def answered(db: Database, since: datetime, until: datetime, moment: datetime = NOW) -> Database:
    """The examples published from `since` to `until`, with the answers known at a moment."""
    return db.execute(
        """SELECT e.*, a.bids, a.single, a.discount, a.day
        FROM examples e JOIN answers a ON a.tender = e.tender AND a.lot IS NOT DISTINCT FROM e.lot
        WHERE e.known_from >= $since AND e.known_from < $until
            AND a.known_from <= $moment AND $moment < a.known_until
        ORDER BY e.known_from, e.tender, e.lot""",
        {"since": since, "until": until, "moment": moment},
    )
