"""Compares what a tender asks for with what the public contracts of a company show (D-077).

The model says what each requirement asks for, and which contracts are similar work. The program
does the sums (D-080). What the public contracts do not show is never "it does not meet it": it is
something that the company has to confirm, or to review before bidding (D-079).
"""

import re
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date, timedelta
from typing import Any

from tender_agents.report import Report, ReportError, read_object
from tender_agents.single import asked_twice, prompt
from tender_agents.trace import Trace

MOST_CONTRACTS = 200  # in the question, the largest ones. Some companies win hundreds a year
MOST_YEARS = 10  # a longer period is a mistake of the model
YEAR = 365.25
WORK = {"best year", "total", "contracts", "time"}
ASKS = WORK | {"turnover", "other"}
SEEN_BY_CONTRACTS = {"economic solvency", "technical solvency"}

type Contract = dict[str, Any]  # as `contracts_at` gives it


@dataclass(frozen=True)
class Tender:
    """What the public record says of the tender, on the day it was published."""

    title: str
    cpv: Sequence[str]
    day: date
    value: float | None = None
    budget: float | None = None
    days: int | None = None

    def amount(self, name: str) -> float | None:
        if name == "yearly value" and self.value:
            return self.value / max(1.0, (self.days or YEAR) / YEAR)
        return {"value": self.value, "budget": self.budget}.get(name)


def usable(contracts: Sequence[Contract], tender: Tender, years: int) -> list[Contract]:
    """The contracts with work done in the period. An agreement is not work (D-029)."""
    since = _years_before(tender.day, years)
    return [
        one
        for one in contracts
        if not one["framework"]
        and one["price"]
        and one["awarded"] < tender.day
        and _end(one) > since
    ]


def _years_before(day: date, years: int) -> date:
    return day - timedelta(days=round(years * YEAR))


def _length(contract: Contract) -> int:
    """In days. The few records that do not say it count as one year."""
    return contract["days"] or round(YEAR)


def _end(contract: Contract) -> date:
    awarded: date = contract["awarded"]
    return awarded + timedelta(days=min(_length(contract), round(50 * YEAR)))


def by_year(contracts: Sequence[Contract], since: date, until: date) -> dict[int, float]:
    """The price of each contract, shared along its days, in each year of the period."""
    years: dict[int, float] = {}
    for one in contracts:
        for year in range(since.year, until.year + 1):
            first = max(one["awarded"], since, date(year, 1, 1))
            last = min(_end(one), until, date(year + 1, 1, 1))
            if last > first:
                part = one["price"] * (last - first).days / _length(one)
                years[year] = years.get(year, 0.0) + part
    return years


def _days_of_work(contracts: Sequence[Contract], until: date) -> int:
    """How many days had some contract. Two at the same time count once."""
    total, reached = 0, date.min
    for one in sorted(contracts, key=lambda one: one["awarded"]):
        first, last = max(one["awarded"], reached), min(_end(one), until)
        total += max(0, (last - first).days)
        reached = max(reached, last)
    return total


def shown_by(asked: dict[str, Any], contracts: Sequence[Contract], tender: Tender) -> float:
    """What the contracts show of a requirement, in its own unit: euros, contracts or years."""
    since = _years_before(tender.day, asked["years"])
    if asked["asks"] == "time":
        return _days_of_work(usable(contracts, tender, MOST_YEARS), tender.day) / YEAR
    done = usable(contracts, tender, asked["years"])
    if asked["asks"] == "contracts":
        least = asked["amount"] or 0
        return sum(sum(by_year([one], since, tender.day).values()) >= least for one in done)
    years = by_year(done, since, tender.day).values()
    return sum(years) if asked["asks"] == "total" else max(years, default=0.0)


_FIGURE = re.compile(r"\d+(?:[.,]\d+)*")


def figures(text: str) -> list[float]:
    """The figures of a Spanish text: 1.093.388,42 is one million and something."""
    found = []
    for one in _FIGURE.findall(text):
        whole, _, cents = one.rpartition(",")
        if not whole or len(cents) > 2:  # it has no cents, or the comma is for the thousands
            whole, cents = one, ""
        found.append(float(f"{re.sub('[.,]', '', whole)}.{cents or 0}"))
    return found


def _written(line: dict[str, Any]) -> str:
    return " ".join([*line["data"].values(), *(place["quote"] for place in line["where"])])


def _number(value: Any, most: float) -> float:
    number = float(value)
    if isinstance(value, bool) or not 0 < number <= most:
        raise ValueError(f"{value} is not a possible figure")
    return number


