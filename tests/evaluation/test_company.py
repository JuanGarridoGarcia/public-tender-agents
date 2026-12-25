"""What the public contracts of a company show of a tender, and the advice that comes out."""

import json
from collections.abc import Callable
from dataclasses import replace
from datetime import date, timedelta
from pathlib import Path
from typing import Any

import pytest

from evaluation import run
from evaluation.keys import KEYS, KINDS, read_key
from tender_agents.company import (
    SEEN_BY_CONTRACTS,
    Tender,
    advice,
    by_year,
    compare,
    figures,
    shown_by,
    usable,
)
from tender_agents.report import Report
from tender_agents.settings import read_settings
from tender_agents.trace import Trace
from tests.client.conftest import openrouter  # noqa: F401
from tests.client.imitation import Imitation

# Real: tender 20697894, selling the tickets of a theatre, and the contracts of who won it.
CASE = json.loads((Path(__file__).parents[1] / "fixtures/contracts.json").read_text())
CONTRACTS = [c | {"awarded": date.fromisoformat(c["awarded"])} for c in CASE["contracts"]]
THEATRE = Tender(
    CASE["title"],
    CASE["cpv"],
    date.fromisoformat(CASE["day"]),
    CASE["value"],
    CASE["budget"],
    CASE["days"],
)
CONCERTS, ELDA, TOWN_HALL = 13836468, 18126940, 14957424
CONCERTS_BEFORE, ELDA_BEFORE = 3602646, 7884790
PRACTICE = json.loads((Path(__file__).parents[1] / "fixtures/practice.json").read_text())
TICKETS = [c for c in CONTRACTS if c["tender"] != TOWN_HALL]
FAR = date(2100, 1, 1)
EVER = date(2000, 1, 1)

type Line = dict[str, Any]
Ask = Callable[..., tuple[list[Line], dict[str, str], list[Any]]]


def _of(*tenders: int) -> list[dict[str, Any]]:
    return [c for c in CONTRACTS if c["tender"] in tenders]


def _line(kind: str, quote: str, **more: Any) -> Line:
    place = {"document": "administrative", "page": 24, "quote": quote}
    return {"kind": kind, "what": "It", "data": {}, "where": [place], **more}


WORK = _line("technical solvency", "importe igual o superior a 40.974,39 € en el mejor año")
TURNOVER = _line("economic solvency", "volumen de negocios de 58.534,84 €")
CERTIFICATE = _line("certificate", "certificado ISO 27001 en vigor")
ANSWER: Line = {"requirement": 1, "asks": "best year", "amount": 40974.39, "years": 3}


def _asked(asks: str, amount: float | None = None, years: int = 3, needed: float = 1) -> Line:
    return {"asks": asks, "amount": amount, "years": years, "needed": needed, "digits": None}


def _again(said: Any, last: int) -> Any:
    """The same answer to the second question, which has the contracts the other way round."""

    def turned(similar: Any) -> Any:
        if not isinstance(similar, list):
            return similar
        return [last + 1 - n if type(n) is int else n for n in similar]

    if not isinstance(said, dict) or not isinstance(said.get("requirements"), list):
        return said
    lines = [
        one | {"similar": turned(one["similar"])}
        if isinstance(one, dict) and "similar" in one
        else one
        for one in said["requirements"]
    ]
    return said | {"requirements": lines, "similar": turned(said["similar"])}


