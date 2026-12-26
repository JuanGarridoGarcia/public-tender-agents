"""Compares what a tender asks for with what the public contracts of a company show (D-077).

The model says what each requirement asks for, and which contracts are similar work. The program
does the sums (D-080). What the public contracts do not show is never "it does not meet it": there
is not enough public information to decide (D-079, D-083).
"""

import math
import re
from collections.abc import Collection, Sequence
from dataclasses import dataclass, field
from datetime import date, timedelta
from typing import Any

from tender_agents.report import Documents, Report, ReportError, read_object
from tender_agents.single import asked_twice, prompt
from tender_agents.trace import Trace

MOST_CONTRACTS = 200  # in the question, the largest ones. Some companies win hundreds a year
MOST_YEARS = 10  # a longer period is a mistake of the model
YEAR = 365.25
WORK = {"best year", "total", "contracts", "time"}
ASKS = WORK | {"turnover", "other"}
RECENT = 3  # years. It is the usual limit in the law (D-083)
BID, NOT_ENOUGH = "bid if confirmed", "not enough public information"
PURPOSE = (
    "The work has to be within the corporate purpose (objeto social) of the company, as its"
    " articles of association say"
)
PLAN = (
    "A company with 50 workers or more has to have an equality plan (plan de igualdad), in the"
    " official register"
)
# What the law asks of every company, and the words of the tenders that say it. The first words of
# each one are looked for in every page before the next ones.
_BY_LAW = (
    (
        PURPOSE,
        "Ley 9/2017, article 66.1",
        (
            # "…dentro de los fines, objeto o ámbito de actividad que, a tenor de sus estatutos…"
            r"fines\W+objeto\W+\w\W+[aá]mbito",
            r"objeto\s+social|(?:estatutos|escritura)\s+[oóyu]\s+(?:en\s+las\s+)?reglas\s+fundacionales",
        ),
    ),
    (
        PLAN,
        "Ley 9/2017, article 71.1.d",
        (
            # Not the plan that only gives points or breaks a tie, which no company has to have.
            r"(?:deber[aá]|elabora|contar|disponer)[^.]{0,90}"
            r"\bplan(?:es)?\s+de\s+igualdade?\b",
            r"\b(?:cuenta\s+con|existencia\s+de)\s+un\s+plan\s+de\s+igualdad\b(?!\s+previamente)"
            r"|\bplan\s+de\s+igualdad\s+conforme\b",
        ),
    ),
)
_AROUND = 12  # words, before and after
SEEN_BY_CONTRACTS = {"economic solvency", "technical solvency"}

# B88888888 is what a buyer writes when there is no number yet (E-020).
_COMPANY = re.compile(r"[A-HJNP-SUVW](?!(\d)\1{6})\d{7}[0-9A-J]")

type Contract = dict[str, Any]  # as `contracts_at` gives it


def is_company(nif: str) -> bool:
    return bool(_COMPANY.fullmatch(nif))


@dataclass(frozen=True)
class Tender:
    """What the public record says of the tender, on the day it was published."""

    title: str
    cpv: Sequence[str]
    day: date
    value: float | None = None
    budget: float | None = None
    days: int | None = None
    lots: dict[str, str] = field(default_factory=dict)  # what each one is about

    def amount(self, name: str) -> float | None:
        if name == "yearly value" and self.value:
            return self.value / max(1.0, (self.days or YEAR) / YEAR)
        return {"value": self.value, "budget": self.budget}.get(name)


def _said(documents: Documents, patterns: Sequence[str]) -> list[dict[str, Any]]:
    """The first place of the tender that says it, if there is one."""
    for words in patterns:
        for document, pages in documents.items():
            for number, page in enumerate(pages, 1):
                text = " ".join(page.split())
                if found := re.search(rf"\S*(?:{words})\S*", text, re.IGNORECASE):
                    before, after = text[: found.start()].split(), text[found.end() :].split()
                    quote = " ".join([*before[-_AROUND:], found[0], *after[:_AROUND]])
                    return [{"document": document, "page": number, "quote": quote}]
    return []


def always(documents: Documents) -> list[dict[str, Any]]:
    """What the law asks of every company and can leave it out (D-085, D-086). No model is needed.

    The agent leaves it out of its lists, because finding it does not show that it has read well.
    The page is given if the tender says it. If not, the law asks for it all the same.
    """
    return [
        {"what": what, "law": law, "where": _said(documents, patterns)}
        for what, law, patterns in _BY_LAW
    ]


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
    if asked["asks"] == "total":  # "three contracts that add up to": the company shows its largest
        parts = [sum(by_year([one], since, tender.day).values()) for one in done]
        return sum(sorted(parts, reverse=True)[: asked.get("number")])
    return max(by_year(done, since, tender.day).values(), default=0.0)


_FIGURE = re.compile(r"\d+(?:[.,]\d+)*")
_EUROS = re.compile(rf"({_FIGURE.pattern})\s*(?:€|euros?\b)", re.IGNORECASE)


