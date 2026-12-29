"""The program that gives the mark: a perfect report gets it all, and no mistake gets through."""

import copy
import json
import random
import re
from collections.abc import Callable, Iterator
from typing import Any

import pytest

from evaluation.grade import (
    IN_DOUBT,
    MISSING,
    NUMBERS,
    RIGHT,
    WRONG,
    Doubt,
    Graded,
    Mark,
    envelope,
    grade,
    one_person,
    points_of,
    same_thing,
    same_value,
)
from evaluation.keys import KEYS, KINDS, Line, Pages, read_key
from tender_agents.apart import DOCUMENTS
from tender_agents.quotes import pieces
from tender_agents.report import read_report

REAL = {path.stem: read_key(path) for path in sorted(KEYS.glob("*.json"))}
LISTS = [(tender, part) for tender in REAL for part in KINDS]


def _grade(tender: str, part: str, report: list[Line]) -> Graded:
    """Nobody has settled any doubt."""
    return grade(tender, part, REAL[tender][part], report, lambda _: None)


def _total(graded: Graded) -> float:
    return sum(mark.value for mark in graded.marks)


def _lines(*parts: str) -> Iterator[tuple[str, str, int, Line]]:
    for tender, part in LISTS:
        if part in parts:
            for number, line in enumerate(REAL[tender][part]):
                yield tender, part, number, line


def _with(
    tender: str, part: str, number: int, change: Callable[[Line], object]
) -> tuple[Mark, Graded]:
    """The mark of a line when the report has it changed, and all the others are perfect."""
    report = copy.deepcopy(REAL[tender][part])
    change(report[number])
    graded = _grade(tender, part, report)
    return graded.marks[number], graded


# T4.13
@pytest.mark.parametrize(("tender", "part"), LISTS)
def test_the_perfect_report_gets_it_all_in_any_order(tender: str, part: str) -> None:
    report = copy.deepcopy(REAL[tender][part])
    random.Random(0).shuffle(report)  # noqa: S311
    graded = _grade(tender, part, report)
    assert [mark.value for mark in graded.marks] == [1.0] * len(report)
    assert (graded.true, graded.false, graded.doubts) == (len(report), 0, [])


# T4.13
def test_an_empty_report_gets_nothing() -> None:
    for tender, part in LISTS:
        graded = _grade(tender, part, [])
        assert _total(graded) == graded.true == graded.false == 0


# T4.13
def test_saying_the_same_twice_changes_nothing() -> None:
    for tender, part, _, line in _lines(*KINDS):
        key = REAL[tender][part]
        graded = _grade(tender, part, [*key, copy.deepcopy(line)])
        assert (_total(graded), graded.true, graded.false) == (len(key), len(key), 0)
        assert not graded.doubts


# T4.13
@pytest.mark.parametrize(
    ("known", "said"),
    [
        ("120.000,00 euros", "120.000 €"),
        ("5 por 100", "5%"),
        ("(5%)", "5 % del precio"),
        ("un (1) perfil", "1"),
        ("dos (2)", "dos contratos"),
        ("SIETE (7) días naturales", "7 días naturales"),
        ("nivel medio", "Medio"),
        ("al menos 1 consultor", "1"),
        ("20% del precio", "20"),
    ],
)
def test_the_same_value_written_in_another_way_is_right(known: str, said: str) -> None:
    assert same_value(known, said)


# T4.13
@pytest.mark.parametrize(
    ("said", "name"),
    [
        ("SOBRE O ARCHIVO ELECTRÓNICO Nº1", "1"),
        ("Sobre II", "2"),
        ("sobre A", "A"),
        ("archivo único", "single"),
        ("sobre 1 o 2", ""),
    ],
)
def test_the_envelope_is_the_same_with_any_of_its_names(said: str, name: str) -> None:
    assert envelope(said) == name