@pytest.fixture
def ask(openrouter: Imitation, tmp_path: Path) -> Ask:  # noqa: F811
    """Compares a report with a company. The model answers what the test says."""

    def compared(
        lines: list[Line],
        *said: Any,
        contracts: list[dict[str, Any]] = CONTRACTS,
        tender: Tender = THEATRE,
    ) -> tuple[list[Line], dict[str, str], list[Any]]:
        settings = replace(read_settings(), address=openrouter.address)
        given = min(200, len(usable(contracts, tender, 10)))
        if len(said) == 1 and given > 1:  # it says the same when it is asked again
            said = (*said, _again(said[0], given))
        texts = [one if isinstance(one, str) else json.dumps(one) for one in said]
        openrouter.plan = [{"choices.0.message.content": text} for text in texts]
        openrouter.questions.clear()
        number = len(list(tmp_path.iterdir()))
        trace = Trace(run.new_model(settings, run.Job("whole", "1", 1), tmp_path / str(number), 1))
        report = Report({"requirements": lines, "risks": [], "price": [], "documents": []})
        before = json.dumps(report.content())
        checks = compare(trace, report, tender, contracts)
        assert json.dumps(report.content()) == before
        return checks, advice(report, checks), openrouter.questions

    return compared


def _given(*tenders: int, contracts: list[dict[str, Any]] = CONTRACTS) -> list[int]:
    """The numbers that these contracts have in the question: the largest one is the first."""
    order = sorted(contracts, key=lambda c: -c["price"])
    return [n for n, c in enumerate(order, 1) if c["tender"] in tenders]


# T4.31
def test_the_example_adds_up_to_what_was_calculated_by_hand() -> None:
    """The concert hall: 74,614.71 € in 731 days, with 230 of them in 2024 and 365 in 2025.

    Elda: 23,400 € in 731 days, with 9 of them in 2025. Almoradí: 37,500 € in 1,461 days.
    """
    tickets = by_year(TICKETS, date(2024, 1, 1), THEATRE.day)
    concerts, elda, town_hall = 74614.71 / 731, 23400 / 731, 37500 / 1461
    assert tickets[2025] == pytest.approx(365 * concerts + 9 * elda, abs=0.01)
    assert shown_by(_asked("best year"), TICKETS, THEATRE) == pytest.approx(37544.42, abs=0.01)
    with_computers = 365 * concerts + 9 * elda + 365 * town_hall
    assert shown_by(_asked("best year"), CONTRACTS, THEATRE) == pytest.approx(with_computers)
    assert with_computers == pytest.approx(46913.00, abs=0.01)
    # The three years go from 15 October 2023 to 15 October 2026.
    recent = _of(CONCERTS, ELDA)
    whole = 74614.71 + 296 * elda
    assert shown_by(_asked("total"), recent, THEATRE) == pytest.approx(whole)
    assert shown_by(_asked("total", years=1), recent, THEATRE) == pytest.approx(
        214 * concerts + 296 * elda
    )


# T4.31
@pytest.mark.parametrize("contract", CONTRACTS, ids=lambda c: c["tender"])
def test_the_years_of_a_contract_add_up_to_its_price(contract: dict[str, Any]) -> None:
    shared = by_year([contract], EVER, FAR)
    assert sum(shared.values()) == pytest.approx(contract["price"])
    assert min(shared) == contract["awarded"].year
    assert len(shared) == (contract["awarded"] + timedelta(contract["days"] - 1)).year - (
        contract["awarded"].year - 1
    )
    unknown = by_year([contract | {"days": None}], EVER, FAR)
    assert unknown == by_year([contract | {"days": 365}], EVER, FAR)


# T4.31
@pytest.mark.parametrize(
    ("change", "counts"),
    [
        ({}, True),
        ({"framework": None}, True),  # an old record that does not say it
        ({"framework": True}, False),
        ({"price": None}, False),
        ({"price": 0.0}, False),
        ({"awarded": THEATRE.day}, False),
        ({"awarded": THEATRE.day + timedelta(1)}, False),
        ({"awarded": THEATRE.day - timedelta(1)}, True),
        ({"awarded": date(2021, 10, 14)}, False),  # it ended three years and one day before
        ({"awarded": date(2021, 10, 18)}, True),
        ({"days": 10**7}, True),
    ],
)
def test_what_is_not_work_of_the_period_does_not_count(
    change: dict[str, Any], counts: bool
) -> None:
    contract = _of(CONCERTS)[0] | change
    for asks in ("best year", "total", "contracts", "turnover"):
        assert (shown_by(_asked(asks), [contract], THEATRE) > 0) is counts, asks


