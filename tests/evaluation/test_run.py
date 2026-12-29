"""The single agent, from the documents to its mark, without paying anything."""

import csv
import json
import re
import shutil
from collections.abc import Callable, Iterator
from dataclasses import replace
from functools import cache
from hashlib import sha256
from itertools import pairwise
from pathlib import Path
from typing import Any

import pypdfium2 as pdfium
import pytest

from evaluation import companies, run, score
from evaluation.companies import made_by, practice, read_cases, read_excluded, rehearsal
from evaluation.keys import KEYS, KINDS, REHEARSAL, line_problems, read_key
from tender_agents.apart import pages_of
from tender_agents.company import BID, NOT_ENOUGH, PLAN, PURPOSE
from tender_agents.pdf import read_pages
from tender_agents.quotes import pieces
from tender_agents.settings import read_settings
from tender_agents.single import MOST_TURNS, WAYS, groups, prompt, read_tender
from tender_agents.tools import search
from tender_agents.trace import Trace
from tests.client.imitation import Imitation, running
from tests.documents.pages import ANNOUNCEMENT
from tests.team.agents import INSTRUCTIONS, Agents

# Real tenders, but their documents here are the announcement of the gazette.
TENDER, OTHER = "20845616", "20876891"
TEXT, FINISH = "choices.0.message.content", "choices.0.finish_reason"
CALLS = "choices.0.message.tool_calls"
THOUGHT = "choices.0.message.reasoning"
LONG = 24  # pages of the administrative document: the announcement, eight times
Launch = Callable[..., int]


def _line(kind: str, what: str, data: dict[str, str], page: int, quote: str) -> dict[str, Any]:
    place = {"document": "administrative", "page": page, "quote": quote}
    return {"kind": kind, "what": what, "data": data, "where": [place]}


VALUE = _line("economic solvency", "Value", {"amount": "847.583"}, 1, "Valor estimado: 847.583")
SENT = _line("registration", "Day it was sent", {"day": "11 de diciembre"}, 21,
             "Fecha de envío del anuncio: 11 de diciembre de 2026")  # fmt: skip
PRICE = _line("price", "Price", {"points": "60"}, 2, "Económico (Ponderación: 60%)")
KEY: dict[str, Any] = {"requirements": [VALUE, SENT], "risks": [], "price": [PRICE]}
KEY["documents"] = []
# The announcement has no contradiction. These two sentences are in it, about different things.
TWO_VALUES: dict[str, Any] = {
    "what": "A made up contradiction",
    "data": {"first": "847.583", "second": "60%"},
    "where": [VALUE["where"][0], PRICE["where"][0]],
}
ABSENT = sorted(KINDS["requirements"] - {"economic solvency", "registration"})
GOOD = {TEXT: json.dumps(KEY | {"absent": ABSENT}, ensure_ascii=False)}
USELESS = {TEXT: "I cannot help with that"}


def _asks(*calls: tuple[str, Any]) -> dict[str, Any]:
    """An answer that asks for tools."""
    asked = [
        {
            "id": f"call{number}",
            "type": "function",
            "function": {"name": name, "arguments": json.dumps(arguments)},
        }
        for number, (name, arguments) in enumerate(calls)
    ]
    return {TEXT: "", FINISH: "tool_calls", CALLS: asked}


def _open(document: str, first: int, last: int) -> tuple[str, dict[str, Any]]:
    return "read_pages", {"document": document, "first": first, "last": last}


@pytest.fixture
def openrouter(monkeypatch: pytest.MonkeyPatch) -> Iterator[Imitation]:
    monkeypatch.setenv("OPENROUTER_API_KEY", "sk-or-v1-made-up-key-of-the-tests")
    with running() as imitation:
        yield imitation


