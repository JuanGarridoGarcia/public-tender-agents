"""Measure one parsed month: a summary (JSON) and one row per award result (CSV).

Usage: python audit/measure_month.py 202611 ROWS_FOLDER OUT_FOLDER
"""

import csv
import gzip
import json
import sys
from collections import Counter, defaultdict

IT = ("72", "48")
PRICE_FIELDS = [
    "month",
    "id",
    "lot",
    "updated",
    "state",
    "notice",
    "deadline",
    "award",
    "procedure",
    "type",
    "cpv",
    "region",
    "lots",
    "lots_sum",
    "budget",
    "estimated",
    "price",
    "offers",
    "low",
    "high",
    "company",
]


def num(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return None


def first_notice(r):
    """Date of the first call for tenders. Placeholder years are ignored."""
    d = [
        x
        for code, dates in r["iss"]
        if code == "DOC_CN"
        for x in dates
        if x and "2000" < x[:4] < "2030"
    ]
    return min(d) if d else ""


def is_it(r):
    return bool(r["cpv"]) and r["cpv"][0][:2] in IT


def main(month, rows, out):
    versions = defaultdict(list)
    states = Counter()
    seen = set()
    duplicates = 0
    early_results = 0
    with gzip.open(f"{rows}/{month}.jsonl.gz", "rt") as f:
        for line in f:
            r = json.loads(line)
            if (r["id"], r["upd"]) in seen:
                duplicates += 1
                continue
            seen.add((r["id"], r["upd"]))
            states[r["st"]] += 1
            early_results += bool(r["res"]) and r["st"] in ("PRE", "PUB", "EV")
            versions[r["id"]].append(r)
    for h in versions.values():
        h.sort(key=lambda r: r["upd"])
    last = [h[-1] for h in versions.values()]
    month_dash = f"{month[:4]}-{month[4:]}"
    new = [h for h in versions.values() if first_notice(h[-1])[:7] == month_dash]
    awarded = [r for r in last if any(t["win"] for t in r["res"])]
    s = dict(
        month=month,
        entries=sum(states.values()),
        duplicates=duplicates,
        tenders=len(last),
        states=dict(states),
        published=len(new),
        published_it=sum(is_it(h[-1]) for h in new),
        published_with_original=sum(any(r["st"] == "PUB" for r in h) for h in new),
        awarded=len(awarded),
        awarded_it=sum(map(is_it, awarded)),
        awarded_any_it=sum(any(c[:2] in IT for c in r["cpv"]) for r in awarded),
        results_before_award=early_results,
    )
    checks = dict(
        offers=lambda r: any(t["n"] for t in r["res"]),
        price=lambda r: any(t["net"] for t in r["res"]),
        low_high=lambda r: any(t["lo"] and t["hi"] for t in r["res"]),
        weights=lambda r: any(c[2] for c in r["crit"]) or any(any(x[3]) for x in r["lots"]),
        duration=lambda r: bool(r["dur"] or r["end"]),
        solvency=lambda r: bool(r["solt"] or r["sole"]),
        company_id=lambda r: any(i for t in r["res"] for i, _ in t["win"]),
        admin_doc=lambda r: bool(r["pcap"]),
        technical_doc=lambda r: bool(r["ppt"]),
        lots=lambda r: len(r["lots"]) > 1,
    )
    s["coverage"] = {k: sum(map(fn, awarded)) for k, fn in checks.items()}
    fresh = [
        next(r for r in h if r["st"] == "PUB") for h in new if any(r["st"] == "PUB" for r in h)
    ]
    at_publication = dict(
        budget=lambda r: bool(num(r["net"])),
        estimated=lambda r: bool(num(r["ev"])),
        cpv=lambda r: bool(r["cpv"]),
        procedure=lambda r: bool(r["proc"]),
        deadline=lambda r: bool(r["dl"]),
        region=lambda r: bool(r["nuts"]),
        **{
            k: checks[k]
            for k in ("duration", "weights", "solvency", "admin_doc", "technical_doc", "lots")
        },
    )
    s["original_versions"] = len(fresh)
    s["coverage_at_publication"] = {k: sum(map(fn, fresh)) for k, fn in at_publication.items()}
    links = Counter(
        "new" if "GetDocumentByIdServlet" in r["pcap"] else "old" for r in last if r["pcap"]
    )
    s["links"] = dict(links)
    s["links_at_publication"] = dict(
        Counter(
            "new" if "GetDocumentByIdServlet" in r["pcap"] else "old" for r in fresh if r["pcap"]
        )
    )
    multi = [h for h in versions.values() if len(h) > 1]
    key = lambda x: sorted(map(str, x))
    s["several_versions"] = len(multi)
    changed = [h for h in multi if any(r["cpv"] != h[0]["cpv"] for r in h)]
    order = [h for h in changed if all(key(r["cpv"]) == key(h[0]["cpv"]) for r in h)]
    s["cpv_reordered"] = len(order)
    s["cpv_reordered_first_changed"] = sum(len({r["cpv"][0] for r in h}) > 1 for h in order)
    s["cpv_content_changed"] = len(changed) - len(order)
    s["criteria_order_only"] = sum(
        h[0]["crit"] != h[-1]["crit"] and key(h[0]["crit"]) == key(h[-1]["crit"]) for h in multi
    )
    s["criteria_content_changed"] = sum(key(h[0]["crit"]) != key(h[-1]["crit"]) for h in multi)
    # what a tender said when it was published against its latest version in the month
    moved = [
        (next(r for r in h if r["st"] == "PUB"), h[-1])
        for h in multi
        if any(r["st"] == "PUB" for r in h) and h[-1]["st"] != "PUB"
    ]
    s["published_and_moved_on"] = len(moved)
    same = dict(
        lots=lambda r: key(x[0] for x in r["lots"]),
        lot_budgets=lambda r: key(x[:2] for x in r["lots"]),
        budget=lambda r: num(r["net"]),
        estimated=lambda r: num(r["ev"]),
        deadline=lambda r: r["dl"],
        duration=lambda r: (r["dur"], r["end"]),
        procedure=lambda r: r["proc"],
        first_cpv=lambda r: r["cpv"][:1],
        weights=lambda r: key(c[2] for c in r["crit"]),
        documents=lambda r: bool(r["pcap"]),
    )
    s["changed_since_publication"] = {
        k: sum(f(a) != f(b) for a, b in moved) for k, f in same.items()
    }
    s["lots_added_since_publication"] = sum(not a["lots"] and bool(b["lots"]) for a, b in moved)
    # days on which many newly published records came without weights: a sign of a failure in the platform
    day, bare = Counter(), Counter()
    for h in versions.values():
        for r in h:
            if r["st"] == "PUB":
                day[r["upd"][:10]] += 1
                bare[r["upd"][:10]] += not (
                    any(c[2] for c in r["crit"]) or any(any(x[3]) for x in r["lots"])
                )
    s["days_without_weights"] = {
        d: round(bare[d] / n, 3) for d, n in sorted(day.items()) if n >= 100
    }
    # share of the IT label that does not depend on which code comes first
    s["awarded_several_codes"] = sum(len(r["cpv"]) > 1 for r in awarded)
    s["entries_by_procedure"] = dict(Counter(r["proc"] for h in versions.values() for r in h))
    it_awarded = [r for r in awarded if is_it(r)]
    s["awarded_it_all_codes"] = sum(all(c[:2] in IT for c in r["cpv"]) for r in it_awarded)
    lots = Counter()
    for r in last:
        if len(r["lots"]) > 1:
            v = [num(x[1]) for x in r["lots"]]
            b, e = num(r["net"]), num(r["ev"])
            t = sum(x for x in v if x is not None)
            lots[
                "missing"
                if None in v or not b
                else "budget"
                if abs(t / b - 1) < 0.01
                else "estimated"
                if e and abs(t / e - 1) < 0.01
                else "neither"
            ] += 1
    s["lots_add_up_to"] = dict(lots)
    json.dump(s, open(f"{out}/{month}.json", "w"))
    with gzip.open(f"{out}/{month}.csv.gz", "wt", newline="") as f:
        w = csv.writer(f)
        w.writerow(PRICE_FIELDS)
        for r in last:
            lot_budget = {x[0]: x[1] for x in r["lots"]}
            total = sum(num(x[1]) or 0 for x in r["lots"])
            for t in r["res"]:
                w.writerow(
                    [
                        month,
                        r["id"].rsplit("/", 1)[-1],
                        t["lot"] or "",
                        r["upd"],
                        t["code"],
                        first_notice(r),
                        r["dl"] or "",
                        t["date"] or "",
                        r["proc"],
                        r["type"],
                        (r["cpv"] or [""])[0],
                        (r["nuts"] or "")[:4],
                        len(r["lots"]),
                        total or "",
                        lot_budget.get(t["lot"], r["net"]),
                        r["ev"],
                        t["net"],
                        t["n"],
                        t["lo"],
                        t["hi"],
                        next((i for i, _ in t["win"] if i), ""),
                    ]
                )


if __name__ == "__main__":
    main(*sys.argv[1:4])