# T4.31
def test_contracts_and_years_of_work_are_counted() -> None:
    recent = _of(CONCERTS, ELDA)
    assert shown_by(_asked("contracts"), recent, THEATRE) == 2
    # Elda was awarded ten months before, so only 9,475 € of its price are done.
    assert shown_by(_asked("contracts", 9475), recent, THEATRE) == 2
    assert shown_by(_asked("contracts", 9476), recent, THEATRE) == 1
    # From 22 November 2021, 731 days. From 16 May 2024 to the day of the tender, 882.
    years = shown_by(_asked("time"), _of(ELDA_BEFORE, CONCERTS, ELDA), THEATRE)
    assert years == pytest.approx((731 + 882) / 365.25)
    assert shown_by(_asked("time"), [*recent, *recent], THEATRE) == pytest.approx(882 / 365.25)
    # A short contract inside a long one, and one that ended before the three years.
    inside = _of(ELDA)[0] | {"awarded": date(2024, 6, 1), "days": 30}
    assert shown_by(_asked("time"), [*recent, inside], THEATRE) == pytest.approx(882 / 365.25)
    old = shown_by(_asked("time"), _of(CONCERTS_BEFORE), THEATRE)
    assert old == pytest.approx(731 / 365.25)


# T4.31
def test_the_figures_of_the_tender_are_read_well() -> None:
    """How they are written in the real keys, and some that are not Spanish."""
    text = (
        "1.093.388,42 € 35.520€ 59.504,13 200.000,00€ 30000 1,5 y 40,974 o 27674.16€ y 7 120,000.00"
    )
    said = figures(text)
    assert said == [1093388.42, 35520, 59504.13, 200000, 30000, 1.5, 40974, 27674.16, 7, 120000]
    value = THEATRE.value
    assert value
    assert THEATRE.amount("yearly value") == pytest.approx(value / 2, rel=0.01)
    assert replace(THEATRE, days=90).amount("yearly value") == value
    assert replace(THEATRE, days=None).amount("yearly value") == value


# T4.31
@pytest.mark.parametrize(
    ("prices", "number", "state", "missing"),
    [
        ([20000, 15000, 6000], 3, "shown", None),
        ([1, 20000, 500, 15000, 6000], 3, "shown", None),
        ([30000, 20000], 3, "not shown", 1),  # two are enough money, and they are not three
        ([90000], 3, "not shown", 2),
        ([], 3, "not shown", 3),
        ([20000, 15000, 5000], 3, "not shown", None),
        ([10000] * 9, 3, "not shown", None),  # all of them reach it, and no three do
        ([30000, 20000], None, "shown", None),  # the tender does not say how many
        ([10000] * 9, None, "shown", None),
    ],
)
def test_contracts_that_have_to_add_up(
    prices: list[float], number: int | None, state: str, missing: int | None, ask: Ask
) -> None:
    """ "Three contracts that add up to 40,974.39 €" is neither each of them nor only one."""
    one = _of(CONCERTS)[0] | {"awarded": date(2025, 1, 1), "days": 90}
    contracts = [one | {"tender": n, "price": float(price)} for n, price in enumerate(prices)]
    said = ANSWER | {"asks": "total", "number": number}
    answer = {"requirements": [said], "similar": list(range(1, 10))}
    [check], advised, _ = ask([WORK], answer, contracts=contracts)
    assert (check["state"], check.get("missing")) == (state, missing)
    best = sorted(prices, reverse=True)[:number]
    assert check["seen"] == pytest.approx(sum(best))  # it is told also if one is missing
    assert advised == {"": "bid if confirmed" if state == "shown" else "review first"}