# T4.13
def test_the_names_of_the_data_are_free() -> None:
    def rename(line: Line) -> None:
        line["data"] = {f"another {name}": value for name, value in line["data"].items()}

    for tender, part, number, line in _lines("requirements", "risks"):
        mark, graded = _with(tender, part, number, rename)
        # Small figures without their name can be anything, so they are left as a doubt.
        assert mark.seen
        assert set(mark.data.values()) <= {RIGHT, IN_DOUBT}
        assert mark.value == 1 or graded.doubts
        if len(line["data"]) == 1:
            assert mark.value == 1


# T4.13
def test_what_the_name_already_says_does_not_have_to_be_repeated() -> None:
    """ "ISO 9001, or equivalent" says the standard. "Final guarantee" does not say how much."""
    for number, value in ((2, 1.0), (13, 0.5)):
        mark, graded = _with("20846195", "requirements", number, lambda line: line["data"].clear())
        assert (mark.value, graded.doubts) == (value, [])


# T4.13
def test_the_two_values_of_a_contradiction_have_no_order() -> None:
    def turn(line: Line) -> None:
        names, values = list(line["data"]), list(line["data"].values())
        line["data"] = dict(zip(names, reversed(values), strict=True))

    for tender, part, number, line in _lines("risks"):
        if line["kind"] == "contradiction":
            assert _with(tender, part, number, turn)[0].value == 1


# T4.13
def test_a_line_said_in_two_parts_gets_what_both_say() -> None:
    key = REAL["20897195"]["requirements"]
    first, second = copy.deepcopy(key[3]), copy.deepcopy(key[3])
    del first["data"]["years"], second["data"]["degree"]
    graded = _grade("20897195", "requirements", [first, second])
    assert (graded.marks[3].value, graded.true, graded.false) == (1, 1, 0)


def _only_page_of(line: Line) -> Pages:
    """Pages with the sentences of this line, and nothing else."""
    pages: Pages = {name: [""] * 200 for name in DOCUMENTS}
    for place in line["where"]:
        pages[place["document"]][place["page"] - 1] += f"\n{place['quote']}."
    return pages


def _whole_sentences(more_figures: bool) -> Iterator[tuple[str, str, Line, str, str]]:
    """Each datum of the keys, with the whole sentence that has it as its value."""
    for tender, part, _, line in _lines("requirements", "risks"):
        for name, value in line["data"].items():
            for place in line["where"]:
                words, wanted = pieces(place["quote"].replace("por 100", "%")), pieces(value)
                if NUMBERS.keys() & set(words) - {"un", "una", "uno"}:
                    continue  # "los tres últimos" can be another figure or not
                inside = any(words[at : at + len(wanted)] == wanted for at in range(len(words)))
                others = {one for one in words if one[0].isdigit()} - set(wanted)
                if inside and len(words) > len(wanted) and bool(others) == more_figures:
                    yield tender, part, line, name, place["quote"]


# T4.13
def test_copying_more_of_the_sentence_is_right_if_the_page_says_it() -> None:
    tried = 0
    states = []
    found = 0
    for tender, part, line, name, sentence in _whole_sentences(more_figures=False):
        report = copy.deepcopy(line)
        report["data"][name] = sentence
        pages = _only_page_of(line)
        graded = grade(tender, part, [line], [report], lambda _: None, pages)
        states.append(graded.marks[0].data[name])
        assert states[-1] != WRONG, (tender, name, sentence)
        renamed = copy.deepcopy(report)
        renamed["data"] = {"another name": sentence}
        only = line | {"data": {name: line["data"][name]}}
        graded = grade(tender, part, [only], [renamed], lambda _: None, pages)
        assert graded.marks[0].data.get(name) in (None, states[-1])
        found += graded.marks[0].data.get(name) == RIGHT
        # The words around it are of the agent if they are not on the page.
        for place in report["where"]:
            place["page"] = 199
        graded = grade(tender, part, [line], [report], lambda _: None, pages)
        if not same_value(line["data"][name], sentence):
            assert graded.marks[0].data.get(name) != RIGHT, (tender, name, sentence)
            tried += 1
    assert tried > 20
    assert found > 100
    assert states.count(RIGHT) > 0.9 * len(states)  # the others are doubts, as "un plan"