def figures(text: str) -> list[float]:
    """The figures of a Spanish text: 1.093.388,42 is one million and something.

    Some write the cents with a point: 27674.16.
    """
    found = []
    for one in _FIGURE.findall(text):
        *rest, cents = re.split("[.,]", one)
        if not rest or len(cents) > 2:  # it has no cents: the last sign is for the thousands
            rest, cents = [*rest, cents], ""
        found.append(float(f"{''.join(rest)}.{cents or 0}"))
    return found


def _written(line: dict[str, Any]) -> str:
    return " ".join([*line["data"].values(), *(place["quote"] for place in line["where"])])


def _in_euros(line: dict[str, Any]) -> float | None:
    """The amount of the requirement, if the tender writes it in euros, and only one."""
    found = {figures(one)[0] for one in _EUROS.findall(line["data"].get("amount", ""))}
    return found.pop() if len(found) == 1 else None


def _number(value: Any, most: float) -> float:
    number = float(value)
    if isinstance(value, bool) or not 0 < number <= most:
        raise ValueError(f"{value} is not a possible figure")
    return number


def _asked(said: dict[str, Any], line: dict[str, Any], tender: Tender) -> dict[str, Any]:
    """What a requirement asks for, as the model says it. An amount has to be in the tender."""
    if isinstance(said.get("amount"), dict):  # {"amount": {"times": 0.7, "of": "value"}}
        said = said | {"amount": None} | said["amount"]
    asks, amount = said["asks"], None
    if asks not in ASKS:
        raise ValueError(f"{asks} is not something that a requirement asks for")
    if asks == "other":
        return {"asks": asks}
    known = {name: tender.amount(name) or 0.0 for name in ("value", "budget", "yearly value")}
    if said.get("amount") is not None:
        amount = _number(said["amount"], 1e12)
        text = _written(line)  # "equal to the estimated value" is in the record, not in the text
        right = figures(text) if _EUROS.search(text) else [*figures(text), *known.values()]
        if not any(abs(amount - one) < 1 for one in right):
            raise ValueError(f"{amount} is not in the requirement")
    elif said.get("times") is not None or said.get("of") is not None:
        # "At least the budget" is the budget once
        times = 1.0 if said.get("times") is None else _number(said["times"], 10)
        base, written = known[str(said["of"])], _in_euros(line)
        if written and not any(abs(written - one) < 1 for one in known.values()):
            amount = written  # it goes before what the program can work out
        elif base:
            amount = base * times
        else:
            raise ValueError(f"the record does not say the {said['of']}")
    number = _number(said["number"], 100) if said.get("number") is not None else None
    # "Five contracts, each one larger than the value": without the amount, any five would do
    least = asks == "contracts" and "amount" in line["data"]
    if (asks in ("best year", "total", "turnover") or least) and amount is None:
        raise ValueError("it does not say how much")
    if asks == "time" and number is None:
        raise ValueError("it does not say how many years")
    digits = said.get("digits")
    return {
        "asks": asks,
        "amount": amount,
        "number": math.ceil(number) if asks == "total" and number else None,
        "needed": (number or 1) if asks in ("contracts", "time") else amount,
        "years": max(1, round(_number(said.get("years") or 3, MOST_YEARS))),
        "digits": round(_number(digits, 8)) if digits is not None else None,
    }


def lot_number(name: str) -> str:
    """'Lote 2', 'lot 02' and '2' are the same lot."""
    found = re.search(r"\d+", name)
    return str(int(found[0])) if found else name


def _question(
    tender: Tender, lines: Sequence[dict[str, Any]], contracts: Sequence[Contract]
) -> str:
    asked = [  # if it asks for nothing, the similar contracts are still needed (D-083)
        f"{n}. "
        + (f"(lot {line['lot']}) " if "lot" in line else "")
        + f"{line['what']}. {_written(line)}"
        + (f" Condition: {line['condition']}." if "condition" in line else "")
        for n, line in enumerate(lines, 1)
    ]
    won = [
        f"{n}. {one['awarded'].year}, {one['price']:.0f} €: "
        + "; ".join(name for name in (one["title"], *one["lots"]) if name)
        for n, one in enumerate(contracts, 1)
    ]
    return "\n".join(
        [
            f"The tender: {tender.title}",
            f"Its codes: {', '.join(tender.cpv)}",
            *(f"Its lot {number}: {title}" for number, title in tender.lots.items()),
            "\nWhat it asks for:",
            *(asked or ["Nothing about earlier work or turnover."]),
            "\nThe public contracts of the company:",
            *(won or ["None."]),
        ]
    )


def _read(text: str, known: Collection[str]) -> dict[str, Any]:
    """The answer, with a list of contracts for each known lot. Without one, it is asked again."""
    said = read_object(text, ["requirements", "similar"])
    lots = said.get("lots")
    lots = lots if isinstance(lots, dict) else {}
    said["lots"] = {lot_number(name): some for name, some in lots.items()}
    if lost := [lot for lot in known if not isinstance(said["lots"].get(lot), list)]:
        raise ReportError(f"the answer does not have the contracts of the lots {sorted(lost)}")
    return said


