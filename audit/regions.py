"""Compare the main dataset with the one that gathers the regions that run their own platform.

Usage: python audit/regions.py MAIN.jsonl.gz AGGREGATED.zip audit/results/regions.json

MAIN is a month parsed by parse_month.py. AGGREGATED is the file of the same month of the dataset
"PlataformasAgregadasSinMenores".
"""

import gzip
import json
import re
import sys
from collections import Counter

from parse_month import entries, record

REGIONS = {
    "11": "Galicia",
    "12": "Asturias",
    "13": "Cantabria",
    "21": "Basque Country",
    "22": "Navarre",
    "23": "La Rioja",
    "24": "Aragon",
    "30": "Madrid",
    "41": "Castile and Leon",
    "42": "Castile-La Mancha",
    "43": "Extremadura",
    "51": "Catalonia",
    "52": "Valencia",
    "53": "Balearic Islands",
    "61": "Andalusia",
    "62": "Murcia",
    "63": "Ceuta",
    "64": "Melilla",
    "70": "Canary Islands",
}


def plain(s):
    return re.sub(r"\W+", "", (s or "").lower())


def latest(records):
    last = {}
    for r in records:
        if r["id"] not in last or r["upd"] > last[r["id"]]["upd"]:
            last[r["id"]] = r
    return last


def overlap(a, b):
    """Tenders of b that could also be in a, under three ways of recognising the same tender."""
    keys = dict(
        identifier=lambda r: r["id"],
        title_and_budget=lambda r: (plain(r["title"]), r["net"]),
        file_number_and_budget=lambda r: (plain(r["exp"]), r["net"]),
    )
    return {
        k: sum(f(r) in known for r in b.values())
        for k, f in keys.items()
        for known in [set(map(f, a.values()))]
    }


def summary(last):
    region = Counter(REGIONS.get((r["nuts"] or "")[2:4], "Not given") for r in last.values())
    awarded = [r for r in last.values() if any(t["code"] in ("8", "9") for t in r["res"])]
    checks = dict(
        budget=lambda r: r["net"],
        cpv=lambda r: r["cpv"],
        offers=lambda r: any(t["n"] for t in r["res"]),
        price=lambda r: any(t["net"] for t in r["res"]),
        low_high=lambda r: any(t["lo"] and t["hi"] for t in r["res"]),
        weights=lambda r: any(c[2] for c in r["crit"]) or any(any(x[3]) for x in r["lots"]),
        solvency=lambda r: r["solt"] or r["sole"],
        company_id=lambda r: any(i for t in r["res"] for i, _ in t["win"]),
        admin_doc=lambda r: r["pcap"],
    )
    return dict(
        tenders=len(last),
        awarded=len(awarded),
        regions=dict(region.most_common()),
        states=Counter(r["st"] for r in last.values()),
        coverage_of_awarded={k: sum(bool(f(r)) for r in awarded) for k, f in checks.items()},
    )


def main(rows, aggregated, out):
    with gzip.open(rows, "rt") as f:
        one = latest(map(json.loads, f))
    two = latest(map(record, entries(aggregated)))
    json.dump(
        dict(main=summary(one), aggregated=summary(two), overlap=overlap(one, two)),
        open(out, "w"),
        indent=0,
    )


if __name__ == "__main__":
    main(*sys.argv[1:4])