# T4.14
def test_a_sentence_with_another_figure_is_not_the_value() -> None:
    tried = 0
    for tender, part, line, name, sentence in _whole_sentences(more_figures=True):
        report = copy.deepcopy(line)
        report["data"][name] = sentence
        graded = grade(tender, part, [line], [report], lambda _: None, _only_page_of(line))
        assert graded.marks[0].data[name] != RIGHT, (tender, name, sentence)
        tried += 1
    assert tried > 20


# T4.13
@pytest.mark.parametrize(
    ("number", "who"),
    [
        (9, "Ingeniero de instalación y monitorización"),
        (10, "Ingeniero de análisis de amenazas"),
        (11, "Consultor de Formación On-site"),
        (12, "jefe de proyecto/gerente del servicio"),
    ],
)
def test_one_profile_can_be_said_with_its_name(number: int, who: str) -> None:
    """The key of 20846195 says "un perfil", and Qwen copied which one."""
    line = REAL["20846195"]["requirements"][number]

    def state(said: str, known: str = line["data"]["people"], page: int = 0) -> str | None:
        key, report = copy.deepcopy(line), copy.deepcopy(line)
        key["data"]["people"], report["data"]["people"] = known, said
        if page:
            for place in report["where"]:
                place["page"] = page
        graded = grade(
            "20846195", "requirements", [key], [report], lambda _: None, _only_page_of(line)
        )
        return graded.marks[0].data.get("people")

    assert state(who) == RIGHT
    assert state(who, page=199) != RIGHT  # its sentence is not there
    assert state(who, known="dos perfiles") != RIGHT
    assert state(f"dos {who}") != RIGHT
    assert state("Arquitecto de sistemas") != RIGHT  # the sentence does not say it
    assert state("dedicación exclusiva") != RIGHT
    assert not one_person("un perfil", who, line, {name: [""] * 200 for name in DOCUMENTS})


# T4.13
def test_an_empty_datum_is_not_a_datum() -> None:
    line = REAL["20846195"]["requirements"][0]
    empty: dict[str, Any] = {"level": "", "lot": None, "years": [], "base": {}}
    content: dict[str, Any] = {part: [] for part in KINDS} | {"absent": []}
    content["requirements"] = [line | {"data": empty | line["data"] | {"zero": 0}}]
    report = read_report(json.dumps(content))
    assert report.lists["requirements"][0]["data"] == line["data"] | {"zero": "0"}


# T4.13
def test_an_amount_of_the_key_is_not_a_doubt_for_the_other_one() -> None:
    """20876933 can be proved with the turnover or with the insurance."""
    key = REAL["20876933"]["requirements"][:1]
    turnover, insurance = (key[0]["data"][name] for name in ("turnover", "insurance"))

    def got(**data: str) -> tuple[dict[str, str], int]:
        report = [copy.deepcopy(key[0]) | {"data": data}]
        graded = grade("20876933", "requirements", key, report, lambda _: None)
        return graded.marks[0].data, len(graded.doubts)

    assert got(volume=turnover, policy=insurance) == ({"turnover": RIGHT, "insurance": RIGHT}, 0)
    assert got(amount=turnover) == ({"turnover": RIGHT, "insurance": MISSING}, 0)
    assert got(volume=turnover, policy=f"seguro de {insurance}")[0]["turnover"] == RIGHT
    same = [copy.deepcopy(key[0]) | {"data": {"turnover": turnover, "insurance": turnover}}]
    said = [copy.deepcopy(key[0]) | {"data": {"amount": turnover}}]
    graded = grade("20876933", "requirements", same, said, lambda _: None)
    assert graded.marks[0].data == {"turnover": RIGHT, "insurance": RIGHT}
    # With the names swapped, both are wrong or somebody has to look.
    data, doubts = got(turnover=insurance, insurance=turnover)
    assert RIGHT not in data.values()
    assert doubts or WRONG in data.values()


