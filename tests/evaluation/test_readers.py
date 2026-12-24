"""The paid reader gets what it needs, is checked, and never costs more than what was allowed."""

import json
import re
import shutil
from collections.abc import Callable, Iterator
from dataclasses import replace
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
OTHER = "20876891"
SETTINGS = readers.CONFIGURATION / "gemini.toml"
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


def gemini(**lists: list[Any]) -> dict[str, Any]:
    content = {part: lists.get(part, []) for part in KINDS}
    text = f"```json\n{json.dumps(content, ensure_ascii=False)}\n```"
    return {"provider": "Google AI Studio", "choices.0.message.content": text}


GOOD = gemini(requirements=[VALUE], price=[PRICE])


@pytest.fixture
def openrouter(monkeypatch: pytest.MonkeyPatch) -> Iterator[Imitation]:
    monkeypatch.setenv("OPENROUTER_API_KEY", "sk-or-v1-made-up-key-of-the-tests")
    with running() as imitation:
        yield imitation


@pytest.fixture
def waits(monkeypatch: pytest.MonkeyPatch) -> list[float]:
    """The waits that the program asked for. Nobody really waits."""
    asked: list[float] = []
    real = readers.new_model
    monkeypatch.setattr(readers, "new_model", lambda *of: replace(real(*of), wait=asked.append))
    return asked


@pytest.fixture
def run(openrouter: Imitation, waits: list[float], tmp_path: Path) -> Run:
    """Two tenders with the same documents, and their keys out of the repository."""
    (tmp_path / "keys").mkdir()
    (tmp_path / TENDER).mkdir()
    shutil.copy(ANNOUNCEMENT, tmp_path / TENDER / "administrative.pdf")
    with pdfium.PdfDocument(ANNOUNCEMENT) as document:
        document.new_page(600, 800, 0)  # so the two documents are not the same
        document.save(tmp_path / TENDER / "technical.pdf")
    shutil.copytree(tmp_path / TENDER, tmp_path / OTHER)
    for tender in (TENDER, OTHER):
        _write_key(tmp_path, tender, [VALUE])

    def start(*more: str, tenders: tuple[str, ...] = (TENDER,), limit: float = 2.5) -> int:
        where = ["--work", str(tmp_path / "work"), "--keys", str(tmp_path / "keys")]
        own = [*where, "--address", openrouter.address, "--limit", str(limit)]
        return readers.main([str(tmp_path), *tenders, *own, *more])

    return start


def _write_key(folder: Path, tender: str, requirements: list[Any]) -> None:
    key = {"tender": tender, "requirements": requirements, "risks": [], "price": [PRICE]}
    text = json.dumps({**key, "documents": []}, ensure_ascii=False)
    (folder / f"keys/{tender}.json").write_text(text, encoding="utf-8")


def _result(folder: Path, tender: str = TENDER) -> dict[str, Any]:
    text = (folder / f"work/{tender}.json").read_text(encoding="utf-8")
    result: dict[str, Any] = json.loads(text)["gemini"]
    return result


# T4.10
def test_the_whole_way_from_the_documents_to_the_doubts(
    openrouter: Imitation, run: Run, tmp_path: Path
) -> None:
    wrong_figure = VALUE | {"data": {"amount": "999.999"}}
    said = [wrong_figure, SENT, INVENTED, "rubbish", {"kind": 3}]
    openrouter.plan = [gemini(requirements=said, price=[PRICE])]
    assert run("--spend") == 0
    result = _result(tmp_path)

    assert result["lists"]["price"]["agreed"] == 1
    [doubt] = result["lists"]["requirements"]["different"]
    assert (doubt["known"]["data"], doubt["reader"]["data"]) == (
        {"amount": "847.583"},
        {"amount": "999.999"},
    )
    assert "999.999" in result["faults"][0]["why"][0]
    assert result["lists"]["requirements"]["only_reader"] == [SENT]
    assert [one["line"] for one in result["refused"]] == [INVENTED, "rubbish", {"kind": 3}]
    assert result["cost"] == pytest.approx(openrouter.bill, abs=1e-5)


# T4.10
def test_the_reader_gets_every_page_once_and_in_its_place(openrouter: Imitation, run: Run) -> None:
    openrouter.plan = [GOOD]
    assert run("--spend") == 0
    [question] = openrouter.questions
    text = question["messages"][1]["content"]
    marks = re.findall(r"^\[(\w+) document, page (\d+)\]$", text, flags=re.MULTILINE)
    pages = [("administrative", n) for n in (1, 2, 3)] + [("technical", n) for n in (1, 2, 3, 4)]
    assert [(name, int(number)) for name, number in marks] == pages
    after = text.split("[administrative document, page 2]")[1].split("[")[0]
    assert "Ponderación: 60%" in after


