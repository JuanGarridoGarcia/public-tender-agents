"""The paid readers get what they need, are checked, and never cost more than what was allowed."""

import json
import re
import shutil
from collections.abc import Callable, Iterator
from pathlib import Path
from typing import Any

import pypdfium2 as pdfium
import pytest

from evaluation import readers
from evaluation.keys import KEYS, KINDS
from tender_agents.settings import read_settings
from tests.client.imitation import Imitation, running
from tests.documents.pages import ANNOUNCEMENT

TENDER = "20845616"  # a real one, that the guide uses as an example. Its documents here are others
VALUE = {
    "kind": "economic solvency",
    "what": "Value that only the key knows",
    "data": {"amount": "847.583"},
    "where": [{"document": "administrative", "page": 1, "quote": "Valor estimado: 847.583"}],
}
PRICE = {
    "kind": "price",
    "what": "Price",
    "data": {"points": "60"},
    "where": [
        {"document": "administrative", "page": 2, "quote": "Económico (Ponderación: 60%)"},
    ],
}
SENT = {
    "kind": "registration",
    "what": "Day it was sent",
    "data": {"day": "11 de diciembre"},
    "where": [
        {
            "document": "technical",
            "page": 4,
            "quote": "Fecha de envío del anuncio: 11 de diciembre de 2026",
        }
    ],
}
INVENTED = {
    "kind": "certificate",
    "what": "Invented",
    "data": {},
    "where": [{"document": "administrative", "page": 1, "quote": "certificado que nadie pide"}],
}
Run = Callable[..., int]


def _said(provider: str, pages: list[int] | None = None, **lists: list[Any]) -> dict[str, Any]:
    content = {part: lists.get(part, []) for part in KINDS}
    if pages is not None:
        content["pages"] = [{"page": page, "about": "algo"} for page in pages]
    text = f"```json\n{json.dumps(content, ensure_ascii=False)}\n```"
    return {"provider": provider, "choices.0.message.content": text}


def gemini(**lists: list[Any]) -> dict[str, Any]:
    return _said("Google AI Studio", **lists)


def mistral(pages: list[int], **lists: list[Any]) -> dict[str, Any]:
    return _said("Mistral", pages, **lists)


def good_plan() -> list[Any]:
    """One call for the whole tender, and one for each document, which are of 3 and 4 pages."""
    return [
        gemini(requirements=[VALUE], price=[PRICE]),
        mistral([1, 2, 3]),
        mistral([1, 2, 3, 4], requirements=[SENT]),
    ]


@pytest.fixture
def openrouter(monkeypatch: pytest.MonkeyPatch) -> Iterator[Imitation]:
    monkeypatch.setenv("OPENROUTER_API_KEY", "sk-or-v1-made-up-key-of-the-tests")
    with running() as imitation:
        yield imitation