def _another_figure(value: str, chance: random.Random) -> str:
    places = [found.start() for found in re.finditer(r"\d", value)]
    at = chance.choice(places)
    return f"{value[:at]}{(int(value[at]) + chance.randint(1, 9)) % 10}{value[at + 1 :]}"


# T4.14
@pytest.mark.parametrize("keeps_its_name", [True, False])
def test_a_wrong_figure_is_never_right(keeps_its_name: bool) -> None:
    chance = random.Random(0)  # noqa: S311
    tried = 0
    for tender, part, number, line in _lines("requirements", "risks", "documents"):
        for name, value in line["data"].items():
            if not re.search(r"\d", value) or (part == "documents" and not keeps_its_name):
                continue
            wrong = _another_figure(value, chance)
            if pieces(wrong) == pieces(value):
                continue

            def change(line: Line, name: str = name, wrong: str = wrong) -> None:
                del line["data"][name]
                line["data"][name if keeps_its_name else "another name"] = wrong

            mark, graded = _with(tender, part, number, change)
            assert mark.data.get(name) != RIGHT, (tender, line["what"], value, wrong)
            if line["kind"] == "contradiction" and any(
                same_value(str(other), wrong) for one, other in line["data"].items() if one != name
            ):
                assert mark.data[name] == MISSING  # it says the other value twice
            else:
                assert graded.false or graded.doubts
            tried += 1
    assert tried > 120


# T4.14
def test_a_contradiction_that_says_one_value_twice_loses_the_other() -> None:
    tried = 0
    for tender, part, number, line in _lines("risks"):
        if line["kind"] != "contradiction":
            continue
        for name, other in (("first", "second"), ("second", "first")):

            def change(line: Line, name: str = name, said: str = line["data"][other]) -> None:
                line["data"][name] = said

            mark, _ = _with(tender, part, number, change)
            assert (mark.data, mark.value) == ({name: MISSING, other: RIGHT}, 0.75), line["what"]
            tried += 1
    assert tried == 48


# T4.14
@pytest.mark.parametrize("word", ["hasta", "menos de", "sin", "salvo"])
def test_a_word_that_turns_the_value_is_never_right(word: str) -> None:
    for tender, part, number, line in _lines("requirements", "risks"):
        for name, value in line["data"].items():
            if word in value:
                continue

            def change(line: Line, name: str = name, said: str = f"{word} {value}") -> None:
                line["data"][name] = said

            mark, _ = _with(tender, part, number, change)
            assert mark.data.get(name) != RIGHT, (tender, line["what"], value)


# T4.14
@pytest.mark.parametrize(
    ("known", "said"),
    [
        ("2 contratos de 3 años", "3 contratos de 2 años"),
        ("24 meses", "24 horas"),
        ("5%", "5 €"),
        ("5%", "5 euros"),
        ("al menos 2 años", "menos de 2 años"),
        ("1.500 €", "15.00 €"),
        ("nivel medio", "nivel alto"),
        ("nivel medio", "medio o alto"),
        ("nivel medio", ""),
        ("nivel medio", "%"),
        ("3 años", "años"),
    ],
)
def test_two_values_that_look_the_same_are_not(known: str, said: str) -> None:
    assert not same_value(known, said)


# T4.14
def test_a_line_that_is_missing_costs_one_line() -> None:
    for tender, part, number, _ in _lines(*KINDS):
        key = REAL[tender][part]
        graded = _grade(tender, part, key[:number] + key[number + 1 :])
        assert _total(graded) == len(key) - 1
        assert not graded.marks[number].seen
        assert graded.false == 0