def _chosen(said: dict[str, Any], order: int, lot: str | None) -> set[int]:
    """The contracts that are similar for a requirement: its own list, or the one of its lot.

    `lot` is None if the tender has no lots, or if the requirement is of all of them.
    """
    similar = said["similar"] if lot is None else said["lots"][lot]
    for one in said["requirements"]:
        if isinstance(one, dict) and one.get("requirement") == order:
            similar = similar if one.get("similar") is None else one["similar"]
    return {n for n in similar if type(n) is int}  # True is not the number 1


def compare(
    trace: Trace, report: Report, tender: Tender, contracts: Sequence[Contract]
) -> tuple[list[dict[str, Any]], dict[str, list[int]]]:
    """Each requirement, with what the public contracts of the company show of it.

    And its recent contracts that are similar work, even if the tender does not ask for any
    (D-083): the ones of the whole tender in "", and the ones of each lot (D-087).
    """
    lines = report.lists["requirements"]
    checks = [{"requirement": n, "state": "confirm"} for n in range(len(lines))]
    places = [n for n, line in enumerate(lines) if line["kind"] in SEEN_BY_CONTRACTS]
    given = sorted(usable(contracts, tender, MOST_YEARS), key=lambda one: -one["price"])
    given = given[:MOST_CONTRACTS]
    if not places and not given:
        return checks, {"": []}

    known = {lot_number(name) for name in tender.lots}

    def look(name: str, won: Sequence[Contract]) -> dict[str, Any]:
        question = _question(tender, [lines[n] for n in places], won)
        return asked_twice(
            trace, name, prompt("company"), question, lambda text: _read(text, known)
        )

    try:
        said = look("company", given)
        # The other way round, so it is another look and not the same one (D-082)
        other = look("company, again", given[::-1]) if len(given) > 1 else None
    except ReportError as error:  # the report is still good
        trace.note("lost look", lost="company", why=str(error))
        said = {"requirements": [], "similar": [], "lots": {lot: [] for lot in known}}
        other = None

    def chosen(order: int = 0, lot: str | None = None) -> set[int]:
        similar = _chosen(said, order, lot)
        if not other:
            return similar
        return similar & {len(given) + 1 - n for n in _chosen(other, order, lot)}

    for order, place in enumerate(places, 1):
        applies = None
        try:
            [answer] = [one for one in said["requirements"] if one["requirement"] == order]
            applies = answer.get("applies")
            asked = _asked(answer, lines[place], tender)
            lot = lot_number(lines[place].get("lot", ""))
            similar = chosen(order, lot if lot in known else None)
        except (AttributeError, KeyError, TypeError, ValueError) as error:
            checks[place] = {"requirement": place, "state": "unclear", "why": repr(error)}
        else:
            if asked["asks"] != "other":
                checks[place] = {"requirement": place, **_check(asked, given, similar, tender)}
        if "condition" in lines[place] and type(applies) is bool:
            checks[place]["applies"] = applies
    trace.note("compare", given=len(given), left_out=len(contracts) - len(given))

    def recent(lot: str | None = None) -> list[int]:
        done = [one for n, one in enumerate(given, 1) if n in chosen(lot=lot)]
        return [one["tender"] for one in usable(done, tender, RECENT)]

    return checks, {"": recent(), **{lot: recent(lot) for lot in sorted(known)}}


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
    # Two contracts that reach the amount of three are not three: what is left is to find another
    missing = max(0, (asked["number"] or 0) - len(counted))
    if seen >= asked["needed"] and not missing:
        state = "shown"
    else:  # the public contracts are only a part of the turnover, so it is not strange
        state = "confirm" if asked["asks"] == "turnover" else "not shown"
    return {
        **asked,
        "seen": round(seen, 2),
        "state": state,
        **({"missing": missing} if missing else {}),
        "contracts": [one["tender"] for one in counted],
    }


def advice(
    report: Report, checks: Sequence[dict[str, Any]], similar: dict[str, list[int]]
) -> dict[str, str]:
    """The advice for each lot, or for the whole tender if no requirement is of one lot.

    It is never "do not bid": public contracts cannot show that a company fails (D-079). And it is
    "bid" only if some similar work can be seen, so nobody gets it for free (D-083). If it is known
    what a lot is about, the work has to be like that lot: what is asked for all of them can be
    shown with the work of another one (D-087).
    """
    lines = report.lists["requirements"]
    lots = sorted({line["lot"] for line in lines if "lot" in line}) or [""]
    found = {}
    for lot in lots:
        own = [
            (check, line)
            for check, line in zip(checks, lines, strict=True)
            if line.get("lot", lot) == lot and check.get("applies", "condition" not in line)
        ]
        lost = {check["state"] for check, _ in own} & {"not shown", "unclear"}
        known = lot != "" and lot_number(lot) in similar
        seen = similar[lot_number(lot) if known else ""] or any(
            check["state"] == "shown" and check["asks"] in WORK and ("lot" in line or not known)
            for check, line in own
        )
        found[lot] = BID if seen and not lost else NOT_ENOUGH
    return found