# T4.32
@pytest.mark.parametrize(
    ("written", "said", "needed"),
    [
        # The value of the tender is 58,534.84 €, its budget 29,267.42 € and one year 29,287.47 €.
        ("70 % de la anualidad (20.487,19 €)", {"times": 0.7, "of": "value"}, 20487.19),
        ("70 % de la anualidad (20487.19 euros)", {"times": 0.7, "of": "value"}, 20487.19),
        ("20.487,19 €", {"amount": {"times": 0.7, "of": "value"}}, 20487.19),
        ("70 % de la anualidad", {"amount": {"times": 0.7, "of": "value"}}, 40974.388),
        ("70 % de la anualidad", {"times": 0.7, "of": "value"}, 40974.388),
        # The figure that is written is the one that is multiplied, and not the amount.
        ("1,5 veces el valor (58.534,84 €)", {"times": 1.5, "of": "value"}, 87802.26),
        ("1,5 veces el presupuesto (29.267,42 €)", {"times": 1.5, "of": "budget"}, 43901.13),
        ("de 10.000 € a 20.000 €", {"times": 0.7, "of": "value"}, 40974.388),  # which one?
        # An amount that is in the public record, and not in the requirement.
        ("igual al valor estimado", {"amount": 58534.84}, 58534.84),
        ("igual al presupuesto", {"amount": 29267.42}, 29267.42),
        ("igual al presupuesto", {"of": "budget"}, 29267.42),
        ("igual a 90.000 €", {"amount": 58534.84}, None),
        ("igual al valor estimado", {"amount": 58500}, None),
        ("20.487,19 €", {"times": 0.7, "of": "the moon"}, None),
        ("20.487,19 €", {"times": 70, "of": "value"}, None),
    ],
)
def test_the_amount_that_the_tender_writes_goes_first(
    written: str, said: Line, needed: float | None, ask: Ask
) -> None:
    line = _line("technical solvency", "Trabajos similares", data={"amount": written})
    answer = {"requirement": 1, "asks": "best year", **said}
    [check], _, _ = ask([line], {"requirements": [answer], "similar": []})
    assert check.get("needed") == (needed and pytest.approx(needed)), check
    assert check["state"] == ("not shown" if needed else "unclear")


# T4.32
@pytest.mark.parametrize("more", [{"times": 20, "of": "value"}, {"amount": 5}, {"years": 99}])
def test_the_figures_of_what_is_not_added_up_do_not_matter(more: Line, ask: Ask) -> None:
    """An insurance of twenty times the value is a question for the company."""
    said = {"requirements": [{"requirement": 1, "asks": "other", **more}], "similar": []}
    [check], advised, _ = ask([WORK], said)
    assert (check["state"], advised) == ("confirm", {"": "bid if confirmed"})


# T4.32
@pytest.mark.parametrize(
    ("change", "state"),
    [
        # What a good answer gives, so that the test does not pass by refusing everything.
        ({}, "shown"),
        ({"amount": None, "times": 0.7, "of": "value"}, "shown"),
        ({"amount": None, "times": 1, "of": "budget"}, "shown"),
        ({"amount": None, "times": 1, "of": "yearly value"}, "shown"),
        ({"asks": "contracts", "amount": None, "number": 2}, "shown"),
        ({"asks": "contracts", "number": 1}, "shown"),
        ({"asks": "time", "amount": None, "number": 2}, "shown"),
        ({"digits": 3}, "shown"),
        # An amount that the requirement does not say.
        ({"amount": 30000}, "unclear"),
        ({"amount": 4097.439}, "unclear"),
        ({"amount": 0}, "unclear"),
        ({"amount": -40974.39}, "unclear"),
        ({"amount": "NaN"}, "unclear"),
        ({"amount": True}, "unclear"),
        ({"amount": "forty"}, "unclear"),
        ({"amount": None}, "unclear"),
        ({"amount": None, "times": 0.7}, "unclear"),
        ({"amount": None, "times": 0.7, "of": "the moon"}, "unclear"),
        ({"amount": None, "times": 0, "of": "value"}, "unclear"),
        # A question that does not exist, or without its figure.
        ({"asks": "luck"}, "unclear"),
        ({"asks": ["best year"]}, "unclear"),
        ({"asks": None}, "unclear"),
        ({"asks": "time"}, "unclear"),
        ({"asks": "contracts", "amount": None, "number": 0}, "unclear"),
        ({"asks": "contracts", "amount": None, "number": True}, "unclear"),
        ({"years": 11}, "unclear"),
        ({"years": 1000}, "unclear"),
        ({"years": "tres"}, "unclear"),
        ({"digits": 0}, "unclear"),
        ({"digits": 90}, "unclear"),
        ({"requirement": 2}, "unclear"),
        ({"requirement": "1"}, "unclear"),
    ],
)
def test_a_strange_requirement_is_never_shown(change: Line, state: str, ask: Ask) -> None:
    """The company has twice the work that is asked for, so only the answer can fail."""
    plenty = [c | {"price": c["price"] * 2} for c in CONTRACTS]
    similar = _given(CONCERTS, ELDA, contracts=plenty)
    said = {"requirements": [ANSWER | change], "similar": similar}
    [check], advised, _ = ask([WORK], said, contracts=plenty)
    assert check["state"] == state, check
    assert advised == {"": "bid if confirmed" if state == "shown" else "review first"}