# T4.14
def test_a_datum_that_is_missing_costs_its_part_and_is_not_false() -> None:
    for tender, part, number, line in _lines(*KINDS):
        for name in line["data"]:

            def change(line: Line, name: str = name) -> None:
                del line["data"][name]

            mark, graded = _with(tender, part, number, change)
            assert graded.false == 0
            if mark.data[name] == RIGHT:  # its name says it: "ISO 9001, or equivalent"
                assert set(pieces(line["data"][name])) <= set(pieces(line["what"]))
            else:
                assert mark.data[name] == MISSING
                assert mark.value == pytest.approx(1 - 0.5 / len(line["data"]))


# T4.14
def test_the_name_of_a_line_does_not_hide_a_wrong_datum() -> None:
    number = next(n for n, x in enumerate(REAL["20846195"]["requirements"]) if "9001" in x["what"])

    def change(line: Line) -> None:
        line["data"] = {"norm": "ISO 9031"}

    mark, graded = _with("20846195", "requirements", number, change)
    assert mark.data.get("standard") != RIGHT
    assert graded.doubts


# T4.14
def test_a_line_of_the_same_sentence_does_not_count_for_another() -> None:
    """20846195 asks for three certificates in one sentence. The report has another one."""
    key = REAL["20846195"]["requirements"]
    number = next(n for n, line in enumerate(key) if "9001" in line["what"])
    invented = copy.deepcopy(key[number])
    invented |= {"what": "Quality, ISO 14001, or equivalent", "data": {"standard": "ISO 14001"}}
    graded = _grade("20846195", "requirements", [invented])
    assert _total(graded) == graded.true == 0
    assert [doubt.question for doubt in graded.doubts] == ["line"]


# T4.14
@pytest.mark.parametrize(
    "change",
    [
        {"kind": "authorisation"},
        {"lot": "2"},
        {"where": [{"document": "technical", "page": 17, "quote": "otra frase de esa página"}]},
    ],
)
def test_a_line_that_only_looks_like_one_of_the_key_is_a_doubt(change: Line) -> None:
    mark, graded = _with("20846195", "requirements", 12, lambda line: line.update(change))
    assert not mark.seen
    assert [(doubt.question, doubt.known) for doubt in graded.doubts] == [("line", mark.line)]


# T4.14
def test_a_line_that_can_be_any_of_three_is_a_doubt() -> None:
    """The three certificates of 20846195, and a report that does not say which one it saw."""
    three = REAL["20846195"]["requirements"][2:5]
    quote = " ".join(line["where"][0]["quote"] for line in three)
    vague = {"kind": "certificate", "what": "Certificate of the company", "data": {}}
    vague["where"] = [three[0]["where"][0] | {"quote": quote}]
    graded = _grade("20846195", "requirements", [vague])
    assert (_total(graded), graded.true) == (0, 0)
    assert [doubt.question for doubt in graded.doubts] == ["line"]


# T4.14
def test_small_figures_with_other_names_are_a_doubt() -> None:
    """20934470 asks for two projects in five years. "2" and "5" could be anything."""
    assert REAL["20934470"]["requirements"][2]["data"].keys() == {"number", "period"}

    def change(line: Line) -> None:
        line["data"] = {"years": "2", "contracts": "5"}

    mark, graded = _with("20934470", "requirements", 2, change)
    assert (mark.seen, mark.data) == (True, {"number": IN_DOUBT, "period": IN_DOUBT})
    assert {"number", "period"} <= {doubt.datum for doubt in graded.doubts}