# T4.10
def test_a_tender_without_requirements_does_not_stop_the_others(
    openrouter: Imitation, run: Run, tmp_path: Path
) -> None:
    openrouter.plan = [gemini(price=[PRICE]), GOOD]
    assert run("--spend", tenders=(TENDER, OTHER)) == 0
    # If the key has one, it is still a doubt for a person.
    assert _result(tmp_path)["lists"]["requirements"]["only_known"] == [VALUE]
    assert _result(tmp_path, OTHER)["lists"]["requirements"]["agreed"] == 1


# T4.11
def test_nothing_is_paid_without_the_order(
    openrouter: Imitation, run: Run, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert run() == 0
    assert openrouter.questions == []
    with pytest.raises(SystemExit):  # the limit has to be written every time
        readers.main(["folder", TENDER, "--work", str(tmp_path), "--spend"])
    assert "--limit" in capsys.readouterr().err


# T4.11
def test_an_answer_is_never_paid_twice(openrouter: Imitation, run: Run, tmp_path: Path) -> None:
    both = (TENDER, OTHER)
    openrouter.plan = [GOOD, 500, 500]  # the second tender fails twice, and everything stops
    assert run("--spend", tenders=both) == 1
    assert not (tmp_path / f"work/{OTHER}.json").exists()
    openrouter.plan = [GOOD]
    assert run("--spend", tenders=both) == 0
    paid = openrouter.bill
    assert len(openrouter.questions) == 4  # only the one that was missing is asked again
    assert _result(tmp_path)["lists"]["requirements"]["agreed"] == 1

    _write_key(tmp_path, TENDER, [VALUE, SENT])  # a person corrects the key
    assert run("--spend", tenders=both) == 0
    assert _result(tmp_path)["lists"]["requirements"]["only_known"] == [SENT]
    assert (openrouter.bill, len(openrouter.questions)) == (paid, 4)


# T4.11
def test_the_limit_is_for_all_the_runs_together(
    openrouter: Imitation, run: Run, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    limit = 0.30  # the longest answer can cost 0.225 $, besides what it reads
    for number in range(12):
        openrouter.plan = [GOOD]
        run("--spend", tenders=(OTHER if number % 2 else TENDER,), limit=limit)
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
        gemini(requirements=[INVENTED]),
        gemini(),
    ],
    ids=["no list", "another shape", "cut", "everything invented", "empty"],
)
def test_a_useless_answer_stops_before_paying_the_next_one(
    openrouter: Imitation, run: Run, answer: dict[str, Any]
) -> None:
    openrouter.plan = [answer]
    assert run("--spend", tenders=(TENDER, OTHER)) == 1
    assert run("--spend", tenders=(TENDER, OTHER)) == 1
    assert len(openrouter.questions) == 1


# T4.11
def test_the_reader_has_its_brakes(openrouter: Imitation, run: Run) -> None:
    settings = read_settings(SETTINGS)
    assert 0 < settings.report_limit <= 1
    openrouter.plan = [GOOD]
    assert run("--spend") == 0
    [question] = openrouter.questions
    assert question["max_tokens"] == settings.max_output_tokens
    # The normal route costs 1.50 $ and 7.50 $ for each million tokens. This one, half.
    assert question["provider"]["max_price"] == {"prompt": 0.75, "completion": 3.75}


# T4.11
def test_when_the_cheap_route_is_busy_it_waits_and_never_pays_the_dear_one(
    openrouter: Imitation, run: Run, waits: list[float]
) -> None:
    [route] = read_settings(SETTINGS).routes
    openrouter.always = {route.endpoint: "busy"}
    assert run("--spend") == 1
    assert waits == [30, 120, 300]
    assert set(openrouter.endpoints) == {route.endpoint}
    assert openrouter.bill == 0
    openrouter.plan = [GOOD]  # another day
    assert run("--spend") == 0


# T4.11
@pytest.mark.parametrize("place", ["", "work", "evaluation/keys"])
def test_the_answers_are_never_kept_in_the_repository(
    place: str, openrouter: Imitation, run: Run
) -> None:
    repository = Path(__file__).parents[2]
    with pytest.raises(SystemExit):
        run("--spend", "--work", str(repository / place))
    assert openrouter.questions == []


# T4.12
def test_the_reader_does_not_see_the_key(openrouter: Imitation, run: Run) -> None:
    openrouter.plan = [GOOD]
    assert run("--spend") == 0
    [question] = [json.dumps(question["messages"]) for question in openrouter.questions]
    assert str(VALUE["what"]) not in question
    # The guide uses this tender as an example, with its answers.
    assert TENDER not in question
    assert "20934470" in question


# T4.12
def test_the_guide_does_not_give_away_any_tender() -> None:
    guide = readers.GUIDE.read_text(encoding="utf-8").splitlines()
    for path in KEYS.glob("*.json"):
        given = readers.instructions("whole", path.stem)
        assert path.stem not in given
        kept = [line for line in guide if line in given]
        assert len(kept) >= 0.9 * len(guide), path.stem  # the rules are still there