@pytest.fixture
def run(openrouter: Imitation, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Run:
    (tmp_path / "keys").mkdir()
    (tmp_path / TENDER).mkdir()
    shutil.copy(ANNOUNCEMENT, tmp_path / TENDER / "pcap.pdf")
    with pdfium.PdfDocument(ANNOUNCEMENT) as document:
        document.new_page(600, 800, 0)  # so the two documents are not the same
        document.save(tmp_path / TENDER / "ppt.pdf")
    key = {"tender": TENDER, "requirements": [VALUE], "risks": [], "price": [PRICE]}
    text = json.dumps({**key, "documents": []}, ensure_ascii=False)
    (tmp_path / f"keys/{TENDER}.json").write_text(text, encoding="utf-8")
    monkeypatch.setattr(readers, "KEYS", tmp_path / "keys")

    def start(*more: str, limit: float = 2.5) -> int:
        where = ["--work", str(tmp_path / "work"), "--address", openrouter.address]
        return readers.main([str(tmp_path), TENDER, *where, "--limit", str(limit), *more])

    return start


def _result(tmp_path: Path) -> dict[str, Any]:
    text = (tmp_path / f"work/{TENDER}.json").read_text(encoding="utf-8")
    result: dict[str, Any] = json.loads(text)
    return result


# T4.10
def test_the_whole_way_with_two_readers(openrouter: Imitation, run: Run, tmp_path: Path) -> None:
    wrong_figure = VALUE | {"data": {"amount": "999.999"}}
    openrouter.plan = [
        gemini(requirements=[wrong_figure, INVENTED, "rubbish", {"kind": 3}], price=[PRICE]),
        mistral([1, 3]),
        mistral([1, 2, 3, 4], requirements=[SENT, INVENTED]),
    ]
    assert run("--spend") == 0
    result = _result(tmp_path)
    whole, more = result["gemini"], result["mistral"]

    assert whole["lists"]["price"]["agreed"] == 1
    [doubt] = whole["lists"]["requirements"]["different"]
    assert (doubt["known"]["data"], doubt["reader"]["data"]) == (
        {"amount": "847.583"},
        {"amount": "999.999"},
    )
    assert "999.999" in whole["faults"][0]["why"][0]
    assert [one["line"] for one in whole["refused"]] == [INVENTED, "rubbish", {"kind": 3}]
    [found] = more["lists"]["requirements"]["only_reader"]
    assert found == SENT
    assert [one["line"] for one in more["refused"]] == [INVENTED]
    assert more["pages_without_answer"] == ["administrative 2"]
    assert whole["cost"] + more["cost"] == pytest.approx(openrouter.bill, abs=1e-5)


# T4.10
@pytest.mark.parametrize("size", [2, 3, 20])
def test_each_reader_gets_every_page_once_and_in_its_place(
    size: int, openrouter: Imitation, run: Run, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(readers, "PAGES_AT_A_TIME", size)
    documents = {"administrative": 3, "technical": 4}
    groups = [
        [(name, page) for page in range(1, last + 1)][start : start + size]
        for name, last in documents.items()
        for start in range(0, last, size)
    ]
    asked = [mistral([page for _, page in group]) for group in groups]
    openrouter.plan = [gemini(requirements=[VALUE], price=[PRICE]), *asked]
    assert run("--spend") == 0
    first, *others = [question["messages"][1]["content"] for question in openrouter.questions]

    def pages(text: str) -> list[tuple[str, int]]:
        marks = re.findall(r"^\[(\w+) document, page (\d+)\]$", text, flags=re.MULTILINE)
        return [(name, int(number)) for name, number in marks]

    assert pages(first) == [page for group in groups for page in group]
    assert [pages(text) for text in others] == groups
    for text in (first, next(one for one in others if ("administrative", 2) in pages(one))):
        after = text.split("[administrative document, page 2]")[1].split("[")[0]
        assert "Ponderación: 60%" in after


# T4.10
def test_the_second_reader_gets_both_lists_without_repeating(
    openrouter: Imitation, run: Run
) -> None:
    openrouter.plan = [
        gemini(requirements=[VALUE, SENT]),
        mistral([1, 2, 3]),
        mistral([1, 2, 3, 4]),
    ]
    assert run("--spend") == 0
    for question in openrouter.questions[1:]:
        listed = question["messages"][0]["content"].split("# The list")[1]
        assert [listed.count(str(line["what"])) for line in (VALUE, SENT, PRICE)] == [1, 1, 1]


# T4.11
def test_nothing_is_paid_without_the_order(openrouter: Imitation, run: Run) -> None:
    assert run() == 0
    assert openrouter.questions == []
    with pytest.raises(SystemExit):  # the limit has to be written every time
        readers.main(["folder", TENDER, "--work", "work", "--spend"])


# T4.11
def test_an_answer_is_never_paid_twice(openrouter: Imitation, run: Run, tmp_path: Path) -> None:
    # The provider fails twice in the second document, and the program stops there.
    openrouter.plan = [*good_plan()[:2], 500, 500]
    assert run("--spend") == 1
    assert not (tmp_path / f"work/{TENDER}.json").exists()
    openrouter.plan = good_plan()[2:]
    assert run("--spend") == 0
    paid = openrouter.bill
    assert len(openrouter.questions) == 5  # only the one that was missing is asked again
    before = _result(tmp_path)
    assert run("--spend") == 0
    assert (openrouter.bill, len(openrouter.questions)) == (paid, 5)
    assert _result(tmp_path) == before


# T4.11
def test_the_limit_is_for_all_the_runs_together(
    openrouter: Imitation, run: Run, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    limit = 0.30  # the longest answer of Gemini can cost 0.225 $, besides what it reads
    for number in range(8):
        openrouter.plan = good_plan()
        run("--spend", limit=limit)
        # As if the instructions had changed: everything has to be asked again.
        shutil.rmtree(tmp_path / "work/answers", ignore_errors=True)
        assert openrouter.bill <= limit, number
    assert run("--spend", limit=limit) == 1
    assert "the round" in capsys.readouterr().out


# T4.11
@pytest.mark.parametrize(
    "answer",
    [
        gemini() | {"choices.0.message.content": "Lo siento, no puedo."},
        gemini() | {"choices.0.message.content": '{"requirements": 3}'},
        gemini(requirements=[VALUE]) | {"choices.0.finish_reason": "length"},
        gemini(requirements=[INVENTED], price=[PRICE]),
    ],
    ids=["no list", "another shape", "cut", "nothing that can be used"],
)
def test_a_useless_answer_stops_before_paying_the_next_one(
    openrouter: Imitation, run: Run, answer: dict[str, Any]
) -> None:
    openrouter.plan = [answer]
    assert run("--spend") == 1
    assert run("--spend") == 1
    assert len(openrouter.questions) == 1


# T4.11
@pytest.mark.parametrize("name", ["gemini", "mistral"])
def test_each_reader_has_its_brakes(name: str, openrouter: Imitation, run: Run) -> None:
    settings = read_settings(readers.CONFIGURATION / f"{name}.toml")
    assert 0 < settings.report_limit <= 1
    openrouter.plan = good_plan()
    assert run("--spend") == 0
    questions = [q for q in openrouter.questions if q["model"] == settings.model]
    route = settings.routes[0]
    assert questions
    for question in questions:
        assert question["max_tokens"] == settings.max_output_tokens
        assert question["provider"]["only"] == [route.endpoint]
        assert question["provider"]["max_price"] == {
            "prompt": route.input,
            "completion": route.output,
        }


# T4.12
def test_the_first_reader_does_not_see_the_key(openrouter: Imitation, run: Run) -> None:
    openrouter.plan = good_plan()
    assert run("--spend") == 0
    first, *others = [json.dumps(question["messages"]) for question in openrouter.questions]
    name = str(VALUE["what"])
    assert name not in first
    assert all(name in other for other in others)
    # The guide uses this tender as an example, with its answers.
    assert not any(TENDER in question for question in (first, *others))
    assert "20934470" in first


# T4.12
@pytest.mark.parametrize("task", ["whole", "missing"])
def test_the_guide_does_not_give_away_any_tender(task: str) -> None:
    guide = readers.GUIDE.read_text(encoding="utf-8").splitlines()
    for path in KEYS.glob("*.json"):
        given = readers.instructions(task, path.stem)
        assert path.stem not in given
        kept = [line for line in guide if line in given]
        assert len(kept) >= 0.9 * len(guide), path.stem  # the rules are still there