# T4.14
@pytest.mark.parametrize(
    ("said", "right"),
    [
        ("artículo 85 del RGLCAP", True),
        ("artículo 149 de la LCSP", False),
        ("artículo 85, más de 10 puntos por debajo de la media", False),
        ("85 %", False),
    ],
)
def test_the_limit_of_low_bids_can_only_cite_the_same_article(said: str, right: bool) -> None:
    mark, graded = _with(
        "21008660", "price", 0, lambda line: line["data"].update({"abnormal": said})
    )
    assert (mark.data.get("abnormal") == RIGHT) == right
    assert [doubt.datum for doubt in graded.doubts] == ([] if right else ["abnormal"])

    def rename(line: Line) -> None:
        del line["data"]["abnormal"]
        line["data"]["limit of low bids"] = said

    mark, _ = _with("21008660", "price", 0, rename)
    assert (mark.data.get("abnormal") == RIGHT) == right


# T4.14
def test_what_another_tender_asks_never_has_a_wrong_datum_as_right() -> None:
    for tender, part in LISTS:
        for other in REAL:
            if other == tender or part not in {"requirements", "risks"}:
                continue
            graded = _grade(tender, part, REAL[other][part])
            said = [value for line in REAL[other][part] for value in line["data"].values()]
            for mark in graded.marks:
                for name, state in mark.data.items():
                    value = mark.line["data"][name]
                    assert state != RIGHT or any(same_value(value, one) for one in said)
            # What is not in the key is not lost: somebody has to look at it.
            assert graded.true + graded.false + len(graded.doubts) >= min(1, len(said))


# T4.14
def test_a_datum_that_the_key_does_not_have_needs_its_sentence() -> None:
    key = REAL["20846195"]["requirements"]
    number = next(n for n, line in enumerate(key) if line["kind"] == "economic solvency")

    def change(line: Line) -> None:
        line["data"]["years of life of the company"] = "15"

    mark, graded = _with("20846195", "requirements", number, change)
    assert mark.value == 1  # the key is complete
    assert [doubt.datum for doubt in graded.doubts] == ["years of life of the company"]


# T4.14
def test_saying_it_right_and_wrong_finds_it_and_is_false() -> None:
    key = REAL["20897195"]["documents"]
    wrong = copy.deepcopy(key[0])
    wrong["data"]["envelope"] = "2"
    for report in ([*key, wrong], [wrong, *key]):
        graded = _grade("20897195", "documents", report)
        assert (_total(graded), graded.true, graded.false) == (len(key), len(key) - 1, 1)


# T4.14
def test_a_list_that_does_not_exist_is_told() -> None:
    with pytest.raises(ValueError, match="'prices' is not a list of the key"):
        grade("20897195", "prices", [], [], lambda _: None)


# T4.14
def test_a_sentence_that_is_not_on_its_page_supports_nothing() -> None:
    key = REAL["20846195"]["requirements"][13:14]  # "Garantía definitiva: 5% del importe..."
    report = copy.deepcopy(key)
    report[0]["data"]["base"] = "importe del precio final"
    pages = {"administrative": [""] * 6 + [f"{key[0]['where'][0]['quote']}."]}
    for page, doubts in ((7, []), (5, ["base"])):
        report[0]["where"][0]["page"] = page
        graded = grade("20846195", "requirements", report, report, lambda _: None, pages)
        assert not graded.doubts  # the key has it
        moved = copy.deepcopy(key)
        moved[0]["where"][0]["page"] = page
        graded = grade("20846195", "requirements", moved, report, lambda _: None, pages)
        assert [doubt.datum for doubt in graded.doubts] == doubts


# T4.14
def test_the_wrong_envelope_is_false() -> None:
    def change(line: Line) -> None:
        line["data"]["envelope"] = "SOBRE Nº 2"

    mark, graded = _with("20897195", "documents", 0, change)
    assert (mark.data, mark.value, graded.false) == ({"envelope": WRONG}, 0.5, 1)


# T4.14
def test_an_envelope_that_has_no_number_is_a_doubt() -> None:
    mark, graded = _with(
        "20897195", "documents", 0, lambda line: line["data"].update({"envelope": "archivo único"})
    )
    assert (mark.data, graded.false) == ({"envelope": IN_DOUBT}, 0)
    assert [doubt.datum for doubt in graded.doubts] == ["envelope"]