# T4.32
@pytest.mark.parametrize(
    "similar",
    [
        [],
        [0],
        [-1],
        [99],
        [True],
        ["2"],
        [2.0],
        [None],
        [[2]],
        [{"number": 2}],
        "2",
        None,
        [3],  # only the computers of a town hall
        [4, 4, 4, 4, 4, 4, 4, 4, 4],  # Elda, nine times
    ],
)
def test_a_contract_that_does_not_exist_or_is_repeated_does_not_help(
    similar: Any, ask: Ask
) -> None:
    said = {"requirements": [ANSWER], "similar": similar}
    [check], advised, _ = ask([WORK], said, said)
    assert check["state"] in ("not shown", "unclear")
    assert advised == {"": "review first"}


# T4.32
@pytest.mark.parametrize(
    "requirements",
    [
        [],
        [ANSWER, ANSWER],
        [ANSWER, {"requirement": 1, "asks": "other"}],
        [ANSWER, "text"],
        ["text"],
        [None],
        None,
        {},
    ],
)
def test_a_requirement_that_is_forgotten_or_answered_twice_is_told(
    requirements: Any, ask: Ask
) -> None:
    said = {"requirements": requirements, "similar": _given(CONCERTS, ELDA, TOWN_HALL)}
    [check], advised, _ = ask([WORK], said, said)
    assert (check["state"], advised) == ("unclear", {"": "review first"})
    assert check["why"]


# T4.32
def test_a_record_with_a_budget_of_zero_does_not_make_it_easy(ask: Ask) -> None:
    """Some real records say zero, and anybody would reach a part of it."""
    said = ANSWER | {"amount": None, "times": 1, "of": "budget"}
    answer = {"requirements": [said], "similar": _given(CONCERTS)}
    [check], advised, _ = ask([WORK], answer, tender=replace(THEATRE, budget=0.0))
    assert (check["state"], advised) == ("unclear", {"": "review first"})


# T4.32
def test_only_the_contracts_that_count_are_told(ask: Ask) -> None:
    similar = _given(CONCERTS, CONCERTS_BEFORE)
    [check], _, _ = ask([WORK], {"requirements": [ANSWER], "similar": similar})
    assert check["contracts"] == [CONCERTS]
    years = {"requirement": 1, "asks": "time", "number": 4}
    [check], _, _ = ask([WORK], {"requirements": [years], "similar": similar})
    assert sorted(check["contracts"]) == [CONCERTS_BEFORE, CONCERTS]
    assert check["state"] == "shown"