def _asked(said: dict[str, Any], line: dict[str, Any], tender: Tender) -> dict[str, Any]:
    """What a requirement asks for, as the model says it. An amount has to be in the tender."""
    asks, amount = said["asks"], None
    if asks not in ASKS:
        raise ValueError(f"{asks} is not something that a requirement asks for")
    if said.get("amount") is not None:
        amount = _number(said["amount"], 1e12)
        if not any(abs(amount - one) < 1 for one in figures(_written(line))):
            raise ValueError(f"{amount} is not in the requirement")
    elif said.get("times") is not None:
        base = tender.amount(str(said.get("of")))
        if not base:
            raise ValueError(f"the record does not say the {said.get('of')}")
        amount = base * _number(said["times"], 10)
    number = _number(said["number"], 100) if said.get("number") is not None else None
    if asks in ("best year", "total", "turnover") and amount is None:
        raise ValueError("it does not say how much")
    if asks == "time" and number is None:
        raise ValueError("it does not say how many years")
    digits = said.get("digits")
    return {
        "asks": asks,
        "amount": amount,
        "needed": (number or 1) if asks in ("contracts", "time") else amount,
        "years": max(1, round(_number(said.get("years") or 3, MOST_YEARS))),
        "digits": round(_number(digits, 8)) if digits is not None else None,
    }


def _question(
    tender: Tender, lines: Sequence[dict[str, Any]], contracts: Sequence[Contract]
) -> str:
    asked = [f"{n}. {line['what']}. {_written(line)}" for n, line in enumerate(lines, 1)]
    won = [
        f"{n}. {one['awarded'].year}, {one['price']:.0f} €: "
        + "; ".join(name for name in (one["title"], *one["lots"]) if name)
        for n, one in enumerate(contracts, 1)
    ]
    return "\n".join(
        [
            f"The tender: {tender.title}",
            f"Its codes: {', '.join(tender.cpv)}",
            "\nWhat it asks for:",
            *asked,
            "\nThe public contracts of the company:",
            *(won or ["None."]),
        ]
    )


def compare(
    trace: Trace, report: Report, tender: Tender, contracts: Sequence[Contract]
) -> list[dict[str, Any]]:
    """Each requirement of the report, with what the public contracts of the company show of it."""
    lines = report.lists["requirements"]
    checks = [{"requirement": n, "state": "confirm"} for n in range(len(lines))]
    places = [n for n, line in enumerate(lines) if line["kind"] in SEEN_BY_CONTRACTS]
    if not places:
        return checks
    given = sorted(usable(contracts, tender, MOST_YEARS), key=lambda one: -one["price"])
    given = given[:MOST_CONTRACTS]
    question = _question(tender, [lines[n] for n in places], given)

    def read(text: str) -> dict[str, Any]:
        return read_object(text, ["requirements", "similar"])

    try:
        said = asked_twice(trace, "company", prompt("company"), question, read)
    except ReportError as error:  # the report is still good
        trace.note("lost look", lost="company", why=str(error))
        said = {"requirements": [], "similar": []}
    similar = {n for n in said["similar"] if type(n) is int}  # True is not the number 1
    for order, place in enumerate(places, 1):
        try:
            [answer] = [one for one in said["requirements"] if one["requirement"] == order]
            asked = _asked(answer, lines[place], tender)
        except (AttributeError, KeyError, TypeError, ValueError) as error:
            checks[place] = {"requirement": place, "state": "unclear", "why": repr(error)}
            continue
        if asked["asks"] != "other":
            checks[place] = {"requirement": place, **_check(asked, given, similar, tender)}
    trace.note("compare", given=len(given), left_out=len(contracts) - len(given))
    return checks


def _check(
    asked: dict[str, Any], given: Sequence[Contract], similar: set[int], tender: Tender
) -> dict[str, Any]:
    if asked["asks"] == "turnover":
        counted = list(given)
    elif asked["digits"]:
        codes = {code[: asked["digits"]] for code in tender.cpv}
        counted = [one for one in given if codes & {c[: asked["digits"]] for c in one["cpv"]}]
    else:
        counted = [one for n, one in enumerate(given, 1) if n in similar]
    counted = usable(counted, tender, MOST_YEARS if asked["asks"] == "time" else asked["years"])
    seen = shown_by(asked, counted, tender)
    if seen >= asked["needed"]:
        state = "shown"
    else:  # the public contracts are only a part of the turnover, so it is not strange
        state = "confirm" if asked["asks"] == "turnover" else "not shown"
    return {
        **asked,
        "seen": round(seen, 2),
        "state": state,
        "contracts": [one["tender"] for one in counted],
    }


def advice(report: Report, checks: Sequence[dict[str, Any]]) -> dict[str, str]:
    """The advice for each lot, or for the whole tender if no requirement is of one lot.

    It is never "do not bid": public contracts cannot show that a company fails (D-079).
    """
    lines = report.lists["requirements"]
    lots = sorted({line["lot"] for line in lines if "lot" in line}) or [""]
    found = {}
    for lot in lots:
        states = {
            check["state"]
            for check, line in zip(checks, lines, strict=True)
            if line.get("lot", lot) == lot and "condition" not in line
        }
        found[lot] = "review first" if states & {"not shown", "unclear"} else "bid if confirmed"
    return found
