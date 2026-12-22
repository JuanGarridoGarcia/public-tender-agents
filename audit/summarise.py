"""Join the monthly measures into two small files that the notebook reads.

Usage: python audit/summarise.py OUT_FOLDER audit/results

months.json   one summary per month, as written by measure_month.py
prices.json   competition, discounts, timing and odd amounts, one record per award after keeping
              only the latest month in which each tender appears
"""

import glob
import json
import sys
from pathlib import Path

import pandas as pd

PROCEDURE = {
    "1": "Open",
    "2": "Restricted",
    "3": "Negotiated without publicity",
    "4": "Negotiated with publicity",
    "5": "Competitive dialogue",
    "7": "Based on framework",
    "8": "Design contest",
    "9": "Simplified open",
    "13": "Tender with negotiation",
    "14": "Shortened simplified open",
    "100": "Internal rules",
    "999": "Other",
}
COMPETITIVE = ["1", "9", "14"]


def competition(d):
    offers = d.offers[d.offers > 0]
    x = d.discount.dropna()
    return dict(
        results=len(d),
        single_bid=(offers == 1).mean(),
        bids_median=offers.median(),
        discounts=len(x),
        **{f"p{int(q * 100)}": x.quantile(q) for q in (0.05, 0.25, 0.5, 0.75, 0.95)},
        no_discount=(x.abs() < 1e-6).mean(),
    )


def main(out, results):
    months = [json.load(open(f)) for f in sorted(glob.glob(f"{out}/2*.json"))]
    Path(results).mkdir(parents=True, exist_ok=True)
    json.dump(months, open(f"{results}/months.json", "w"), indent=0)
    text = ["id", "lot", "procedure", "type", "cpv", "state", "company", "region", "month"]
    d = pd.concat(
        [
            pd.read_csv(f, dtype={c: str for c in text})
            for f in sorted(glob.glob(f"{out}/2*.csv.gz"))
        ]
    )
    d = d[d.month == d.groupby("id").month.transform("max")]
    for c in ("notice", "deadline", "award"):
        d[c] = pd.to_datetime(d[c], errors="coerce", format="%Y-%m-%d")
    all_results = len(d)
    states = d.state.value_counts().to_dict()
    a = d[d.state.isin(["8", "9"])].copy()
    a["it"] = a.cpv.str[:2].isin(["72", "48"])
    a["year"] = a.award.dt.year
    a["n"] = a.groupby("id").id.transform("size")
    simple = (a.lots == 0) & (a.n == 1)
    in_lot = (a.lots > 1) & a.lot.notna()
    ok = (a.budget > 0) & a.price.notna()
    a["discount"] = (1 - a.price / a.budget).where(simple & ok & (a.price > 0))
    a["lot_discount"] = (1 - a.price / a.budget).where(in_lot & ok & (a.price > 0))
    s = a[simple]
    odd = dict(
        checked=len(s),
        budget_missing_or_zero=int((~(s.budget > 0)).sum()),
        price_zero=int((s.price == 0).sum()),
        price_missing=int(s.price.isna().sum()),
        price_above_budget=int((s.discount < -1e-4).sum()),
        discount_above_60=int((s.discount > 0.6).sum()),
        price_under_1pct=int((s.discount > 0.99).sum()),
    )
    r = a[a.year.between(2021, 2026)]
    out_ = dict(
        months=[months[0]["month"], months[-1]["month"]],
        number_of_months=len(months),
        results=all_results,
        result_states=states,
        odd_amounts=odd,
        odd_dates=dict(
            award_missing=int(a.award.isna().sum()),
            award_out_of_range=int((~a.year.between(2012, 2026) & a.award.notna()).sum()),
            award_before_notice=int((a.award < a.notice).sum()),
        ),
        by_procedure={
            f"{'IT' if it else 'All'}|{PROCEDURE.get(p, p)}": competition(g)
            for it in (False, True)
            for p, g in (r[r.it] if it else r).groupby("procedure")
            if len(g) >= 100
        },
        by_year={
            f"{'IT' if it else 'All'}|{int(y)}": competition(g)
            for it in (False, True)
            for y, g in (r[r.it] if it else r)[lambda q: q.procedure.isin(COMPETITIVE)].groupby(
                "year"
            )
        },
        total={
            "All": competition(r),
            "IT": competition(r[r.it]),
            "All, open": competition(r[r.procedure.isin(COMPETITIVE)]),
            "IT, open": competition(r[r.it & r.procedure.isin(COMPETITIVE)]),
        },
        lots=dict(
            results=int(r.lot_discount.notna().sum()),
            median=r.lot_discount.median(),
            above_60=(r.lot_discount > 0.6).mean(),
            above_60_simple=(r.discount > 0.6).mean(),
        ),
        company_id=r.company.notna().mean(),
        joint_ventures=int(r.company.str.startswith("U", na=False).sum()),
        companies=int(r.company.nunique()),
        companies_it=int(r[r.it].company.nunique()),
        companies_it_one_award=(r[r.it].groupby("company").id.nunique() == 1).mean(),
        region=r.drop_duplicates("id").region.value_counts(normalize=True).head(20).to_dict(),
    )
    one = r.drop_duplicates("id")
    one = one[one.notice.notna() & one.procedure.isin(COMPETITIVE)]
    days = {}
    for name, g in (("All", one), ("IT", one[one.it])):
        w, t = (g.deadline - g.notice).dt.days, (g.award - g.notice).dt.days
        t = t[t >= 0]
        days[name] = dict(
            tenders=len(g),
            open={str(q): w.quantile(q) for q in (0.05, 0.5, 0.95)},
            to_award={str(q): t.quantile(q) for q in (0.05, 0.25, 0.5, 0.75, 0.95)},
        )
    out_["days"] = days
    json.dump(out_, open(f"{results}/prices.json", "w"), indent=1, default=float)


if __name__ == "__main__":
    main(*sys.argv[1:3])
