"""The reinforced single agent, the second rival of the team (D-090). It pays for nothing."""

import json
import random
from collections.abc import Callable
from copy import deepcopy
from pathlib import Path
from typing import Any

import pytest

from evaluation import run, score
from evaluation.keys import KEYS, KINDS, read_key
from evaluation.reinforced import PAIRS, join
from tests.client.imitation import Imitation
from tests.evaluation.test_run import (
    ABSENT,
    COMPANY,
    COMPARED,
    EVERY_PAGE,
    KEY,
    PRACTICE_ONE,
    SENT,
    TENDER,
    TEXT,
    USELESS,
    VALUE,
    Launch,
    _marks,
    cases,
    desk,
    launch,
    openrouter,
)
from tests.team.agents import FIRST, INSTRUCTIONS, SECOND

__all__ = ["cases", "desk", "launch", "openrouter"]  # the fixtures of the other file
REAL = {path.stem: read_key(path) for path in sorted(KEYS.glob("*.json"))}

# The only two lines of the 399 that are taken for the same one: two documents of the same envelope,
# asked for in the same page. One of them is lost if each reading saw only one.
TAKEN_FOR_ANOTHER = {
    "21026894": {"Proof of the economic solvency", "Proof of the technical solvency"}
}


def _says(content: dict[str, Any]) -> dict[str, Any]:
    return {TEXT: json.dumps(content, ensure_ascii=False)}


ONE = KEY | {"requirements": [VALUE], "risks": [FIRST], "absent": [*ABSENT, "registration"]}
OTHER = KEY | {"requirements": [VALUE, SENT], "risks": [FIRST, SECOND], "absent": ABSENT}
NO_MORE = _says({"contradictions": []})
READINGS = [_says(ONE), NO_MORE, _says(OTHER), NO_MORE]
LOST = [USELESS] * 3
ALL_GOOD = _says({"checked": []})
SECOND_IS_WRONG = _says(
    {"checked": [{"number": 2, "wrong": True, "why": "It is not", "where": SECOND["where"][0]}]}
)


def _done(desk: Path, way: str, tender: str = TENDER, time: int = 1) -> dict[str, Any]:
    path = desk / f"work/runs/{way}/{tender}.{time}.json"
    content: dict[str, Any] = json.loads(path.read_text())
    return content


# T5.19
@pytest.mark.parametrize("tender", REAL)
def test_what_any_reading_says_is_once_in_the_report(tender: str) -> None:
    """With the lines of a real key, shared out between two readings in ten ways."""
    key = {
        part: [
            {name: line[name] for name in line if name != "level"} for line in REAL[tender][part]
        ]
        for part in KINDS
    }
    for seed in range(10):
        chance = random.Random(seed)  # noqa: S311
        readings: list[dict[str, Any]] = [{"absent": ["team"]}, {"absent": ["team", "guarantee"]}]
        for part, lines in key.items():
            who = [chance.choice(((0,), (1,), (0, 1))) for _ in lines]
            for number, reading in enumerate(readings):
                reading[part] = [
                    line for line, one in zip(lines, who, strict=True) if number in one
                ]
        before = deepcopy(readings)
        report = join(readings)
        for part, lines in key.items():
            got = [json.dumps(line) for line in report.lists[part]]
            assert len(got) == len(set(got))
            assert set(got) <= {json.dumps(line) for line in lines}
            lost = [line["what"] for line in lines if json.dumps(line) not in got]
            assert not lost or (len(lost) == 1 and set(lost) <= TAKEN_FOR_ANOTHER[tender])
        assert report.absent == ["team"]  # only what neither of them found
        assert readings == before


# T5.19
@pytest.mark.parametrize("tender", REAL)
def test_another_figure_lot_or_page_is_another_line(tender: str) -> None:
    """What one of the readings says in another way is for the person to see."""
    tried = 0
    for part in KINDS:
        for line in REAL[tender][part]:
            for changed in _changed(line):
                readings: list[dict[str, Any]] = [
                    {name: [] for name in KINDS} | {"absent": []} for _ in range(2)
                ]
                readings[0][part], readings[1][part] = [line], [changed]
                assert join(readings).lists[part] == [line, changed]
                tried += 1
    assert tried


# T5.19
def test_two_lines_of_one_reading_are_not_the_same_line_of_the_other() -> None:
    """It wrote two, so there can be two. The joined report must not have fewer than it."""
    nothing: dict[str, Any] = {name: [] for name in KINDS} | {"absent": []}
    again = VALUE | {"condition": "Joint bids"}
    readings = [nothing | {"requirements": [VALUE]}, nothing | {"requirements": [VALUE, again]}]
    assert join(readings).lists["requirements"] == [VALUE, again]