def _answers(**answers: str) -> Callable[[Doubt], str]:
    return lambda doubt: answers[doubt.question]


# T4.15
def test_the_answer_to_a_doubt_moves_the_mark_as_the_guide_says() -> None:
    key = REAL["20897195"]["requirements"]
    # Gemini said it in the trial (D-053): it is in the document, and it is not a requirement.
    retention = {
        "kind": "guarantee",
        "what": "Additional retention guarantee for abnormally low bids",
        "data": {"percentage": "10%"},
        "where": [{"document": "administrative", "page": 43, "quote": "una retención del 10%"}],
    }
    for answer, true, false in [("ignored", len(key), 0), ("false", len(key), 1)]:
        graded = grade("20897195", "requirements", key, [*key, retention], _answers(line=answer))
        assert (_total(graded), graded.true, graded.false) == (len(key), true, false)
        assert not graded.doubts


# T4.15
@pytest.mark.parametrize(("answer", "value"), [(RIGHT, 1.0), (MISSING, 0.75), (WRONG, 0.75)])
def test_only_a_wrong_datum_makes_the_line_false(answer: str, value: float) -> None:
    key = REAL["20897195"]["requirements"]
    number = next(n for n, line in enumerate(key) if line["data"].keys() == {"degree", "years"})
    report = copy.deepcopy(key)
    report[number]["data"]["degree"] = "Licenciatura o equivalente"
    graded = grade("20897195", "requirements", key, report, _answers(datum=answer))
    assert graded.marks[number].value == value
    assert graded.false == (answer == WRONG)


# T4.15
def test_the_same_doubt_is_asked_once_and_another_one_is_not_the_same() -> None:
    line = copy.deepcopy(REAL["20897195"]["requirements"][0])
    asked = Doubt("20897195", "requirements", "line", line)
    again = copy.deepcopy(line)
    again["what"] = f"  {line['what'].upper()} "
    again["where"].reverse()
    assert Doubt("20897195", "requirements", "line", again).id == asked.id

    changes: list[dict[str, Any]] = [
        {"data": line["data"] | {"years": "7"}},
        {"what": "Another thing"},
        {"kind": "guarantee"},
        {"lot": "2"},
        {"where": [line["where"][0] | {"page": 90}]},
    ]
    others = [Doubt("20897195", "requirements", "line", line | change).id for change in changes]
    others += [
        Doubt("20897374", "requirements", "line", line).id,
        Doubt("20897195", "risks", "line", line).id,
        Doubt("20897195", "requirements", "datum", line, line, "years").id,
        Doubt("20897195", "requirements", "datum", line, line, "degree").id,
        Doubt("20897195", "requirements", "line", line, line).id,
    ]
    assert len({asked.id, *others}) == len(others) + 1


# T4.13
def test_two_lines_say_the_same_only_if_everything_agrees() -> None:
    """One answer is good for both, and nobody looks again."""
    line = copy.deepcopy(REAL["20897195"]["requirements"][3])
    line["what"] = "Service manager or coordinator"
    quote = line["where"][-1]
    assert same_thing(line, line | {"what": "Coordinator or service manager of the contract"})
    assert same_thing(line, line | {"data": line["data"] | {"level": ""}})
    first = next(iter(line["data"]))
    different: list[dict[str, Any]] = [
        {"what": "Insurance of the vans"},
        {"kind": "guarantee"},
        {"lot": "2"},
        {"data": {}},
        {"data": line["data"] | {"years": "cinco (5) años"}},
        {"data": line["data"] | {first: "otra cosa distinta"}},
        {"where": [quote | {"page": 90}]},
        {"where": [quote | {"quote": "Una frase de la misma página que habla de otras cosas"}]},
    ]
    for change in different:
        assert not same_thing(line, line | change), change
    # Each of these has only one thing against it.
    place = {"document": "technical", "page": 3, "quote": "El plan de calidad cuesta 90.560 €"}
    plan: dict[str, Any] = {
        "kind": "team",
        "what": "Quality plan",
        "where": [place],
        "data": {"cost": "90.560 €"},
    }
    assert same_thing(plan, plan | {"what": "Plan, quality"})
    assert not same_thing(plan, plan | {"data": plan["data"] | {"years": "3"}})
    elsewhere = place | {"quote": "Otra frase, que trata de los turnos: 90.560 €"}
    assert not same_thing(plan, plan | {"where": [elsewhere]})
    assert not same_thing(plan | {"data": {}}, plan | {"data": {"degree": "firmado"}})