# T4.32
def test_the_code_decides_only_if_the_tender_says_so(ask: Ask) -> None:
    """By the code, the computers of a town hall are the same as selling tickets (D-080)."""
    similar = _given(CONCERTS, ELDA)
    [by_title], advised, _ = ask([WORK], {"requirements": [ANSWER], "similar": similar})
    assert (by_title["seen"], by_title["state"]) == (37544.42, "not shown")
    assert sorted(by_title["contracts"]) == [CONCERTS, ELDA]
    assert advised == {"": "review first"}
    [by_code], advised, _ = ask([WORK], {"requirements": [ANSWER | {"digits": 3}], "similar": []})
    assert (by_code["seen"], by_code["state"]) == (46913.0, "shown")
    assert TOWN_HALL in by_code["contracts"]
    [exact], _, _ = ask([WORK], {"requirements": [ANSWER | {"digits": 8}], "similar": similar})
    assert exact["contracts"] == []


# T4.32
def test_the_model_gets_the_largest_contracts_and_the_numbers_are_theirs(ask: Ask) -> None:
    small = [
        CONTRACTS[-1] | {"tender": n, "awarded": date(2025, 1, 1), "price": 1.0 + n / 1000}
        for n in range(250)
    ]
    said = {"requirements": [ANSWER], "similar": [1, 200, 201]}
    [check], _, [question, _] = ask([WORK], said, contracts=[*small, *_of(CONCERTS)])
    assert check["contracts"] == [CONCERTS, 51]
    assert question["messages"][1]["content"].count("Sistema de venta telemática") == 199


# T4.32
@pytest.mark.parametrize(
    ("first", "again", "counted"),
    [
        ([CONCERTS, ELDA], [CONCERTS, ELDA], [CONCERTS, ELDA]),
        ([CONCERTS, ELDA], [ELDA, TOWN_HALL], [ELDA]),
        ([ELDA], [CONCERTS, ELDA, TOWN_HALL], [ELDA]),  # it goes too far only the second time
        ([CONCERTS, ELDA, TOWN_HALL], [ELDA], [ELDA]),  # or only the first one
        ([CONCERTS], [ELDA], []),
        ([], [CONCERTS, ELDA], []),
        ([CONCERTS, ELDA], [], []),
    ],
)
@pytest.mark.parametrize("own", [False, True])
def test_only_what_is_chosen_twice_counts(
    first: list[int], again: list[int], counted: list[int], own: bool, ask: Ask
) -> None:
    def said(similar: list[int]) -> Line:
        if own:  # the list of that requirement
            return {"requirements": [ANSWER | {"similar": similar}], "similar": [1, 2, 3, 4, 5]}
        return {"requirements": [ANSWER], "similar": similar}

    given = len(usable(CONTRACTS, THEATRE, 10))
    turned = [given + 1 - n for n in _given(*again)]
    [check], _, questions = ask([WORK], said(_given(*first)), said(turned))
    assert sorted(check["contracts"]) == sorted(counted)
    # The second time nobody tells it what it said, and the contracts are the other way round.
    [one, other] = [q["messages"][1]["content"].splitlines() for q in questions]
    names = [[line.split(". ", 1)[1] for line in lines[-given:]] for lines in (one, other)]
    assert names[0] == names[1][::-1]
    assert one[:-given] == other[:-given]
    assert [len(q["messages"]) for q in questions] == [2, 2]


# T4.32
@pytest.mark.parametrize("again", ["nothing", {"requirements": []}, {"similar": [1]}])
def test_if_the_second_look_is_lost_nothing_is_shown(again: Any, ask: Ask) -> None:
    good = {"requirements": [ANSWER | {"digits": 3}], "similar": _given(CONCERTS)}
    [check], advised, _ = ask([WORK], good, again, again)
    assert (check["state"], advised) == ("unclear", {"": "review first"})


# T4.32
@pytest.mark.parametrize("tenders", [(), (CONCERTS,)])
def test_with_one_contract_or_none_it_is_asked_once(tenders: tuple[int, ...], ask: Ask) -> None:
    said = {"requirements": [ANSWER], "similar": [1]}
    [check], _, questions = ask([WORK], said, contracts=_of(*tenders))
    assert (check["contracts"], len(questions)) == (list(tenders), 1)
    two = _of(CONCERTS, ELDA)
    [check], _, questions = ask([WORK], said, {**said, "similar": [1]}, contracts=two)
    assert (check["contracts"], len(questions)) == ([], 2)


