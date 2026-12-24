"""The single agent, from the documents to its mark, without paying anything."""

import csv
import json
import re
import shutil
from collections.abc import Callable, Iterator
from dataclasses import replace
from functools import cache
from itertools import pairwise
from pathlib import Path
from typing import Any

import pypdfium2 as pdfium
import pytest

from evaluation import run, score
from evaluation.keys import KEYS, KINDS, line_problems, pages_of, read_key
from tender_agents.pdf import read_pages
from tender_agents.quotes import pieces
from tender_agents.settings import read_settings
from tender_agents.single import MOST_TURNS, WAYS, groups, prompt, search
from tests.client.imitation import Imitation, running
from tests.documents.pages import ANNOUNCEMENT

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
    assert launch("whole", "--spend", tenders=(TENDER, OTHER), times=3, limit=0.009) == 1
    assert 0 < openrouter.bill <= 0.009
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
    openrouter.plan = [GOOD, USELESS, USELESS, GOOD]
    launch("whole", "--spend", times=3)
    assert len(openrouter.questions) == 4
    assert [bool(_done(desk, "whole", time=n)["problem"]) for n in (1, 2, 3)] == [
        False,
        True,
        False,
    ]


# T4.19
def test_when_too_many_runs_fail_everything_stops(openrouter: Imitation, launch: Launch) -> None:
    openrouter.always = {"primeintellect/flex": USELESS}
    assert launch("whole", "--spend", tenders=(TENDER, OTHER), times=5) == 1
    assert len(openrouter.questions) == 2 * (run.MOST_FAILURES + 1)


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
def test_a_useless_answer_has_one_more_chance_and_then_counts_as_zero(
    answer: dict[str, Any], why: str, openrouter: Imitation, launch: Launch, desk: Path
) -> None:
    openrouter.plan = [answer, GOOD, answer, answer]
    assert launch("whole", "--spend", times=2) == 0
    assert _done(desk, "whole")["problem"] == ""
    failed = _done(desk, "whole", time=2)
    assert why in failed["problem"]
    assert failed["cost"] == pytest.approx(openrouter.bill / 2)
    again = openrouter.questions[1]["messages"]
    assert again[-2] == {"role": "assistant", "content": answer[TEXT]}
    assert why in again[-1]["content"]  # it is told what was wrong
    # The one that failed is in the mean.
    order = [str(desk / "work/runs"), str(desk / "pdf"), "--keys", str(desk / "keys")]
    score.main([*order, "--verdicts", str(desk / "none.json")])
    summary = json.loads((desk / "work/runs/whole.score.json").read_text())
    assert (summary["runs"], summary["marks"]["recall"]["mark"]) == (2, 0.5)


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
    openrouter.plan = [{TEXT: None} | answer, USELESS]
    launch("whole", "--spend")
    assert "not JSON" in _done(desk, "whole")["problem"]
    assert len(openrouter.questions) == 2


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
    openrouter.plan = [{}, USELESS, USELESS]
    launch("groups", "--spend")
    done = _done(desk, "groups")
    assert done["report"]["requirements"] == KEY["requirements"]
    assert "lost" in done["problem"]
    assert "'administrative': [12, 13" in capsys.readouterr().out
    openrouter.plan = [USELESS] * 8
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
    told = prompt("report", "search", "notes", "join")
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