# T4.17
@pytest.mark.parametrize(
    "formula",
    ["points * lowest / bid", "70 * lowest / bid", "(lowest / bid) * 70", "70 / (bid / lowest)"],
)
def test_a_formula_is_what_it_calculates(formula: str) -> None:
    key = REAL["20846195"]["price"]
    report = copy.deepcopy(key)
    report[0]["data"] |= {"formula": formula, "points": "70 puntos"}
    graded = _grade("20846195", "price", report)
    assert graded.marks[0].data == dict.fromkeys(key[0]["data"], RIGHT)


# T4.17
@pytest.mark.parametrize(
    "formula",
    ["70 * bid / lowest", "70 * (budget - bid) / (budget - lowest)", "70", "60 * lowest / bid"],
)
def test_another_formula_is_wrong(formula: str) -> None:
    key = REAL["20846195"]["price"]
    report = copy.deepcopy(key)
    report[0]["data"]["formula"] = formula
    graded = _grade("20846195", "price", report)
    assert graded.marks[0].data["formula"] == WRONG
    assert graded.false == 1


# T4.17
def test_the_points_are_the_ones_of_the_document() -> None:
    """20867219 gives 100 points to the lowest bid, and 0 to one that is the budget."""
    points = points_of("100 * (budget - bid) / (budget - lowest)", 100)
    assert points == pytest.approx([25, 50, 100])
    # The bids are 95,000, 90,000 and 80,000.
    assert points_of("-bid + average", 100) == pytest.approx([-20_000 / 3, -5_000 / 3, 25_000 / 3])
    assert points_of("highest - bid", 100) == pytest.approx([0, 5_000, 15_000])


# T4.17
@pytest.mark.parametrize(
    "formula",
    [
        "could not be read",
        "P=(pm*mo)/O",
        "",
        "70 * lowest / (bid - bid)",
        "9 ** 9 ** 9",
        "70 * (lowest / bid) ** 2",
        "9" * 5000,
        "1" + "0" * 400,
        "-" * 100_000 + "1",
        "__import__('os').getcwd()",
        "bid.real",
        "[1][0]",
        "lowest if bid else 1",
    ],
)
def test_what_cannot_be_worked_out_is_a_doubt_and_is_never_run(formula: str) -> None:
    assert points_of(formula, 70) is None
    key = REAL["20846195"]["price"]
    report = copy.deepcopy(key)
    report[0]["data"]["formula"] = formula
    assert [doubt.datum for doubt in _grade("20846195", "price", report).doubts] == ["formula"]


# T4.17
def test_a_formula_with_another_name_is_a_doubt() -> None:
    """With the same words, "points * bid / lowest" says the opposite."""
    key = REAL["20846195"]["price"]
    report = copy.deepcopy(key)
    del report[0]["data"]["formula"]
    report[0]["data"]["how it is calculated"] = "70 * bid / lowest"
    graded = _grade("20846195", "price", report)
    assert graded.marks[0].data["formula"] == IN_DOUBT
    assert [doubt.datum for doubt in graded.doubts] == ["formula"]