# T4.32
def test_a_strange_line_of_the_second_look_does_not_spoil_the_others(ask: Ask) -> None:
    said = {"requirements": [ANSWER], "similar": [1, 2]}
    again = {"requirements": ["text", None, ANSWER], "similar": [1, 2]}
    [check], _, _ = ask([WORK], said, again, contracts=_of(CONCERTS, ELDA))
    assert sorted(check["contracts"]) == [CONCERTS, ELDA]


def _plain(line: Line) -> Line:
    names = ("kind", "what", "data", "where", "lot", "condition")
    return {name: line[name] for name in names if name in line}


# T4.33
@pytest.mark.parametrize("path", sorted(KEYS.glob("*.json")), ids=lambda path: path.stem)
@pytest.mark.parametrize("asks", ["other", "contracts"])
def test_with_real_tenders_nothing_that_is_not_public_is_taken_for_granted(
    asks: str, path: Path, ask: Ask
) -> None:
    lines = [_plain(line) for line in read_key(path)["requirements"]]
    seen = [n for n, line in enumerate(lines) if line["kind"] in SEEN_BY_CONTRACTS]
    said = [{"requirement": n, "asks": asks} for n in range(1, len(seen) + 1)]
    checks, advised, questions = ask(lines, {"requirements": said, "similar": [1, 2, 3, 4]})
    assert [check["requirement"] for check in checks] == list(range(len(lines)))
    states = {n: check["state"] for n, check in enumerate(checks)}
    expected = "shown" if asks == "contracts" else "confirm"
    assert states == {n: expected if n in seen else "confirm" for n in range(len(lines))}
    assert set(advised.values()) == {"bid if confirmed"}
    assert set(advised) == ({line["lot"] for line in lines if "lot" in line} or {""})
    assert len(questions) == 2 * bool(seen)  # with nothing to compare, nothing is paid
    nobody, advised, _ = ask(lines, {"requirements": said, "similar": []}, contracts=[])
    assert {check["state"] for check in nobody} <= {"confirm", "not shown"}
    if asks == "contracts" and seen:
        assert "review first" in advised.values()


# T4.33
def test_each_lot_has_its_own_advice(ask: Ask) -> None:
    """20845616 asks for 10,220 € in the first lot, and for 12,950 € in the second one."""
    lines = [_plain(line) for line in read_key(KEYS / "20845616.json")["requirements"]]
    places = [n for n, line in enumerate(lines) if line["kind"] in SEEN_BY_CONTRACTS]
    amounts = {"1": 10220, "2": 12950}
    said = [
        {"requirement": n, "asks": "best year", "amount": amounts[lines[place]["lot"]]}
        if lines[place]["what"].startswith("Similar")
        else {"requirement": n, "asks": "other"}
        for n, place in enumerate(places, 1)
    ]
    contract = _of(CONCERTS)[0] | {"price": 24000.0, "awarded": date(2024, 1, 1)}  # 12,000 a year
    answer = {"requirements": said, "similar": [1]}
    _, advised, _ = ask(lines, answer, contracts=[contract])
    assert advised == {"1": "bid if confirmed", "2": "review first"}