def _changed(line: dict[str, Any]) -> list[dict[str, Any]]:
    moved = [place | {"page": place["page"] + 500} for place in line["where"]]
    found = [line | {"lot": "77"}, line | {"kind": "another kind"}]
    if not any(character.isdigit() for character in json.dumps(line["data"])):
        found.append(line | {"where": moved})
    for name, value in line["data"].items():
        if str(value)[:1].isdigit():
            found.append(line | {"data": line["data"] | {name: f"7{value}"}})
    return found


# T5.20
def test_it_only_pays_for_its_reviewer_and_everything_is_counted(
    openrouter: Imitation, launch: Launch, desk: Path
) -> None:
    openrouter.plan = [*READINGS]
    assert launch("twice", "--spend", times=2) == 0
    openrouter.plan = [SECOND_IS_WRONG]
    assert launch("reinforced", "--spend") == 0
    assert len(openrouter.questions) == len(READINGS) + 1
    [task, question] = openrouter.questions[-1]["messages"]
    assert task["content"] == INSTRUCTIONS["review"]  # the same one as the team
    pages, warnings = question["content"].split("# The warnings")
    assert _marks(pages) == EVERY_PAGE
    assert [json.loads(line)["what"] for line in warnings.split("\n") if line] == [
        FIRST["what"],
        SECOND["what"],
    ]
    done = _done(desk, "reinforced")
    assert done["report"] == OTHER | {"risks": [FIRST]}
    assert [line["what"] for line in done["dropped"]] == [SECOND["what"]]
    assert (done["problem"], done["missing"]) == ("", [])
    assert done["cost"] == pytest.approx(openrouter.bill)
    readings = [_done(desk, "twice", time=time) for time in (1, 2)]
    assert done["elapsed"] >= max(one["elapsed"] for one in readings) > 0
    assert done["seconds"] > sum(one["seconds"] for one in readings)

    order = [str(desk / "work/runs"), str(desk / "pdf"), "--keys", str(desk / "keys")]
    assert score.main([*order, "--verdicts", str(desk / "none.json")]) == 0
    marks = json.loads((desk / "work/runs/reinforced.score.json").read_text())
    assert marks["marks"]["recall"]["mark"] == 1
    assert marks["cost per tender"] == pytest.approx(openrouter.bill)

    (desk / f"work/runs/reinforced/{TENDER}.1.json").unlink()
    assert launch("reinforced", "--spend") == 0
    assert len(openrouter.questions) == len(READINGS) + 1
    # How long it takes is only known if nothing had been paid before.
    assert _done(desk, "reinforced") == done | {
        "elapsed": None,
        "reading": done["reading"] | {"elapsed": None},
    }


# T5.20
def test_three_readings_give_three_different_pairs(
    openrouter: Imitation, launch: Launch, desk: Path
) -> None:
    said = [_says(KEY | {"requirements": [one], "absent": ABSENT}) for one in _three_lines()]
    openrouter.plan = [answer for one in said for answer in (one, NO_MORE)]
    assert launch("twice", "--spend", times=3) == 0
    assert launch("reinforced", "--spend", times=3) == 0
    assert len(openrouter.questions) == 6  # there are no warnings, so nobody has to check them
    pairs = [
        [line["what"] for line in _done(desk, "reinforced", time=time)["report"]["requirements"]]
        for time in PAIRS
    ]
    first, second, third = (line["what"] for line in _three_lines())
    assert pairs == [[first, second], [first, third], [second, third]]


def _three_lines() -> list[dict[str, Any]]:
    third = SENT | {"kind": "team", "what": "Another one"}
    return [VALUE, SENT, third]


# T5.20
@pytest.mark.parametrize(("done", "times"), [(0, 1), (1, 1), (2, 2), (3, 4)])
def test_without_its_readings_it_refuses_before_spending(
    done: int, times: int, openrouter: Imitation, launch: Launch, capsys: pytest.CaptureFixture[str]
) -> None:
    openrouter.plan = [*READINGS, *READINGS]
    if done:
        launch("twice", "--spend", times=done)
    openrouter.questions.clear()
    with pytest.raises(SystemExit):
        launch("reinforced", "--spend", times=times)
    assert openrouter.questions == []
    said = capsys.readouterr().err
    assert ("three readings only give 3 pairs" if times > 3 else "not done") in said


