"""The business figures (D-077, D-084, D-085)."""

import csv
import json
import math
from collections.abc import Sequence
from pathlib import Path
from typing import Any

import pytest

from evaluation import business
from evaluation.business import ENOUGH, RIGHT, TRUE, Figure, figures, judged
from evaluation.companies import Excluded, practice, read_excluded
from evaluation.keys import KEYS
from tender_agents.company import BID, NOT_ENOUGH, always
from tender_agents.quotes import is_on_page

FIXTURE = Path(__file__).parents[1] / "fixtures/practice.json"
PRACTICE = {str(case["tender"]): case for case in json.loads(FIXTURE.read_text())}
COMPANY = "A28855260"
CLAUSE = (
    "Las personas jurídicas sólo podrán ser adjudicatarias de contratos cuyas prestaciones estén"
    " comprendidas dentro de los fines, objeto o\námbito de actividad que, a tenor de sus estatutos"
    " o reglas fundacionales, les sean propios."
)
PLAN = (
    "En el caso de que la adjudicataria sea una empresa obligada a contar con un plan de igualdad"
    " de conformidad con lo dispuesto en el artículo 45.2 de la Ley Orgánica 3/2007"
)
POINTS = (
    "la propuesta de adjudicación se realizará a favor del licitador que acredite que cuenta con"
    " un plan de igualdad previamente visado por el Instituto Balear de la Mujer"
)


def _run(
    advice: dict[str, str], lines: Sequence[dict[str, Any]] = (), states: str = "", **more: Any
) -> dict[str, Any]:
    states = states or "confirm " * len(lines)
    checks = [
        {"requirement": n, "state": s.replace("_", " ")} for n, s in enumerate(states.split())
    ]
    one = {"advice": advice, "similar": [], "checks": checks}
    return {"report": {"requirements": lines}, "companies": {COMPANY: one}, **more}


def _line(quote: str, **more: Any) -> dict[str, Any]:
    place = {"document": "administrative", "page": 7, "quote": quote}
    return {"kind": "certificate", "what": "A certificate", "data": {}, "where": [place], **more}


def _case(missing: str = "not public", **more: Any) -> Excluded:
    about: dict[str, Any] = {"tender": "1", "company": COMPANY, "why": "why", "source": "source"}
    return Excluded(missing=missing, **about | more)


# T4.36
def test_the_three_questions_are_apart_and_nobody_is_left_out() -> None:
    """The nine real tenders of the practice, one more with two lots and one without an advice."""
    runs = {tender: _run({"": case["advice"]}) for tender, case in PRACTICE.items()}
    runs |= {"lots": _run({"1": BID, "2": NOT_ENOUGH}), "failed": _run({})}
    bids = [t for t, case in PRACTICE.items() if case["advice"] == BID]
    assert 0 < len(bids) < 9
    checked = {
        f"{t} {COMPANY}": {"advice": run["companies"][COMPANY]["advice"], "right": t != bids[0]}
        for t, run in runs.items()
    }
    found = figures(runs, checked)
    assert found[ENOUGH] == Figure(len(bids) + 1, 11)
    assert found[RIGHT] == Figure(len(bids), len(bids) + 1)
    assert found[TRUE] == Figure(9 - len(bids), 9 - len(bids))
    # Two companies of the same tender are two cases.
    two = {"companies": runs["lots"]["companies"] | {"B12345674": {"advice": {"": BID}}}}
    assert figures({"t": two}, {})[ENOUGH] == Figure(2, 2)


# T4.36
@pytest.mark.parametrize("answer", [{}, {"advice": {"": NOT_ENOUGH}, "right": True}])
def test_an_advice_that_nobody_has_checked_has_no_share(answer: dict[str, Any]) -> None:
    """Also if the advice changed after a person looked at it."""
    checked = {f"a {COMPANY}": {"advice": {"": BID}, "right": True}, f"b {COMPANY}": answer}
    figure = figures({"a": _run({"": BID}), "b": _run({"": BID})}, checked)[RIGHT]
    assert (figure.good, figure.of, figure.left) == (1, 2, 1)
    assert "%" not in str(figure)


# T4.36
def test_the_interval_is_the_one_of_wilson() -> None:
    """Its ends are the shares from which the one that was seen is 1.96 deviations away."""
    for n in range(1, 60):
        for good in range(n + 1):
            for end in Figure(good, n).interval():
                assert -1e-9 <= end <= 1 + 1e-9
                deviation = math.sqrt(max(0, end * (1 - end)) / n)
                assert abs(good / n - end) == pytest.approx(1.959964 * deviation, abs=1e-6)
            low, high = Figure(good, n).interval()
            assert low - 1e-9 <= good / n <= high + 1e-9
    assert str(Figure(27, 28)) == "27 of 28, 96% (82% to 99%)"
    assert "%" not in str(Figure(0, 0))