# T4.33
def test_the_advice_of_each_situation(ask: Ask) -> None:
    good, bad = _given(CONCERTS, ELDA, TOWN_HALL), _given(ELDA)
    work = {"requirements": [ANSWER], "similar": good}
    assert ask([WORK, CERTIFICATE], work)[1] == {"": "bid if confirmed"}
    assert ask([WORK, CERTIFICATE], work | {"similar": bad})[1] == {"": "review first"}
    # What only some companies need is asked, and it does not stop the others.
    only_some = WORK | {"condition": "If the company is new"}
    checks, advised, _ = ask([only_some], work | {"similar": bad})
    assert (checks[0]["state"], advised) == ("not shown", {"": "bid if confirmed"})
    # Private clients are not public, so a turnover that is not reached is only a question.
    turnover = {"requirement": 1, "asks": "turnover", "amount": 58534.84}
    checks, advised, _ = ask([TURNOVER], {"requirements": [turnover], "similar": []})
    assert (checks[0]["state"], checks[0]["seen"]) == ("confirm", 46913.0)
    assert advised == {"": "bid if confirmed"}
    rich = [c | {"price": c["price"] * 2} for c in CONTRACTS]
    checks, _, _ = ask([TURNOVER], {"requirements": [turnover], "similar": []}, contracts=rich)
    assert checks[0]["state"] == "shown"
    assert ask([])[1] == {"": "bid if confirmed"}
    assert set(KINDS["requirements"]) > SEEN_BY_CONTRACTS


# T4.33
@pytest.mark.parametrize(
    ("applies", "with_condition", "without"),
    [
        (True, "review first", "review first"),
        (False, "bid if confirmed", "review first"),  # only a condition of the tender excuses it
        (None, "bid if confirmed", "review first"),
        ("no", "bid if confirmed", "review first"),
        (0, "bid if confirmed", "review first"),
    ],
)
@pytest.mark.parametrize("answer", [ANSWER, {"requirement": 1, "asks": "luck"}])
def test_a_condition_does_not_hide_what_the_company_has_to_meet(
    answer: Line, applies: Any, with_condition: str, without: str, ask: Ask
) -> None:
    said = {"requirements": [answer | {"applies": applies}], "similar": []}
    condition = {"condition": "The proof is not handed in, but it has to be met"}
    _, advised, [question, _] = ask([WORK | condition], said)
    assert advised == {"": with_condition}
    assert condition["condition"] in question["messages"][1]["content"]
    _, advised, _ = ask([WORK], said)
    assert advised == {"": without}


# T4.33
def test_a_forgotten_requirement_does_not_take_what_was_said_of_another(ask: Ask) -> None:
    only_some = WORK | {"condition": "If the company is new"}
    said = {"requirements": [ANSWER | {"applies": True}], "similar": []}
    checks, _, _ = ask([only_some, only_some], said)
    assert [check.get("applies") for check in checks] == [True, None]


# T4.33
def test_the_contracts_of_one_requirement_do_not_change_the_others(ask: Ask) -> None:
    """One can ask for a more specific kind of work than the others."""
    both, one = _given(CONCERTS, ELDA), _given(ELDA)
    said = [
        ANSWER | {"requirement": 1},
        ANSWER | {"requirement": 2, "similar": one},
        ANSWER | {"requirement": 3, "similar": []},
        ANSWER | {"requirement": 4, "similar": None},
        ANSWER | {"requirement": 5, "similar": "all"},
    ]
    checks, _, _ = ask([WORK] * 5, {"requirements": said, "similar": both})
    counted = [sorted(check["contracts"]) for check in checks]
    assert counted == [[CONCERTS, ELDA], [ELDA], [], [CONCERTS, ELDA], []]


# T4.35
@pytest.mark.parametrize("case", PRACTICE, ids=lambda case: case["tender"])
def test_the_mistakes_of_the_practice_do_not_come_back(case: dict[str, Any], ask: Ask) -> None:
    """What seven real tenders ask for, the real contracts, and what the model really answered."""
    contracts = [c | {"awarded": date.fromisoformat(c["awarded"])} for c in case["contracts"]]
    day = date.fromisoformat(case["day"])
    record = [case[name] for name in ("value", "budget", "days")]
    tender = Tender(case["title"], case["cpv"], day, *record)
    checks, advised, _ = ask(
        case["requirements"], *case["answers"], contracts=contracts, tender=tender
    )
    assert advised == {"": case["advice"]}, case["why"]
    assert "unclear" not in {check["state"] for check in checks}
