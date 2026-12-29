"""The answer keys are well copied, and the program that says so can be trusted."""

import copy
import json
import shutil
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pypdfium2 as pdfium
import pytest

from evaluation import keys
from evaluation.keys import KEYS, KINDS, REHEARSAL, fingerprint, problems, read_key
from tender_agents.apart import DOCUMENTS, pages_of
from tests.documents.pages import ANNOUNCEMENT

REAL = read_key(KEYS / "20876891.json")
Key = dict[str, Any]


def _pages(key: Key) -> dict[str, list[str]]:
    """The documents are not published (D-008). These have only the sentences that the key cites."""
    pages = {name: [""] * 60 for name in DOCUMENTS}
    for part in KINDS:
        for line in key[part]:
            for place in line["where"]:
                pages[place["document"]][place["page"] - 1] += f"\n{place['quote']}."
    return pages


PAGES = _pages(REAL)
# It has contradictions of the two levels.
GRADED = read_key(KEYS / "21025398.json")
CONTRADICTIONS = [n for n, one in enumerate(GRADED["risks"]) if one["kind"] == "contradiction"]


# T4.2
def test_a_real_key_has_no_problems() -> None:
    assert problems(REAL, PAGES) == []


def _set(value: object, *path: str | int) -> Callable[[Key], None]:
    def change(key: Key) -> None:
        place: Any = key
        for step in path[:-1]:
            place = place[step]
        place[path[-1]] = value

    return change


TURNOVER = ("requirements", 0)
PLACE = (*TURNOVER, "where", 0)

MISTAKES: dict[str, Callable[[Key], None]] = {
    "the next page": _set(7, *PLACE, "page"),
    "the page before the first": _set(0, *PLACE, "page"),
    "a page after the last": _set(999, *PLACE, "page"),
    "the page is not a number": _set("6", *PLACE, "page"),
    "the other document": _set("technical", *PLACE, "document"),
    "a document that does not exist": _set("annex", *PLACE, "document"),
    "a sentence that nobody wrote": _set("un importe mínimo de 50.000 €", *PLACE, "quote"),
    "a place without a sentence": lambda key: key["requirements"][0]["where"][0].pop("quote"),
    "no place": _set([], "documents", 0, "where"),
    "two figures the other way round": _set("34.200 €", *TURNOVER, "data", "amount"),
    "another number, in words": _set("cuatro", "requirements", 1, "data", "contracts"),
    "another figure in the price": _set("90", "price", 0, "data", "points"),
    "an empty datum": _set(" ", *TURNOVER, "data", "amount"),
    "no data": _set({}, *TURNOVER, "data"),
    "an empty line": _set("", *TURNOVER, "what"),
    "a kind of another list": _set("penalty", *TURNOVER, "kind"),
    "a field that does not exist": _set(6, *TURNOVER, "pagina"),
    "a field that is missing": lambda key: key["requirements"][0].pop("data"),
    "the same line twice": lambda key: key["requirements"].append(key["requirements"][0]),
    "a list that is missing": lambda key: key.pop("risks"),
    "a mistake in the last list": _set(1, "documents", -1, "where", 0, "page"),
}


# T4.2
@pytest.mark.parametrize("mistake", MISTAKES.values(), ids=MISTAKES.keys())
def test_each_mistake_is_found(mistake: Callable[[Key], None]) -> None:
    key = copy.deepcopy(REAL)
    mistake(key)
    assert problems(key, PAGES)


# T4.2
@pytest.mark.parametrize(
    ("part", "kind"),
    [
        ("requirements", "guarantee"),
        ("risks", "penalty"),
        ("risks", "deadline"),
        ("price", "price"),
        ("documents", "document"),
    ],
)
def test_a_line_that_says_nothing_without_its_data_is_found(part: str, kind: str) -> None:
    key = copy.deepcopy(REAL)
    key[part][0] |= {"kind": kind, "data": {}}
    assert problems(key, PAGES) == [f"{part} 1: it needs its data"]


# T4.2
def test_a_calculated_datum_does_not_excuse_the_others() -> None:
    key = copy.deepcopy(REAL)
    turnover = key["requirements"][0]
    turnover["data"] = {"amount": "27.000 €", "years": "5"}
    turnover["calculated"] = {"amount": "one and a half times 18.000 €"}
    assert problems(key, PAGES) == ["requirements 1: the 5 of 'years' is not in the sentences"]


# T4.2
def test_what_is_correct_and_unusual_is_accepted() -> None:
    key = copy.deepcopy(REAL)
    turnover = key["requirements"][0]
    # The same requirement for another lot, and an amount that the document does not write.
    key["requirements"].append(copy.deepcopy(turnover) | {"lot": "2"})
    turnover["data"]["amount"] = "27.000 €"
    turnover["calculated"] = {"amount": "one and a half times 18.000 €"}
    key["risks"] = []
    assert problems(key, PAGES) == []


# T4.2
def test_a_key_with_serious_and_minor_contradictions_is_accepted() -> None:
    assert {GRADED["risks"][n]["level"] for n in CONTRADICTIONS} == {"serious", "minor"}
    assert problems(GRADED, _pages(GRADED)) == []


# T4.2
@pytest.mark.parametrize("level", [None, "", "leve", "Minor"])
@pytest.mark.parametrize("number", CONTRADICTIONS)
def test_a_contradiction_without_a_good_level_is_found(number: int, level: str | None) -> None:
    key = copy.deepcopy(GRADED)
    if level is None:
        del key["risks"][number]["level"]
    else:
        key["risks"][number]["level"] = level
    (problem,) = problems(key, _pages(GRADED))
    assert problem.startswith(f"risks {number + 1}: a contradiction needs its level")