@cache
def _pages() -> dict[str, list[str]]:
    """The documents of every desk are the same, and reading them is the slowest part."""
    announcement = read_pages(ANNOUNCEMENT)
    return {"administrative": announcement * (LONG // 3), "technical": announcement}


def _pages_of(folder: Path) -> dict[str, list[str]]:
    assert (folder / "administrative.pdf").exists()
    return _pages()


@pytest.fixture
def desk(tmp_path: Path) -> Path:
    """Two tenders with the same documents, and their keys."""
    folder = tmp_path / "pdf" / TENDER
    folder.mkdir(parents=True)
    with pdfium.PdfDocument(ANNOUNCEMENT) as source, pdfium.PdfDocument.new() as long:
        for _ in range(LONG // 3):
            long.import_pages(source)
        long.save(folder / "administrative.pdf")
    shutil.copy(ANNOUNCEMENT, folder / "technical.pdf")
    shutil.copytree(folder, tmp_path / "pdf" / OTHER)
    (tmp_path / "keys").mkdir()
    for tender in (TENDER, OTHER):
        text = json.dumps(KEY | {"tender": tender}, ensure_ascii=False)
        (tmp_path / f"keys/{tender}.json").write_text(text)
    return tmp_path


@pytest.fixture
def launch(openrouter: Imitation, desk: Path, monkeypatch: pytest.MonkeyPatch) -> Launch:
    monkeypatch.setattr(run, "pages_of", _pages_of)
    real = run.new_model
    monkeypatch.setattr(run, "new_model", lambda *of: replace(real(*of), wait=lambda _: None))

    def start(
        way: str, *more: str, tenders: tuple[str, ...] = (TENDER,), limit: float = 1, times: int = 1
    ) -> int:
        own = ["--work", str(desk / "work"), "--limit", str(limit), "--times", str(times)]
        own += ["--address", openrouter.address, "--workers", "1", "--ways", way]
        return run.main([str(desk / "pdf"), *own, "--tenders", *tenders, *more])

    return start


def _done(desk: Path, way: str, tender: str = TENDER, time: int = 1) -> dict[str, Any]:
    content: dict[str, Any] = json.loads(
        (desk / f"work/runs/{way}/{tender}.{time}.json").read_text()
    )
    return content


def _steps(desk: Path, way: str) -> dict[str, Any]:
    text = (desk / f"work/runs/{way}/traces/{TENDER}.1.json").read_text()
    content: dict[str, Any] = json.loads(text)
    return content


def _marks(text: str) -> list[tuple[str, int]]:
    found = re.findall(r"^\[(\w+) document, page (\d+)\]$", text, flags=re.MULTILINE)
    return [(name, int(number)) for name, number in found]


def _notes(question: dict[str, Any]) -> dict[str, Any]:
    """What a good reader notes down of the pages that it gets."""
    seen = _marks(question["messages"][1]["content"])
    return {
        part: [line for line in KEY[part] if ("administrative", line["where"][0]["page"]) in seen]
        for part in KINDS
    }


def _answer_notes(openrouter: Imitation, report: str = GOOD[TEXT]) -> None:
    """Each group gets its own notes, and the last call gets the whole report."""
    real = openrouter.answer

    def answer(question: dict[str, Any]) -> dict[str, Any]:
        found = real(question)
        alone = _marks(question["messages"][1]["content"])
        content = json.dumps(_notes(question), ensure_ascii=False) if alone else report
        found["choices"][0]["message"]["content"] = content
        return found

    openrouter.answer = answer  # type: ignore[method-assign]


def _answer_twice(openrouter: Imitation, found: list[Any], report: str = GOOD[TEXT]) -> None:
    """The first look gets the report, and the second one the contradictions."""
    real = openrouter.answer

    def answer(question: dict[str, Any]) -> dict[str, Any]:
        whole = real(question)
        second = json.dumps({"facts": [], "contradictions": found}, ensure_ascii=False)
        content = second if _is_second(question) else report
        whole["choices"][0]["message"]["content"] = content
        return whole

    openrouter.answer = answer  # type: ignore[method-assign]


def _is_second(question: dict[str, Any]) -> bool:
    return bool(question["messages"][0]["content"] == prompt("contradictions"))


EVERY_PAGE = [("administrative", n) for n in range(1, LONG + 1)] + [
    ("technical", n) for n in (1, 2, 3)
]


# T4.18
@pytest.mark.parametrize("way", WAYS)
def test_the_whole_way_from_the_documents_to_the_mark(
    way: str,
    openrouter: Imitation,
    launch: Launch,
    desk: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(run, "pages_of", pages_of)  # the real files
    if way == "groups":
        _answer_notes(openrouter)
    elif way == "twice":
        _answer_twice(openrouter, [])
    else:
        openrouter.always = {"primeintellect/flex": GOOD}
    if way == "searching":
        openrouter.plan = [_asks(_open("administrative", 1, 2), _open("administrative", 21, 21))]
    assert launch(way, "--spend") == 0
    assert _done(desk, way)["problem"] == ""
    order = [str(desk / "work/runs"), str(desk / "pdf"), "--keys", str(desk / "keys")]
    assert score.main([*order, "--verdicts", str(desk / "none.json")]) == 0
    summary = json.loads((desk / f"work/runs/{way}.score.json").read_text())
    for name in ("recall", "precision", "citations", "price", "abstention"):
        assert summary["marks"][name]["mark"] == 1, name
    assert summary["cost per tender"] == pytest.approx(openrouter.bill)
    assert summary["seconds per tender"] > 0


# T4.18
def test_in_one_call_it_gets_every_page_once_and_in_order(
    openrouter: Imitation, launch: Launch, desk: Path
) -> None:
    openrouter.plan = [GOOD]
    launch("whole", "--spend")
    [question] = openrouter.questions
    text = question["messages"][1]["content"]
    assert _marks(text) == EVERY_PAGE
    assert "Ponderación: 60%" in text.split("[administrative document, page 2]")[1].split("\n[")[0]
    pages = {"administrative": list(range(1, LONG + 1)), "technical": [1, 2, 3]}
    assert _steps(desk, "whole")["pages read"] == pages


# T4.18
def test_in_groups_no_page_and_no_clause_between_two_pages_is_lost(
    openrouter: Imitation, launch: Launch
) -> None:
    _answer_notes(openrouter)
    launch("groups", "--spend")
    *readings, last = openrouter.questions
    given = [_marks(question["messages"][1]["content"]) for question in readings]
    assert sorted({page for group in given for page in group}) == EVERY_PAGE
    # Each call knows what it is getting.
    assert all("You only get some pages" in q["messages"][0]["content"] for q in readings)
    assert "you get the notes of every group" in last["messages"][0]["content"]
    # The last call gets what every group noted down.
    notes = last["messages"][1]["content"]
    assert all(line["where"][0]["quote"] in notes for line in (VALUE, SENT, PRICE))
    for size in range(1, 200):
        places = [group["one"] for group in groups({"one": [""] * size})]
        together = {pair for one in places for pair in pairwise(one)}
        assert together == {(n, n + 1) for n in range(1, size)}
        assert sorted({page for one in places for page in one}) == list(range(1, size + 1))
        assert max(map(len, places)) <= 12


# T4.18
def test_searching_it_is_written_down_which_pages_it_opened(
    openrouter: Imitation, launch: Launch, desk: Path
) -> None:
    openrouter.plan = [
        _asks(("search", {"words": "Ponderación económico"}), _open("administrative", 5, 900)),
        _asks(_open("technical", -3, 1), _open("another", 1, 2), ("fly", {}), ("search", {})),
        GOOD,
    ]
    launch("searching", "--spend")
    steps = _steps(desk, "searching")
    assert "You do not get the pages" in openrouter.questions[0]["messages"][0]["content"]
    # It asked for 896 pages, and it gets 12.
    assert steps["pages read"] == {"administrative": list(range(5, 17)), "technical": [1]}
    given = [m for m in openrouter.questions[-1]["messages"] if m["role"] == "tool"]
    assert [m["tool_call_id"] for m in given] == [f"call{n}" for n in (0, 1, 0, 1, 2, 3)]
    found, opened, one, *wrong = [message["content"] for message in given]
    assert "administrative, page 2: 2 words" in found
    assert _marks(opened) == [("administrative", n) for n in range(5, 17)]
    assert _marks(one) == [("technical", 1)]
    assert all("Wrong request" in text or "no tool" in text for text in wrong)


# T4.18
def test_a_report_about_documents_that_it_did_not_open_is_not_accepted(
    openrouter: Imitation, launch: Launch, desk: Path
) -> None:
    """It happened in the first measurement of phase F1 (E-012)."""
    openrouter.plan = [GOOD, _asks(_open("administrative", 1, 1)), GOOD]
    launch("searching", "--spend", tenders=(TENDER,))
    assert "not opened any page" in openrouter.questions[1]["messages"][-1]["content"]
    assert _done(desk, "searching")["problem"] == ""
    openrouter.plan = [GOOD] * MOST_TURNS
    launch("searching", "--spend", tenders=(OTHER,))
    failed = _done(desk, "searching", OTHER)
    assert "did not open any page" in failed["problem"]
    assert not any(failed["report"].values())


# T4.18
def test_a_search_finds_the_pages_with_more_of_the_words() -> None:
    documents = {
        "administrative": [
            "Solvencias económicas",
            "nada",
            "la solvencia y el certificado ISO 9001",
        ],
        "technical": ["CERTIFICADOS", "ISO 14001"],
    }
    assert search(documents, "solvencia certificado 9001") == [
        ("administrative", 3, 3),
        ("administrative", 1, 1),
        ("technical", 1, 1),
    ]
    assert search(documents, "de la") == search(documents, "") == []


# T4.19
def test_nothing_is_paid_without_the_order_or_without_a_limit(
    openrouter: Imitation, launch: Launch, desk: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert launch("whole", times=3) == 0
    assert "3 runs, 3 left, 0.30 $ at most" in capsys.readouterr().out
    assert openrouter.questions == []
    with pytest.raises(SystemExit):
        run.main([str(desk / "pdf"), "--work", str(desk / "work"), "--spend"])
    assert "--limit" in capsys.readouterr().err


# T4.19
def test_an_agent_that_never_stops_reading_is_stopped(
    openrouter: Imitation, launch: Launch, desk: Path
) -> None:
    openrouter.plan = [_asks(_open("administrative", 1, 1))] * MOST_TURNS + [GOOD]
    assert launch("searching", "--spend") == 0
    assert len(openrouter.questions) == MOST_TURNS + 1
    assert "tools" not in openrouter.questions[-1]
    assert "Stop reading" in openrouter.questions[-1]["messages"][-1]["content"]
    assert _done(desk, "searching")["report"]["requirements"] == KEY["requirements"]


# T4.19
def test_the_limit_of_one_report_is_never_passed(
    openrouter: Imitation, launch: Launch, desk: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    short = replace(read_settings(), report_limit=0.02)
    monkeypatch.setattr(run, "read_settings", lambda: short)
    openrouter.always = {"primeintellect/flex": _asks(_open("administrative", 1, 12))}
    launch("searching", "--spend")
    done = _done(desk, "searching")
    assert done["problem"].startswith("LimitReachedError")
    assert 0.01 < done["cost"] <= 0.02
    assert done["cost"] == pytest.approx(openrouter.bill)
    assert not any(done["report"].values())


# T4.19
def test_the_limit_of_all_the_runs_stops_everything_and_is_not_a_failure_of_the_agent(
    openrouter: Imitation, launch: Launch, desk: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    openrouter.always = {"primeintellect/flex": GOOD}
    assert launch("whole", "--spend", tenders=(TENDER, OTHER), times=3, limit=0.013) == 1
    assert 0 < openrouter.bill <= 0.013
    done = list((desk / "work/runs/whole").glob("*.json"))
    assert len(done) == len(openrouter.questions) < 6
    # With more money it goes on, and it does not repeat the first ones.
    assert launch("whole", "--spend", tenders=(TENDER, OTHER), times=3) == 0
    assert len(openrouter.questions) == 6
    capsys.readouterr()
    assert launch("whole", "--spend", tenders=(TENDER, OTHER), times=3) == 0
    assert len(openrouter.questions) == 6
    assert "6 runs, 0 left" in capsys.readouterr().out


# T4.19
def test_a_run_that_was_cut_goes_on_without_paying_again(
    openrouter: Imitation, launch: Launch, desk: Path
) -> None:
    openrouter.plan = [_asks(_open("administrative", 1, 3)), 402]
    assert launch("searching", "--spend") == 1
    assert not (desk / f"work/runs/searching/{TENDER}.1.json").exists()
    openrouter.plan = [GOOD]
    assert launch("searching", "--spend") == 0
    assert len(openrouter.questions) == 3  # and not 4
    done, steps = _done(desk, "searching"), _steps(desk, "searching")["steps"]
    assert done["cost"] == pytest.approx(openrouter.bill)
    assert [step["paid now"] for step in steps if "paid now" in step] == [False, True]


# T4.19
def test_each_repetition_is_asked_again(openrouter: Imitation, launch: Launch, desk: Path) -> None:
    """If the first answer was used three times, there would be no noise to measure."""
    openrouter.plan = [GOOD, *[USELESS] * 3, GOOD]
    launch("whole", "--spend", times=3)
    assert len(openrouter.questions) == 5
    assert [bool(_done(desk, "whole", time=n)["problem"]) for n in (1, 2, 3)] == [
        False,
        True,
        False,
    ]


# T4.19
def test_when_too_many_runs_fail_everything_stops(openrouter: Imitation, launch: Launch) -> None:
    openrouter.always = {"primeintellect/flex": USELESS}
    assert launch("whole", "--spend", tenders=(TENDER, OTHER), times=5) == 1
    assert len(openrouter.questions) == 3 * (run.MOST_FAILURES + 1)


# T4.20
@pytest.mark.parametrize(
    ("answer", "why"),
    [
        (USELESS, "not JSON"),
        ({TEXT: None}, "not JSON"),
        ({TEXT: "[1, 2]"}, "not JSON"),
        ({TEXT: '{"requirements": {}, "risks": []}'}, "its lists"),
        (GOOD | {FINISH: "length"}, "maximum length"),
    ],
)
def test_a_useless_answer_has_two_more_chances_and_then_counts_as_zero(
    answer: dict[str, Any], why: str, openrouter: Imitation, launch: Launch, desk: Path
) -> None:
    openrouter.plan = [answer, GOOD, answer, answer, GOOD, answer, answer, answer]
    assert launch("whole", "--spend", times=3) == 0
    assert len(openrouter.questions) == 8  # the last time it is asked three times, and not four
    assert [_done(desk, "whole", time=time)["problem"] for time in (1, 2)] == ["", ""]
    before, failed = openrouter.bill, _done(desk, "whole", time=3)
    assert why in failed["problem"]
    paid = sum(_done(desk, "whole", time=time)["cost"] for time in (1, 2, 3))
    assert paid == pytest.approx(before)
    first, again, last = (one["messages"] for one in openrouter.questions[2:5])
    assert again[:-2] == last[:-1] == first
    assert again[-2] == {"role": "assistant", "content": answer[TEXT]}
    for told in (again[-1], last[-1]):  # it is told what was wrong
        assert told["role"] == "user"
        assert why in told["content"]
    # The one that failed is in the mean.
    order = [str(desk / "work/runs"), str(desk / "pdf"), "--keys", str(desk / "keys")]
    score.main([*order, "--verdicts", str(desk / "none.json")])
    summary = json.loads((desk / "work/runs/whole.score.json").read_text())
    assert summary["runs"] == 3
    assert summary["marks"]["recall"]["mark"] == pytest.approx(2 / 3, abs=0.001)


# T4.20
def test_without_money_for_the_last_chance_the_answer_is_what_is_lost(
    openrouter: Imitation, launch: Launch, desk: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    settings = replace(read_settings(), report_calls=2)
    monkeypatch.setattr(run, "read_settings", lambda: settings)
    openrouter.plan = [USELESS, USELESS]
    assert launch("whole", "--spend") == 0
    assert "not JSON" in _done(desk, "whole")["problem"]
    # If the money of all the runs is over, nothing is lost: it goes on another day.
    settings = replace(settings, report_calls=40)
    openrouter.plan = [USELESS, USELESS, 402]
    assert launch("whole", "--spend", tenders=(OTHER,)) == 1
    enough = openrouter.bill + 0.001
    assert launch("whole", "--spend", tenders=(OTHER,), limit=enough) == 1
    assert not (desk / f"work/runs/whole/{OTHER}.1.json").exists()


# T4.20
@pytest.mark.parametrize("empty", [None, "", " \n"])
@pytest.mark.parametrize("shape", ["{}", "```json\n{}\n```", "\n```\n{}```\n"])
def test_an_answer_that_arrives_where_the_model_thinks_is_not_lost(
    empty: str | None, shape: str, openrouter: Imitation, launch: Launch, desk: Path
) -> None:
    whole = json.dumps(json.loads(GOOD[TEXT]), indent=1)  # in several lines, as the real ones
    openrouter.plan = [{TEXT: empty, THOUGHT: shape.replace("{}", whole)}]
    launch("whole", "--spend")
    done = _done(desk, "whole")
    assert (done["problem"], done["report"]["requirements"]) == ("", KEY["requirements"])
    assert len(openrouter.questions) == 1  # there is no second chance to pay


# T4.20
@pytest.mark.parametrize(
    "answer",
    [
        {THOUGHT: "Let me write it: " + GOOD[TEXT]},
        {THOUGHT: GOOD[TEXT] + "\nWait, page 3 is wrong"},
        {THOUGHT: GOOD[TEXT] * 2},
        {THOUGHT: f"```json\n{GOOD[TEXT]}\n```\nNo.\n```json\n{GOOD[TEXT]}\n```"},
        {THOUGHT: GOOD[TEXT][:-1]},
        {THOUGHT: "[1]"},
        {THOUGHT: None},
        {THOUGHT: GOOD[TEXT], FINISH: "length"},
        {THOUGHT: GOOD[TEXT], TEXT: "I cannot help with that"},
    ],
)
def test_a_draft_among_the_thoughts_is_never_an_answer(
    answer: dict[str, Any], openrouter: Imitation, launch: Launch, desk: Path
) -> None:
    openrouter.plan = [{TEXT: None} | answer, USELESS, USELESS]
    launch("whole", "--spend")
    assert "not JSON" in _done(desk, "whole")["problem"]
    assert len(openrouter.questions) == 3


# T4.20
def test_what_is_answered_goes_before_what_is_thought(
    openrouter: Imitation, launch: Launch, desk: Path
) -> None:
    other = {THOUGHT: json.dumps({**KEY, "requirements": [], "absent": []})}
    openrouter.plan = [GOOD | other]
    launch("whole", "--spend")
    assert _done(desk, "whole")["report"]["requirements"] == KEY["requirements"]
    # Asking for a page is an answer too, although it has no text.
    openrouter.plan = [_asks(_open("administrative", 1, 24)) | other, GOOD]
    launch("searching", "--spend")
    assert _done(desk, "searching")["report"]["requirements"] == KEY["requirements"]


# T4.20
def test_a_group_that_fails_does_not_lose_the_others_and_is_told(
    openrouter: Imitation, launch: Launch, desk: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    _answer_notes(openrouter)
    openrouter.plan = [{}, *[USELESS] * 3]
    launch("groups", "--spend")
    done = _done(desk, "groups")
    assert done["report"]["requirements"] == KEY["requirements"]
    assert "lost" in done["problem"]
    assert "'administrative': [12, 13" in capsys.readouterr().out
    openrouter.plan = [USELESS] * 12
    launch("groups", "--spend", tenders=(OTHER,))
    assert "no group" in _done(desk, "groups", OTHER)["problem"]


# T4.20
def test_a_line_without_shape_is_thrown_away_and_told(
    openrouter: Imitation, launch: Launch, desk: Path
) -> None:
    place = VALUE["where"][0]
    odd = VALUE | {"lot": 2, "note": "extra", "data": {"amount": 847.583}, "data2": 1}
    odd["where"] = [place | {"page": "1"}]
    lines = [1, {"kind": "team"}, VALUE | {"data": [1]}, VALUE | {"where": [{"page": 1}]}, odd]
    openrouter.plan = [{TEXT: json.dumps({**KEY, "requirements": lines, "absent": "team"})}]
    launch("whole", "--spend")
    report = _done(desk, "whole")["report"]
    kept = {"lot": "2", "kind": VALUE["kind"], "what": "Value", "data": {"amount": "847.583"}}
    assert report["requirements"] == [kept | {"where": [place]}]
    assert report["absent"] == []
    assert len(_steps(desk, "whole")["refused"]) == 4


# T4.21
def test_the_agent_does_not_see_the_key(openrouter: Imitation, launch: Launch) -> None:
    _answer_notes(openrouter)
    launch("groups", "--spend")
    first = json.dumps(openrouter.questions[0], ensure_ascii=False)
    assert "Day it was sent" not in first
    assert "keys" not in Path(run.__file__).read_text().split("def run(")[1].split("def main")[0]


# T4.21
def test_the_instructions_do_not_give_away_any_answer() -> None:
    names = sorted(
        path.stem for path in (run.REPOSITORY / "src/tender_agents/prompts").glob("*.md")
    )
    assert {"report", "review"} <= set(names)
    told = prompt(*names)
    assert not re.search(r"\b\d{8}\b", told)  # no tender is named
    words = " ".join(pieces(told))
    for path in KEYS.glob("*.json"):
        key = read_key(path)
        for line in (line for part in KINDS for line in key[part]):
            for place in line["where"]:
                quote = pieces(place["quote"])
                for start in range(len(quote) - 7):
                    copied = " ".join(quote[start : start + 8])
                    assert copied not in words, (path.stem, copied)
            for value in line["data"].values():
                for amount in re.findall(r"\d[\d.,]{4,}", value):
                    assert amount not in told, (path.stem, value)


# T4.21
def test_the_instructions_ask_for_what_is_marked() -> None:
    told = prompt("report")
    for part, kinds in KINDS.items():
        section = told.split(f"\n# {part}\n")[1].split("\n# ")[0]
        if part in {"requirements", "risks"}:
            assert set(re.findall(r"^\| ([a-z ]+) \|", section, flags=re.MULTILINE)) == kinds | {
                "kind"
            }
        else:
            assert all(f'"{kind}"' in section for kind in kinds), part
    [example] = [json.loads(one) for one in told.splitlines() if one.startswith('{"kind"')]
    page = [""] * 9 + ["cifra de negocios por importe igual o superior a 135.840 euros."]
    assert line_problems(example, "requirements", {"administrative": page, "technical": []}) == []


# T4.21
def test_the_tenders_of_the_exam_are_refused(
    openrouter: Imitation, launch: Launch, capsys: pytest.CaptureFixture[str]
) -> None:
    with (KEYS.parent / "tenders.csv").open() as file:
        tenders = {row["tender"] for row in csv.DictReader(file) if row["group"] == "test"}
    assert len(tenders) == 20
    for tender in tenders:
        with pytest.raises(SystemExit):
            launch("whole", "--spend", tenders=(tender,))
    assert "invalid choice" in capsys.readouterr().err
    assert openrouter.questions == []


# T4.29
@pytest.mark.parametrize("way", WAYS)
def test_the_page_of_each_sentence_is_checked_in_every_way(
    way: str, openrouter: Imitation, launch: Launch, desk: Path
) -> None:
    # The sentence is only on the first page of the technical document, which has three.
    place = VALUE["where"][0] | {"document": "technical"}
    lost = PRICE["where"][0] | {"quote": "una frase que nadie ha escrito"}
    said = KEY | {
        "requirements": [VALUE | {"where": [place | {"page": 3}]}, SENT],
        "price": [PRICE | {"where": [lost]}],
        "absent": ABSENT,
    }
    answer = {TEXT: json.dumps(said, ensure_ascii=False)}
    if way == "groups":
        _answer_notes(openrouter, answer[TEXT])
    elif way == "twice":
        _answer_twice(openrouter, [], answer[TEXT])
    else:
        opens = [_asks(_open("technical", 1, 3))] if way == "searching" else []
        openrouter.plan = [*opens, answer]
    launch(way, "--spend")
    good = VALUE | {"where": [place]}
    assert _done(desk, way)["report"] == said | {"requirements": [good, SENT]}
    [step] = [one for one in _steps(desk, way)["steps"] if one["step"] == "check the pages"]
    assert step["moved"] == [{"document": "technical", "from": 3, "to": 1}]


# T4.22
@pytest.mark.parametrize("way", WAYS)
def test_the_steps_add_up_and_do_not_have_the_text_of_the_tender(
    way: str, openrouter: Imitation, launch: Launch, desk: Path
) -> None:
    _answer_notes(openrouter)
    if way == "searching":
        openrouter.plan = [_asks(_open("administrative", 1, 12)), USELESS, GOOD]
    if way == "whole":
        openrouter.plan = [USELESS, GOOD]
    if way == "twice":
        openrouter.plan = [USELESS]
        _answer_twice(openrouter, [TWO_VALUES])
    launch(way, "--spend")
    steps = _steps(desk, way)
    calls = [step for step in steps["steps"] if "cost" in step]
    assert len(calls) == len(openrouter.questions)
    assert sum(step["cost"] for step in calls) == pytest.approx(openrouter.bill)
    assert _done(desk, way)["cost"] == pytest.approx(openrouter.bill)
    assert all(step["prompt_tokens"] and step["output_tokens"] for step in calls)
    assert steps["pages"] == {"administrative": LONG, "technical": 3}
    written = " ".join(pieces(json.dumps(steps, ensure_ascii=False)))
    for text in (page for pages in _pages().values() for page in pages):
        words = pieces(text)
        for start in range(0, len(words) - 6, 7):
            assert " ".join(words[start : start + 6]) not in written


# T4.22
def test_the_answers_stay_out_of_the_repository(
    desk: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    with pytest.raises(SystemExit):
        run.main([str(desk / "pdf"), "--work", str(run.REPOSITORY / "data"), "--limit", "1"])
    assert "out of the repository" in capsys.readouterr().err


# T4.30
def test_the_second_look_gets_every_page_and_nothing_of_the_first_report(
    openrouter: Imitation, launch: Launch, desk: Path
) -> None:
    """They are two independent readers (D-068)."""
    said = json.dumps(KEY | {"requirements": [VALUE | {"what": "zzz"}]}, ensure_ascii=False)
    _answer_twice(openrouter, [TWO_VALUES], said)
    launch("twice", "--spend")
    first, second = openrouter.questions
    assert (_is_second(first), _is_second(second)) == (False, True)
    assert [one["role"] for one in second["messages"]] == ["system", "user"]
    assert _marks(second["messages"][1]["content"]) == EVERY_PAGE
    assert second["messages"][1] == first["messages"][1]
    assert "zzz" not in json.dumps(second)
    report = _done(desk, "twice")["report"]
    assert report["risks"] == [TWO_VALUES | {"kind": "contradiction"}]
    assert report["requirements"] == [VALUE | {"what": "zzz"}]


# T5.7
def test_the_team_goes_from_the_documents_to_the_mark(
    openrouter: Imitation, launch: Launch, desk: Path
) -> None:
    penalty = _line("penalty", "It is on page 2", {}, 1, "Económico (Ponderación: 60%)")
    penalty["where"][0]["document"] = "technical"
    # Seen by the reader of the money too, with its two values the other way round.
    again = TWO_VALUES | {"kind": "contradiction"}
    again["data"] = {"first": "60%", "second": "847.583"}
    team = Agents(
        openrouter,
        together=4,
        access={"requirements": [VALUE, SENT], "documents": [], "absent": ABSENT},
        money={"risks": [penalty, again], "price": [PRICE]},
        contradictions={"contradictions": [TWO_VALUES, TWO_VALUES]},
    )
    assert launch("team", "--spend") == 0
    assert not team.at_once.broken, "the readers do not work at the same time"
    assert team.asked == dict.fromkeys(INSTRUCTIONS, 1)
    for _, question in team.questions:
        assert _marks(question["messages"][1]["content"].split("# The warnings")[0]) == EVERY_PAGE
    done = _done(desk, "team")
    assert (done["problem"], done["missing"], done["dropped"]) == ("", [], [])
    assert done["elapsed"] > 0
    report = done["report"]
    assert report["requirements"] == [VALUE, SENT]
    assert (report["price"], report["absent"]) == ([PRICE], ABSENT)
    assert sorted(line["kind"] for line in report["risks"]) == ["contradiction", "penalty"]
    [found] = [line for line in report["risks"] if line["kind"] == "penalty"]
    assert found["where"][0]["page"] == 2

    order = [str(desk / "work/runs"), str(desk / "pdf"), "--keys", str(desk / "keys")]
    assert score.main([*order, "--verdicts", str(desk / "none.json")]) == 0
    summary = json.loads((desk / "work/runs/team.score.json").read_text())
    for name in ("recall", "citations", "price", "abstention"):
        assert summary["marks"][name]["mark"] == 1, name
    assert summary["cost per tender"] == pytest.approx(openrouter.bill)

    # The same again, from the recordings: nothing is asked. How long it takes is not known.
    (desk / f"work/runs/team/{TENDER}.1.json").unlink()
    assert launch("team", "--spend") == 0
    assert team.asked.total() == len(INSTRUCTIONS)
    unknown = {"elapsed": None}
    again = done | unknown | {"reading": done["reading"] | unknown}
    assert _done(desk, "team") == again


# T5.8
def test_a_report_of_the_team_tells_who_failed(
    openrouter: Imitation, launch: Launch, desk: Path
) -> None:
    Agents(openrouter, money=USELESS[TEXT])
    launch("team", "--spend")
    done = _done(desk, "team")
    assert done["missing"] == ["money"]
    assert "money" in done["problem"]
    assert done["report"]["requirements"]


# T4.30
def test_each_real_contradiction_is_once_and_no_other_line_changes(
    openrouter: Imitation, tmp_path: Path
) -> None:
    """The first look sees one of every two, and the second one sees all, half of them backwards."""
    seen = 0
    settings = replace(read_settings(), address=openrouter.address)
    real = openrouter.answer
    for path in sorted(KEYS.glob("*.json")):
        key = {part: [_plain(line) for line in read_key(path)[part]] for part in KINDS}
        risks = key["risks"]
        double = [line for line in risks if line["kind"] == "contradiction"]
        first = [line for line in risks if line not in double[::2]]
        second = [
            line | {"data": dict(zip(line["data"], reversed(line["data"].values()), strict=True))}
            if number % 4 < 2
            else line
            for number, line in enumerate(double)
        ]
        _answer_twice(openrouter, second, json.dumps(key | {"risks": first, "absent": ["team"]}))
        trace = Trace(run.new_model(settings, run.Job("twice", path.stem, 1), tmp_path, 1))
        report = read_tender("twice", trace, _pages())
        openrouter.answer = real  # type: ignore[method-assign]
        new = [line for line in second if _values(line) not in map(_values, first)]
        assert len(new) == len(double[::2])
        assert report.content() == key | {"risks": first + new, "absent": ["team"]}, path.stem
        seen += len(double)
    assert seen > 20


SHAPE = ("kind", "what", "data", "where")


def _plain(line: dict[str, Any]) -> dict[str, Any]:
    """A line of the key as an agent would write it."""
    return {name: value for name, value in line.items() if name in {*SHAPE, "lot", "condition"}}


def _values(line: dict[str, Any]) -> tuple[str, list[str]]:
    return line["what"], sorted(line["data"].values())


OTHER_VALUES = TWO_VALUES | {"data": {"first": "5 días", "second": "10 días"}}
BACKWARDS = {"data": {"first": "60 %", "second": "847.583,00"}}
WITH_MORE = {"data": {"why": "text", "first": "5 días", "second": "10 días"}}
OTHER_DOCUMENT = {
    "where": [place | {"document": "technical"} for place in TWO_VALUES["where"]],
}
FAR = {"where": [SENT["where"][0]]}


# T4.30
@pytest.mark.parametrize(
    ("found", "new", "refused"),
    [
        pytest.param([], 0, 0, id="none"),
        pytest.param([TWO_VALUES], 0, 0, id="the same"),
        pytest.param(
            [TWO_VALUES | BACKWARDS], 0, 0, id="the same, backwards and written another way"
        ),
        pytest.param(
            [TWO_VALUES | {"where": TWO_VALUES["where"][1:]}], 0, 0, id="the same, with one page"
        ),
        pytest.param([TWO_VALUES | FAR], 1, 0, id="the same values in another page"),
        pytest.param([TWO_VALUES | OTHER_DOCUMENT], 1, 0, id="the same values in another document"),
        pytest.param([OTHER_VALUES], 1, 0, id="other values in the same pages"),
        pytest.param([OTHER_VALUES | WITH_MORE], 1, 0, id="a datum that nobody asked for"),
        pytest.param([OTHER_VALUES, OTHER_VALUES], 1, 0, id="a new one, twice"),
        pytest.param([OTHER_VALUES | {"kind": "penalty"}], 1, 0, id="another kind"),
        pytest.param([TWO_VALUES | {"data": {"first": "5 días"}}], 0, 1, id="only one value"),
        pytest.param(
            [TWO_VALUES | {"data": {"first": "5", "second": ""}}], 0, 1, id="an empty value"
        ),
        pytest.param(
            [TWO_VALUES | {"data": {"first": "5 días", "second": "5 DÍAS."}}],
            0,
            1,
            id="equal values",
        ),
        pytest.param([OTHER_VALUES | {"where": []}], 0, 1, id="without a place"),
        pytest.param([{"what": "It", "data": OTHER_VALUES["data"]}], 0, 1, id="no places at all"),
        pytest.param(["text", None, 3, OTHER_VALUES], 1, 3, id="no shape, and a good one"),
    ],
)
def test_the_second_look_only_adds_what_is_new_and_has_two_values_and_a_place(
    found: list[Any], new: int, refused: int, openrouter: Imitation, launch: Launch, desk: Path
) -> None:
    known = TWO_VALUES | {"kind": "contradiction"}
    penalty = PRICE | {"kind": "penalty", "data": {"first": "5 días", "second": "10 días"}}
    first = KEY | {"risks": [penalty, known], "absent": ABSENT}
    _answer_twice(openrouter, found, json.dumps(first))
    launch("twice", "--spend")
    report = _done(desk, "twice")["report"]
    assert report["risks"][:2] == [penalty, known]
    assert {line["kind"] for line in report["risks"][2:]} <= {"contradiction"}
    assert all(set(line["data"]) == {"first", "second"} for line in report["risks"][2:])
    assert len(report["risks"]) == 2 + new
    assert report | {"risks": first["risks"]} == first
    steps = _steps(desk, "twice")
    assert len(steps["refused"]) == refused
    [step] = [one for one in steps["steps"] if one["step"] == "join"]
    assert (step["found"], step["new"]) == (len(found) - refused, new)


# T4.30
@pytest.mark.parametrize(
    "bad",
    [
        pytest.param(USELESS, id="no JSON"),
        pytest.param(GOOD, id="a whole report"),
        pytest.param({TEXT: '{"contradictions": {}}'}, id="not a list"),
        pytest.param({TEXT: '{"contradictions": []}', FINISH: "length"}, id="cut"),
    ],
)
def test_if_the_second_look_fails_three_times_the_first_report_stays(
    bad: dict[str, Any], openrouter: Imitation, launch: Launch, desk: Path
) -> None:
    openrouter.plan = [GOOD, bad, bad, bad]
    assert launch("twice", "--spend") == 0
    assert len(openrouter.questions) == 4  # it is not asked for ever
    if bad is GOOD:  # it is told what was missing
        assert "contradictions" in openrouter.questions[-1]["messages"][-1]["content"]
    done = _done(desk, "twice")
    assert done["report"] == json.loads(GOOD[TEXT])
    assert "contradictions" in done["problem"]
    assert done["cost"] == pytest.approx(openrouter.bill)
    openrouter.plan = [GOOD, bad, {TEXT: json.dumps({"contradictions": [TWO_VALUES]})}]
    launch("twice", "--spend", tenders=(OTHER,))
    done = _done(desk, "twice", OTHER)
    assert (len(done["report"]["risks"]), done["problem"]) == (1, "")


# T4.30
def test_without_money_for_the_second_look_the_first_report_stays(
    openrouter: Imitation, launch: Launch, desk: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    settings = replace(read_settings(), report_calls=1)
    monkeypatch.setattr(run, "read_settings", lambda: settings)
    openrouter.plan = [GOOD]
    assert launch("twice", "--spend") == 0
    done = _done(desk, "twice")
    assert done["report"] == json.loads(GOOD[TEXT])
    assert "contradictions" in done["problem"]
    # If the money of all the runs is over, the run is not done, and it goes on another day.
    settings = replace(settings, report_calls=40)
    openrouter.plan = [GOOD, 402]
    assert launch("twice", "--spend", tenders=(OTHER,)) == 1
    enough = openrouter.bill + 0.001
    assert launch("twice", "--spend", tenders=(OTHER,), limit=enough) == 1
    assert not (desk / f"work/runs/twice/{OTHER}.1.json").exists()


TWO_VERSIONS = (KEYS.parents[1] / "tests/fixtures/two_versions.txt").read_text(encoding="utf-8")
ONE = json.dumps({"contradictions": [TWO_VALUES]})
LAST = {"step": "the last version is used", "given": 2}


# T5.22
def test_if_the_model_corrects_itself_in_the_same_answer_the_last_version_is_used(
    openrouter: Imitation, launch: Launch, desk: Path
) -> None:
    """The real answer of the rehearsal: two warnings without a place, and then the good one."""
    openrouter.plan = [GOOD, {TEXT: TWO_VERSIONS}]
    assert launch("twice", "--spend") == 0
    assert len(openrouter.questions) == 2, "what was already paid is not asked again"
    done, steps = _done(desk, "twice"), _steps(desk, "twice")
    [warning] = done["report"]["risks"]
    assert (done["problem"], steps["refused"]) == ("", [])
    assert "340.211,76" in warning["data"]["first"]
    assert [place["page"] for place in warning["where"]] == [12, 8]
    assert LAST in steps["steps"]


# T5.22
def test_the_last_version_of_a_whole_report_is_used_too(
    openrouter: Imitation, launch: Launch, desk: Path
) -> None:
    first = json.dumps(KEY | {"requirements": [], "absent": []})
    openrouter.plan = [{TEXT: f"{first}\n\nCorrected:\n\n{GOOD[TEXT]}"}]
    assert launch("whole", "--spend") == 0
    assert _done(desk, "whole")["report"] == json.loads(GOOD[TEXT])
    assert LAST in _steps(desk, "whole")["steps"]


# T5.22
@pytest.mark.parametrize(
    "last",
    [
        pytest.param(ONE[:-20], id="cut"),
        pytest.param('{"contradictions": "none"}', id="without its list"),
        pytest.param("The place {page 3} was wrong.", id="it is not JSON"),
    ],
)
def test_if_the_last_version_is_broken_it_is_asked_again(
    last: str, openrouter: Imitation, launch: Launch, desk: Path
) -> None:
    """The model did not want the first one any more, so it is not used in its place."""
    openrouter.plan = [GOOD, {TEXT: f"{ONE}\n\nCorrected:\n\n{last}"}]
    openrouter.plan.append({TEXT: json.dumps({"contradictions": []})})
    assert launch("twice", "--spend") == 0
    assert len(openrouter.questions) == 3
    assert _done(desk, "twice")["report"]["risks"] == []


# T5.22
@pytest.mark.parametrize(
    "text",
    [
        pytest.param(ONE, id="alone"),
        pytest.param(f"```json\n{ONE}\n```", id="in a block"),
        pytest.param(f"I found one.\n{ONE}\nThere are no more.", id="with words around it"),
    ],
)
def test_an_answer_with_one_version_is_read_as_always(
    text: str, openrouter: Imitation, launch: Launch, desk: Path
) -> None:
    openrouter.plan = [GOOD, {TEXT: text}]
    assert launch("twice", "--spend") == 0
    assert (len(openrouter.questions), len(_done(desk, "twice")["report"]["risks"])) == (2, 1)
    assert LAST["step"] not in [one["step"] for one in _steps(desk, "twice")["steps"]]


# T4.30
def test_a_first_look_that_was_paid_is_not_paid_again(
    openrouter: Imitation, launch: Launch, desk: Path
) -> None:
    """Also when it was paid by the way of only one call: the question is the same one."""
    openrouter.plan = [GOOD, GOOD]
    launch("whole", "--spend", times=2)
    shutil.copytree(desk / "work/answers/whole", desk / "work/answers/twice")
    openrouter.plan = [{TEXT: json.dumps({"contradictions": [TWO_VALUES]})}, 402]
    assert launch("twice", "--spend", times=2) == 1  # the money is over in the second one
    openrouter.plan = [{TEXT: json.dumps({"contradictions": [TWO_VALUES]})}]
    assert launch("twice", "--spend", times=2) == 0
    assert [_is_second(question) for question in openrouter.questions] == [False] * 2 + [True] * 3
    for time in (1, 2):
        assert len(_done(desk, "twice", time=time)["report"]["risks"]) == 1


CASE = json.loads((KEYS.parents[1] / "tests/fixtures/contracts.json").read_text())
PRACTICE_ONE, COMPANY, ANOTHER = CASE["tender"], "B00000001", "B00000002"
COMPARED = {
    TEXT: json.dumps(
        {"requirements": [{"requirement": 1, "asks": "other"}], "similar": list(range(1, 9))}
    )
}


@pytest.fixture
def cases(desk: Path) -> Callable[..., str]:
    """The file of the companies, with the real contracts of one and a made-up number."""
    shutil.copytree(desk / "pdf" / TENDER, desk / "pdf" / PRACTICE_ONE)

    def write(*tenders: str, companies: tuple[str, ...] = (COMPANY,)) -> str:
        about = {name: value for name, value in CASE.items() if name != "contracts"}
        # Each company has one contract less than the one before, so the questions are different.
        won = {nif: CASE["contracts"][: -n or None] for n, nif in enumerate(companies)}
        content = [about | {"tender": tender, "companies": won} for tender in tenders]
        (desk / "cases.json").write_text(json.dumps({"made by": made_by(), "cases": content}))
        return str(desk / "cases.json")

    return write


# T4.34
def test_a_practice_tender_is_read_and_its_company_gets_an_advice(
    openrouter: Imitation, launch: Launch, desk: Path, cases: Callable[..., str]
) -> None:
    more = ("--companies", cases(PRACTICE_ONE, companies=(COMPANY, ANOTHER)), "--spend")
    openrouter.plan = [GOOD, *[COMPARED] * 4]
    assert launch("whole", *more, tenders=(PRACTICE_ONE,)) == 0
    done = _done(desk, "whole", PRACTICE_ONE)
    assert done["report"] == KEY | {"absent": ABSENT}
    assert set(done["companies"]) == {COMPANY, ANOTHER}
    for one in done["companies"].values():
        assert one["advice"] == {"": BID}
        assert one["similar"]
        assert [check["requirement"] for check in one["checks"]] == [0, 1]
    assert (done["problem"], done["cost"]) == ("", pytest.approx(openrouter.bill))
    assert [line["what"] for line in done["always"]] == [PURPOSE, PLAN]  # D-085, D-086
    # The model cannot know which company it is, nor which buyers paid it.
    asked = [json.dumps(q, ensure_ascii=False) for q in openrouter.questions]
    buyers = {contract["buyer_name"] for contract in CASE["contracts"]}
    for question in asked:
        assert not [name for name in (COMPANY, ANOTHER, *buyers) if name in question]
    assert len(set(asked)) == 5  # the report, and each company twice
    assert "Palau de la Música" in asked[1]
    assert launch("whole", *more, tenders=(PRACTICE_ONE,)) == 0
    assert len(openrouter.questions) == 5


# T4.34
@pytest.mark.parametrize("failure", ["useless", "limit"])
def test_if_the_company_fails_the_report_that_was_paid_stays(
    failure: str,
    openrouter: Imitation,
    launch: Launch,
    desk: Path,
    cases: Callable[..., str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    if failure == "limit":
        settings = replace(read_settings(), report_calls=1)
        monkeypatch.setattr(run, "read_settings", lambda: settings)
    openrouter.plan = [GOOD, *[USELESS] * 3]
    launch("whole", "--companies", cases(PRACTICE_ONE), "--spend", tenders=(PRACTICE_ONE,))
    done = _done(desk, "whole", PRACTICE_ONE)
    assert done["report"] == KEY | {"absent": ABSENT}
    assert "company" in done["problem"]
    advised = [one["advice"] for one in done["companies"].values()]
    # The company that waits for its advice is told, so it does not leave the figures (D-077).
    assert advised == [{} if failure == "limit" else {"": NOT_ENOUGH}]
    assert len(openrouter.questions) == (1 if failure == "limit" else 4)


# T4.34
def test_when_all_the_money_is_spent_the_company_waits_for_another_day(
    openrouter: Imitation, launch: Launch, desk: Path, cases: Callable[..., str]
) -> None:
    """The run is not done, so it goes on later with the report that was already paid."""
    more = ("--companies", cases(PRACTICE_ONE), "--spend")
    openrouter.plan = [GOOD, 402]
    assert launch("whole", *more, tenders=(PRACTICE_ONE,)) == 1
    assert not (desk / f"work/runs/whole/{PRACTICE_ONE}.1.json").exists()
    # The same with the limit of all the runs: there is only enough for the report.
    openrouter.questions.clear()
    enough = openrouter.bill + 0.001
    assert launch("whole", *more, tenders=(PRACTICE_ONE,), limit=enough) == 1
    assert openrouter.questions == []
    assert not (desk / f"work/runs/whole/{PRACTICE_ONE}.1.json").exists()
    openrouter.plan = [COMPARED, COMPARED]
    assert launch("whole", *more, tenders=(PRACTICE_ONE,)) == 0
    assert len(openrouter.questions) == 2


# T4.34
def test_a_tender_that_could_not_be_read_has_no_advice(
    openrouter: Imitation, launch: Launch, desk: Path, cases: Callable[..., str]
) -> None:
    """An empty report asks for nothing, and "bid" would come out of it."""
    openrouter.plan = [USELESS] * 3
    launch("whole", "--companies", cases(PRACTICE_ONE), "--spend", tenders=(PRACTICE_ONE,))
    done = _done(desk, "whole", PRACTICE_ONE)
    assert done["problem"].startswith("ReportError")
    assert [one["advice"] for one in done["companies"].values()] == [{}]
    assert len(openrouter.questions) == 3


def _groups() -> dict[str, str]:
    with (KEYS.parent / "tenders.csv").open() as file:
        return {row["tender"]: row["group"] for row in csv.DictReader(file)}


# T4.34
def test_only_the_practice_tenders_can_be_read_with_a_company(
    openrouter: Imitation,
    launch: Launch,
    cases: Callable[..., str],
    capsys: pytest.CaptureFixture[str],
) -> None:
    """The others are closed until the end (D-078), and the exam is never read here. The five of
    the rehearsal have their key, so they are open too (D-100)."""
    allowed = {*practice(), *rehearsal()}
    groups = _groups()
    assert (len(practice()), len(allowed)) == (43, 48)
    assert {groups[tender] for tender in allowed} == {"automatic"}
    for tender in sorted(set(groups) - allowed):
        with pytest.raises(ValueError, match="not one of the practice tenders"):
            launch("whole", "--companies", cases(PRACTICE_ONE, tender), "--spend")
    # Without the companies a practice tender has no key, and with them a key is not used.
    with pytest.raises(SystemExit):
        launch("whole", "--spend", tenders=(PRACTICE_ONE,))
    with pytest.raises(SystemExit):
        launch("whole", "--companies", cases(PRACTICE_ONE), "--spend", tenders=(TENDER,))
    assert "invalid choice" in capsys.readouterr().err
    assert openrouter.questions == []


# T4.34
def test_the_tenders_of_the_excluded_companies_can_be_read(cases: Callable[..., str]) -> None:
    """They are for practice too (D-084)."""
    tenders = {one.tender for one in read_excluded()}
    assert set(read_cases(Path(cases(*tenders)))) == tenders


# T5.21
def test_the_rehearsal_has_the_five_tenders_that_were_drawn() -> None:
    """Nobody can change one for another that is easier: the draw can be done again."""
    drawn = sorted(
        (one for one, group in _groups().items() if group == "automatic" and one not in practice()),
        key=lambda one: sha256(f"D-076 {one}".encode()).hexdigest(),
    )
    assert rehearsal() == sorted(drawn[:5])


# T5.21
@pytest.mark.parametrize("missing", rehearsal())
def test_a_tender_of_the_rehearsal_is_not_read_before_its_key_is_written(
    missing: str,
    openrouter: Imitation,
    launch: Launch,
    cases: Callable[..., str],
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    written = tmp_path / "written"
    shutil.copytree(REHEARSAL, written)
    monkeypatch.setattr(companies, "REHEARSAL", written)
    assert set(read_cases(Path(cases(*rehearsal())))) == set(rehearsal())
    (written / f"{missing}.json").unlink()
    with pytest.raises(ValueError, match=f"{missing} is not one of the practice tenders"):
        launch("whole", "--companies", cases(PRACTICE_ONE, missing), "--spend")
    assert openrouter.questions == []


# T5.21
def test_the_rehearsal_goes_from_the_documents_to_its_marks(
    openrouter: Imitation, launch: Launch, cases: Callable[..., str], desk: Path
) -> None:
    """With the companies, and marked with its own keys. The development keys do not have it."""
    one = rehearsal()[0]
    shutil.copytree(desk / "pdf" / TENDER, desk / "pdf" / one)
    order = ("whole", "--companies", cases(one))
    assert launch(*order, "--spend", tenders=(one,)) == 0
    assert set(_done(desk, "whole", one)["companies"]) == {COMPANY}
    marks = [str(desk / "work/runs"), str(desk / "pdf"), "--verdicts", str(desk / "none.json")]
    assert score.main([*marks, "--keys", str(REHEARSAL)]) == 0
    summary = json.loads((desk / "work/runs/whole.score.json").read_text())
    assert (summary["runs"], summary["tenders"]) == (1, 1)
    # The figures of development cannot get one of these by mistake.
    with pytest.raises(FileNotFoundError, match=one):
        score.main(marks)


# T4.34
def test_the_practice_tenders_are_the_ones_of_the_decision() -> None:
    text = (KEYS.parents[1] / "docs/decisions.md").read_text(encoding="utf-8")
    decision = text[text.index("## D-078") : text.index("## D-079")]
    drawn = set(re.findall(r"\b\d{8}\b", decision))
    assert set(practice()) == drawn