# T4.36
def test_the_figures_come_out_of_the_saved_reports(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """The same tender read twice is not two tenders, and one that was not read is told."""
    first, second = {"": BID}, {"": NOT_ENOUGH}
    for name, advice in (("7.1", first), ("8.1", first), ("7.2", second), ("8.2", first)):
        (tmp_path / f"{name}.json").write_text(json.dumps(_run(advice)))
    checked = {f"{tender} {COMPANY}": {"advice": first, "right": True} for tender in "78"}
    (tmp_path / "checked").write_text(json.dumps(checked))
    cases = [_case("experience", tender=tender) for tender in "79"]
    monkeypatch.setattr(business, "read_excluded", lambda: cases)
    folder = str(tmp_path)
    assert business.main([folder, "--checked", f"{folder}/checked", "--excluded", folder]) == 0
    parts = capsys.readouterr().out.split("repetition ")[1:]
    assert [part[0] for part in parts] == ["1", "2", "1", "2"]
    assert f"{ENOUGH}: 2 of 2" in parts[0]
    assert f"{RIGHT}: 2 of 2" in parts[0]
    assert f"{ENOUGH}: 1 of 2" in parts[1]
    assert f"{TRUE}: 1 of 1 have to be checked" in parts[1]
    assert all("not read: 9" in part for part in parts[2:])
    assert "(experience): 0 of 1" in parts[2]
    assert "(experience): 1 of 1" in parts[3]


# T4.37
@pytest.mark.parametrize(
    ("advice", "lot", "right"),
    [
        ({"": NOT_ENOUGH}, "", True),
        ({"": BID}, "", False),
        ({"": NOT_ENOUGH}, "2", True),
        ({"1": BID, "2": NOT_ENOUGH}, "2", True),
        ({"1": NOT_ENOUGH, "2": BID}, "2", False),
        ({"Lote 1": BID, "Lote 02": NOT_ENOUGH}, "2", True),
        ({"1": NOT_ENOUGH}, "2", False),
        ({}, "", False),
    ],
)
def test_who_lacked_experience_is_helped_if_it_is_not_told_to_bid(
    advice: dict[str, str], lot: str, right: bool
) -> None:
    assert judged(_run(advice), _case("experience", lot=lot)).right is right


ISO = _line("Certificado ISO/IEC 27001:2022 en vigor")
OTHER = _line("Certificado UNE-EN ISO 9001")


# T4.37
@pytest.mark.parametrize(
    ("lines", "states", "right"),
    [
        ([OTHER, ISO], "", True),
        ([OTHER, ISO], "confirm unclear", True),
        ([OTHER, ISO], "confirm not_shown", True),
        ([OTHER, ISO], "confirm shown", False),  # it was told that it had it
        ([OTHER], "", False),  # a certificate, but not that one
        ([], "", False),
        ([ISO | {"lot": "1"}], "", False),
        ([ISO | {"lot": "Lote 2"}], "", True),
    ],
)
def test_who_lacked_something_not_public_is_helped_only_with_that_same_thing(
    lines: list[dict[str, Any]], states: str, right: bool
) -> None:
    case = _case(lot="2", warnings=("27001",))
    found = judged(_run({"": NOT_ENOUGH}, lines, states), case)
    assert (found.right, found.always) == (right, False)
    both = _case(lot="2", warnings=("27001", "9001"))
    assert judged(_run({"": BID}, lines, states), both).right is (right and OTHER in lines)


# T4.37
def test_what_the_model_said_does_not_apply_is_not_a_warning() -> None:
    run = _run({"": BID}, [ISO])
    run["companies"][COMPANY]["checks"][0]["applies"] = False
    assert not judged(run, _case(warnings=("27001",))).right


# T4.37
def test_a_warning_that_is_always_given_is_counted_apart(
    capsys: pytest.CaptureFixture[str],
) -> None:
    purpose = _case(warnings=("objeto social",))
    alone = _run({"": BID}, [ISO], always=always({"administrative": [CLAUSE]}))
    found = judged(alone, purpose)
    assert (found.right, found.always) == (True, True)
    # The merit is of the agent if it had also found it.
    own = _run({"": BID}, [_line("que su objeto social incluya el servicio")], always=always({}))
    found = judged(own, purpose)
    assert (found.right, found.always) == (True, False)
    assert not judged(alone, _case(warnings=("objeto social", "9001"))).right
    cases = [purpose, _case(warnings=("27001",)), _case(warnings=("9001",)), _case("experience")]
    business._tell({"1": alone}, cases)
    said = capsys.readouterr().out
    assert "(not public): 2 of 3" in said
    assert "always given: 1 of 3" in said
    assert "(experience): 0 of 1" in said


# T4.38
def test_every_company_is_told_what_the_law_asks_of_all() -> None:
    pages = ["ámbito de actividad", "Objeto del contrato: limpieza", CLAUSE, CLAUSE, POINTS, PLAN]
    purpose, plan = always({"administrative": pages, "technical": [CLAUSE, PLAN]})
    for line, page in ((purpose, 3), (plan, 6)):
        [place] = line["where"]
        assert (place["document"], place["page"]) == ("administrative", page)
        assert is_on_page(place["quote"], pages[page - 1])
    assert "66.1" in purpose["law"]
    assert "71.1" in plan["law"]
    assert "50" in plan["what"]
    assert "45.2" in plan["where"][0]["quote"]  # with some words around, to understand it
    # The words of the law are better than others that come before.
    assert always({"technical": ["su objeto social", CLAUSE]})[0]["where"][0]["page"] == 2
    # If the tender does not say it, the law asks for it all the same, and no page is made up.
    for documents in ({"administrative": pages[:2], "technical": [""]}, {}):
        assert always(documents) == [purpose | {"where": []}, plan | {"where": []}]


# T4.38
@pytest.mark.parametrize(
    "text",
    [
        "conforme a su objeto social puede presentarse a la licitación",
        "según resulte de sus respectivos estatutos o reglas fundacionales",
        "DENTRO DE LOS FINES, OBJETO Y AMBITO DE ACTIVIDAD",
    ],
)
def test_the_purpose_is_found_as_each_buyer_writes_it(text: str) -> None:
    purpose, plan = always({"administrative": ["", f"Antes. {text}."]})
    assert purpose["where"][0]["page"] == 2
    assert not plan["where"]


# The sentences are of real tenders of the practice.
# T4.38
@pytest.mark.parametrize(
    "text",
    [
        "relativo a la elaboración y aplicación de un\nplan de igualdad",
        "Las empresas con más de 49 trabajadores deberán disponer de Plan de Igualdad inscrito",
        "Documentación acreditativa de disponer de un plan de igualdad",
        "en el caso de estar obligado legalmente, deberá presentar el plan de igualdad entre",
        "Declaración relativa a la existencia de un Plan de Igualdad",
        "para la igualdad de mujeres y hombres, cuenta con un plan de igualdad: Sí/No",
        "6º Plan de igualdad conforme a lo dispuesto en el artículo 45",
        "no caso de 50 ou máis traballadores, ten a obrigación de contar cun plan de igualdade",
        "sus obligaciones legales de elaborar y ejecutar planes de igualdad cuando les corresponda",
    ],
)
def test_the_equality_plan_is_found_as_each_buyer_writes_it(text: str) -> None:
    purpose, plan = always({"technical": ["", f"Antes. {text}."]})
    assert plan["where"][0]["page"] == 2
    assert not purpose["where"]


# T4.38
@pytest.mark.parametrize(
    "text",
    [
        POINTS,
        "Notificación de registro e inscripción del Plan de Igualdad o Certificado EMAS",
        "Los licitadores deberán presentar su oferta. Inscripción del Plan de Igualdad o EMAS",
        "Subdirección General para la Igualdad de Trato y Diversidad Étnico Racial",
    ],
)
def test_a_plan_that_no_company_has_to_have_is_not_quoted(text: str) -> None:
    assert [line["where"] for line in always({"administrative": [text]})] == [[], []]


# T4.39
def test_the_excluded_companies_are_the_ones_of_the_decision() -> None:
    cases = read_excluded()
    assert len(cases) == len({(case.tender, case.company) for case in cases}) == 24
    assert sum(case.missing == "experience" for case in cases) == 7
    with (KEYS.parent / "tenders.csv").open() as file:
        ours = {row["tender"] for row in csv.DictReader(file)}
    # The only one that is ours was already for practice (D-078).
    assert {case.tender for case in cases} & ours == {"19357524"} <= set(practice())
    assert all(case.source and case.why for case in cases)


# T4.39
@pytest.mark.parametrize(
    "wrong",
    [
        {"company": "12345678A"},
        {"company": "X1234567A"},
        {"company": ""},
        {"missing": "price"},
        {"missing": "price", "warnings": ()},
        {"missing": "experience", "warnings": ("iso",)},
        {"missing": "not public", "warnings": ()},
    ],
)
def test_a_case_that_does_not_follow_the_rules_is_refused(wrong: dict[str, Any]) -> None:
    good: dict[str, Any] = {"tender": "1", "company": COMPANY, "why": "w", "source": "s"}
    good |= {"missing": "not public", "warnings": ("iso",)}
    assert Excluded(**good)
    with pytest.raises(ValueError, match="1: "):
        Excluded(**good | wrong)