# T4.2
@pytest.mark.parametrize("part", KINDS)
def test_nothing_else_can_be_minor(part: str) -> None:
    key = copy.deepcopy(GRADED)
    line = next(line for line in key[part] if line["kind"] != "contradiction")
    line["level"] = "minor"
    (problem,) = problems(key, _pages(GRADED))
    assert problem.endswith("only a contradiction has a level")


# T4.3
def test_no_key_has_changed_since_it_was_checked() -> None:
    both = [[*folder.glob("*.json")] for folder in (KEYS, REHEARSAL)]
    now = {path.stem: fingerprint(path) for paths in both for path in paths}
    checked = json.loads(keys.CHECKED.read_text(encoding="utf-8"))
    assert [len(paths) for paths in both] == [20, 5]
    assert len(now) == 25, "a tender is in the two folders"
    assert now == checked, "run: python -m evaluation.keys FOLDER, with the PDF files at hand"


def _line(kind: str, what: str, data: dict[str, str], page: int, quote: str) -> Key:
    document = "technical" if kind == "document" else "administrative"
    place = {"document": document, "page": page, "quote": quote}
    return {"kind": kind, "what": what, "data": data, "where": [place]}


@pytest.fixture
def desk(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """A tender with the announcement of the gazette as its documents, and its key."""
    (tmp_path / "keys").mkdir()
    (tmp_path / "030").mkdir()
    shutil.copy(ANNOUNCEMENT, tmp_path / "030/pcap.pdf")
    with pdfium.PdfDocument(ANNOUNCEMENT) as document:
        document.new_page(600, 800, 0)  # so the two documents are not the same
        document.save(tmp_path / "030/ppt.pdf")
    monkeypatch.setattr(keys, "KEYS", tmp_path / "keys")
    monkeypatch.setattr(keys, "REHEARSAL", tmp_path / "rehearsal")
    monkeypatch.setattr(keys, "CHECKED", tmp_path / "checked.json")
    key = {
        "tender": "030",
        "requirements": [
            _line("economic solvency", "Value", {"amount": "847.583"}, 1, "Valor estimado: 847.583")
        ],
        "risks": [],
        "price": [_line("price", "Price", {"points": "60"}, 2, "Económico (Ponderación: 60%)")],
        "documents": [
            _line("document", "Offer", {"envelope": "A"}, 4, "Fecha de envío del anuncio")
        ],
    }
    (tmp_path / "keys/030.json").write_text(json.dumps(key), encoding="utf-8")
    return tmp_path


def _checked(desk: Path) -> dict[str, str]:
    record: dict[str, str] = json.loads((desk / "checked.json").read_text(encoding="utf-8"))
    return record


# T4.4
def test_a_key_is_approved_only_while_its_documents_say_the_same(
    desk: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    path = desk / "keys/030.json"
    good = path.read_text(encoding="utf-8")
    assert keys.main(desk, []) == 0
    assert _checked(desk) == {"030": fingerprint(path)}

    # Each line is one page away from its place. The page before the first is not the last one.
    for page, other in [(1, 2), (2, 1), (2, 3), (4, 3), (4, 0)]:
        path.write_text(good.replace(f'"page": {page}', f'"page": {other}'), encoding="utf-8")
        assert keys.main(desk, []) == 1
        assert _checked(desk) == {}  # it was approved before, and it is not any more
        assert ("technical" if page == 4 else "administrative") in capsys.readouterr().out
        path.write_text(good, encoding="utf-8")
        assert keys.main(desk, []) == 0

    path.write_text(good.replace('"tender": "030"', '"tender": "031"'), encoding="utf-8")
    assert keys.main(desk, []) == 1
    assert _checked(desk) == {}


# T4.4
def test_checking_one_key_does_not_touch_the_others(desk: Path) -> None:
    shutil.copytree(desk / "030", desk / "031")
    good = (desk / "keys/030.json").read_text(encoding="utf-8")
    (desk / "keys/031.json").write_text(good.replace('"030"', '"031"'), encoding="utf-8")
    assert keys.main(desk, []) == 0
    before = _checked(desk)
    assert before.keys() == {"030", "031"}
    (desk / "keys/031.json").write_text("{}", encoding="utf-8")
    assert keys.main(desk, ["030"]) == 0
    assert _checked(desk) == before


# T5.21
def test_a_key_of_the_rehearsal_is_checked_like_the_others(desk: Path) -> None:
    path = desk / "rehearsal/031.json"
    path.parent.mkdir()
    shutil.copytree(desk / "030", desk / "031")
    good = (desk / "keys/030.json").read_text(encoding="utf-8").replace('"030"', '"031"')
    path.write_text(good, encoding="utf-8")
    assert keys.main(desk, []) == 0
    assert _checked(desk).keys() == {"030", "031"}
    path.write_text(good.replace('"page": 4', '"page": 3'), encoding="utf-8")
    assert keys.main(desk, []) == 1
    assert _checked(desk).keys() == {"030"}


# T4.4
def test_the_documents_are_found_with_either_name(desk: Path) -> None:
    folder = desk / "030"
    before = pages_of(folder)
    (folder / "pcap.pdf").rename(folder / "administrative.pdf")
    (folder / "ppt.pdf").rename(folder / "technical.pdf")
    assert pages_of(folder) == before
    assert [len(pages) for pages in before.values()] == [3, 4]
    (folder / "technical.pdf").rename(folder / "another.pdf")
    with pytest.raises(FileNotFoundError, match=r"technical\.pdf"):
        pages_of(folder)
    # With both names nobody knows which one is the good one.
    shutil.copy(folder / "another.pdf", folder / "technical.pdf")
    shutil.copy(folder / "administrative.pdf", folder / "ppt.pdf")
    with pytest.raises(FileNotFoundError, match="2"):
        pages_of(folder)