# T5.20
@pytest.mark.parametrize("which", [0, 1])
def test_if_one_reading_failed_the_other_one_is_used_and_it_is_told(
    which: int, openrouter: Imitation, launch: Launch, desk: Path
) -> None:
    good = [_says(OTHER), NO_MORE]
    openrouter.plan = [*[USELESS] * 3, *good] if which == 0 else [*good, *[USELESS] * 3]
    launch("twice", "--spend", times=2)
    openrouter.plan = [ALL_GOOD]
    launch("reinforced", "--spend")
    done = _done(desk, "reinforced")
    assert done["report"] == OTHER
    assert "ReportError" in done["problem"]
    assert done["missing"] == ["second reading"]
    assert done["cost"] == pytest.approx(openrouter.bill)  # what failed was paid too


# T5.20
@pytest.mark.parametrize(
    ("first", "second", "missing"),
    [
        ([LOST], [OTHER, NO_MORE], ["second reading"]),
        ([ONE, LOST], [OTHER, NO_MORE], ["second look at the contradictions"]),
        ([ONE, NO_MORE], [OTHER, LOST], ["second look at the contradictions"]),
        ([ONE, LOST], [OTHER, LOST], ["contradictions"]),
        ([OTHER, LOST], [LOST], ["contradictions", "second reading"]),
        ([ONE, NO_MORE], [OTHER, NO_MORE], []),
    ],
)
def test_the_person_is_told_what_was_not_looked_at_twice(
    first: list[Any],
    second: list[Any],
    missing: list[str],
    openrouter: Imitation,
    launch: Launch,
    desk: Path,
) -> None:
    for said in (*first, *second):
        openrouter.plan += said if said is LOST else [said if TEXT in said else _says(said)]
    launch("twice", "--spend", times=2)
    openrouter.plan = [ALL_GOOD]
    launch("reinforced", "--spend")
    done = _done(desk, "reinforced")
    assert done["report"] == OTHER
    assert done["missing"] == missing
    assert all(name in done["problem"] for name in missing if name == "contradictions")


# T5.20
def test_if_its_reviewer_fails_all_the_warnings_stay_and_it_is_told(
    openrouter: Imitation, launch: Launch, desk: Path
) -> None:
    openrouter.plan = [*READINGS]
    launch("twice", "--spend", times=2)
    openrouter.plan = [USELESS] * 3
    launch("reinforced", "--spend")
    done = _done(desk, "reinforced")
    assert done["report"]["risks"] == [FIRST, SECOND]
    assert done["missing"] == ["review"]
    assert "review" in done["problem"]


# T5.20
def test_if_both_readings_failed_no_company_gets_an_advice(
    openrouter: Imitation, launch: Launch, desk: Path, cases: Callable[..., str]
) -> None:
    """An empty report asks for nothing, and "bid" would come out of it."""
    more = ("--companies", cases(PRACTICE_ONE), "--spend")
    openrouter.plan = [USELESS] * 6
    launch("twice", *more, times=2, tenders=(PRACTICE_ONE,))
    launch("reinforced", *more, tenders=(PRACTICE_ONE,))
    done = _done(desk, "reinforced", PRACTICE_ONE)
    assert done["problem"].startswith("ReportError")
    assert done["companies"] == {COMPANY: {"advice": {}}}
    assert len(openrouter.questions) == 6


# T5.20
def test_the_companies_of_the_single_agent_are_not_in_its_bill(
    openrouter: Imitation, launch: Launch, desk: Path, cases: Callable[..., str]
) -> None:
    """It compares the company once, with its own report. The other two times are not its own."""
    more = ("--companies", cases(PRACTICE_ONE), "--spend")
    first, second = READINGS[:2], READINGS[2:]
    openrouter.plan = [*first, COMPARED, COMPARED, *second, COMPARED, COMPARED]
    launch("twice", *more, times=2, tenders=(PRACTICE_ONE,))
    before = openrouter.bill
    openrouter.plan = [ALL_GOOD, COMPARED, COMPARED]
    launch("reinforced", *more, tenders=(PRACTICE_ONE,))
    done = _done(desk, "reinforced", PRACTICE_ONE)
    readings = 0.0
    for time in (1, 2):
        path = desk / f"work/runs/twice/traces/{PRACTICE_ONE}.{time}.json"
        steps = json.loads(path.read_text())["steps"]
        readings += sum(s["cost"] for s in steps if s["step"] in ("report", "contradictions"))
    assert 0 < readings < before
    assert done["cost"] == pytest.approx(openrouter.bill - before + readings)
    assert done["companies"][COMPANY]["advice"]
    assert run.READING == "twice"
