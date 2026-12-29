"""Measures a system: its marks in every tender, with their intervals and what they cost.

Usage: python -m evaluation.score RUNS PDF_FOLDER [--keys FOLDER] [--verdicts FILE...]

RUNS has a folder for each system, and in it a file for each tender and repetition, such as
`single/20846195.1.json`. The doubts that nobody has settled are written next to the runs. If
there are several files of verdicts, the first one wins, so what a person says goes before what a
judge says (D-064).
"""

import argparse
import json
import math
import sys
from collections import Counter, defaultdict
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from difflib import SequenceMatcher
from functools import cache
from itertools import product
from operator import itemgetter
from pathlib import Path
from typing import Any

import numpy as np

from evaluation.grade import (
    ANSWERS,
    RIGHT,
    SAME,
    SAME_AS,
    WRONG,
    Doubt,
    Graded,
    Mark,
    Settle,
    grade,
    how_far,
    on_its_page,
    same_thing,
)
from evaluation.keys import KEYS, KINDS, Line, Pages, read_key
from tender_agents.apart import pages_of
from tender_agents.quotes import pieces

VERDICTS = Path(__file__).with_name("verdicts.json")
QUESTION_KEY = ("what", "data", "where")
SHARED = 8  # words in a row
PERSON, UNSURE = "a person", "unsure"
SAMPLES = 10_000
SAME_QUESTION = ("tender", "list", "question", "datum", "key")
SAID = ("kind", "lot", "what", "data", "where")
LEAST_PRECISION, LEAST_CITATIONS, MOST_COST = 0.85, 0.95, 0.03  # D-011 and D-020
DECIDE = ("recall", "serious risks")  # either of them can win, so each one has half of the 5 %
SURE = 97.5  # D-072
SURE_IN_TWO_LOOKS = 98.75  # two chances of a lucky win, the exam and the tie-break (D-101)
MORE_MISSED = 1 / 20  # of the tenders: one of the 20 of the exam (D-093)


@dataclass
class Run:
    """One report of one tender, already marked. Each figure is what it got, out of how much."""

    tender: str
    repetition: str
    got: dict[str, tuple[float, float]] = field(default_factory=dict)
    seen: tuple[bool, ...] = ()
    doubts: int = 0
    mistakes: list[dict[str, Any]] = field(default_factory=list)
    cost: float = 0.0
    seconds: float = 0.0


def settled(verdicts: dict[str, dict[str, Any]]) -> Settle:
    """The answer to a doubt, or to another one that asks the same with other words."""

    def answer(doubt: Doubt) -> str | None:
        verdict = verdict_of(doubt, verdicts)
        if verdict is None:
            return None
        if verdict["answer"] == SAME and verdict.get("line"):
            return f"{SAME_AS}{verdict['line']}"
        return str(verdict["answer"])

    return answer


def verdict_of(doubt: Doubt, verdicts: dict[str, dict[str, Any]]) -> dict[str, Any] | None:
    name = doubt.id if doubt.id in verdicts else already_asked(doubt, verdicts)
    return verdicts[name] if name else None


def already_asked(doubt: Doubt, questions: dict[str, dict[str, Any]]) -> str | None:
    """The question that asks the same as this doubt."""
    mine = as_question(doubt)
    for name, other in questions.items():
        if all(mine[one] == other[one] for one in SAME_QUESTION) and same_thing(
            mine["said"], other["said"]
        ):
            return name
    return None


def to_look_again(verdicts: dict[str, dict[str, Any]], keys: Path) -> dict[str, dict[str, Any]]:
    """The lines that were left out, and have the same sentence as a line of the key of today.

    An answer is about the key as it was. When a line is added to it, the old answers would still
    say that the line is missing, or that it does not count (E-041).
    """
    found = {}
    for name, verdict in verdicts.items():
        path = keys / f"{verdict['tender']}.json"
        if verdict["question"] != "line" or verdict["answer"] == SAME or not path.exists():
            continue
        said = verdict["said"]["where"]
        alike = [(_shared(said, line["where"]), line) for line in read_key(path)[verdict["list"]]]
        words, best = max(alike, key=itemgetter(0), default=(0, None))
        if best and words:
            found[name] = verdict | {"key": {part: best[part] for part in QUESTION_KEY}}
    return found


def _shared(some: list[dict[str, Any]], others: list[dict[str, Any]]) -> int:
    """The most words in a row that two sentences of the same page share.

    Fewer than eight do not count, unless one of the sentences is whole in the other.
    """
    most = 0
    for one, other in product(some, others):
        if (one["document"], one["page"]) == (other["document"], other["page"]):
            first, second = pieces(one["quote"]), pieces(other["quote"])
            shared = SequenceMatcher(None, first, second).find_longest_match().size
            if shared >= min(len(first), len(second), SHARED):
                most = max(most, shared)
    return most


def assuming(settle: Settle, best: bool) -> Settle:
    """The data without an answer are all right, or all wrong. The lines are still open."""

    def answer(doubt: Doubt) -> str | None:
        known = settle(doubt)
        if known is None and doubt.question == "datum":
            return RIGHT if best else WRONG
        return known

    return answer


def _most(marks: Sequence[tuple[float, float]], lines: int) -> tuple[float, float]:
    """The most that some lines of the key can get, if each open line goes to the best place.

    A line in doubt can be the same as any line of the key, not only as the one that looks like
    it (E-039).
    """
    left = sorted((total - got for got, total in marks), reverse=True)
    return sum(got for got, _ in marks) + sum(left[:lines]), sum(total for _, total in marks)


def _precision(graded: Graded, best: bool | None) -> tuple[float, float]:
    """Its worst is that each open line has a mistake about something that was right."""
    lines = len(graded.doubts) if best is not None else 0  # the data have an answer
    true, false = graded.true, graded.false
    if best:
        return true + lines, true + lines + false
    spoiled = min(true, lines)
    return true - spoiled, true + false + lines - spoiled


def mark_run(
    tender: str,
    repetition: str,
    run: dict[str, Any],
    key: dict[str, Any],
    pages: Pages,
    settle: Settle,
    best: bool | None = None,
) -> Run:
    """The marks of a report. With `best`, the highest or the lowest that it can end with."""
    if best is not None:
        settle = assuming(settle, best)
    report = run["report"]
    lists: dict[str, Graded] = {
        part: grade(tender, part, key[part], report.get(part, []), settle, pages) for part in KINDS
    }
    result = Run(tender, repetition, cost=run["cost"], seconds=run["seconds"])
    result.doubts = sum(len(one.doubts) for one in lists.values())
    result.mistakes = [
        _mistake(tender, repetition, part, mark)
        for part, graded in lists.items()
        for mark in graded.marks
        if mark.value < 1
    ]
    result.seen = tuple(mark.seen for mark in lists["requirements"].marks)

    def lines_of(part: str, wanted: Callable[[Line], bool] = lambda _: True) -> tuple[float, float]:
        marks = [(mark.value, 1.0) for mark in lists[part].marks if wanted(mark.line)]
        return _most(marks, len(lists[part].doubts) if best else 0)

    def whole(wrong: Callable[[Mark], bool]) -> tuple[float, float]:
        """One tender, if none of what leaves a company out is wrong (D-074)."""
        marks = [m for m in lists["requirements"].marks if m.line["kind"] != "guarantee"]
        open_lines = len(lists["requirements"].doubts) if best else 0
        return float(sum(map(wrong, marks)) <= open_lines), 1.0

    prices = [
        (sum(state == RIGHT for state in mark.data.values()), len(mark.line["data"]))
        for mark in lists["price"].marks
    ]
    places = [place for part in KINDS for line in report.get(part, []) for place in line["where"]]
    nowhere = sum(not line["where"] for part in KINDS for line in report.get(part, []))
    absent = set(KINDS["requirements"]) - {line["kind"] for line in key["requirements"]}
    said = set(report.get("absent", []))
    result.got = {
        "recall": lines_of("requirements"),
        "recall of what leaves out": lines_of(
            "requirements", lambda line: line["kind"] != "guarantee"
        ),
        "tenders with nothing missed": whole(lambda mark: not mark.seen),
        "tenders with all of it right": whole(lambda mark: mark.value < 1),
        "precision": _precision(lists["requirements"], best),
        "citations": (sum(on_its_page(place, pages) for place in places), len(places) + nowhere),
        "serious risks": lines_of("risks", lambda line: line.get("level") != "minor"),
        "minor risks": lines_of("risks", lambda line: line.get("level") == "minor"),
        "true risks": _precision(lists["risks"], best),
        "price": _most(prices, len(lists["price"].doubts) if best else 0),
        "documents": lines_of("documents"),
        "abstention": (len(absent & said), len(absent | said)),  # saying that all is absent fails
    }
    return result


def _mistake(tender: str, repetition: str, part: str, mark: Mark) -> dict[str, Any]:
    """A row of the annex of mistakes (section 4 of the guide)."""
    return {
        "tender": tender,
        "repetition": repetition,
        "list": part,
        "what": mark.line["what"],
        "mark": round(mark.value, 3),
        "the document says": mark.line["data"],
        "the report says": [line["data"] for line in mark.said],
        "not right": {name: state for name, state in mark.data.items() if state != RIGHT},
        "how far": {
            name: how_far(str(mark.line["data"][name]), str(line["data"][name]))
            for line in mark.said
            for name, state in mark.data.items()
            if state == WRONG and name in line["data"]
        },
        "where": [[place["document"], place["page"]] for place in mark.line["where"]],
    }


def _by_tender(runs: Sequence[Run], name: str) -> tuple[np.ndarray, np.ndarray]:
    """What each tender got and out of how much: the mean of its readings.

    So a tender of the exam, read three times, is worth the same as one of the tie-break (D-101).
    """
    table: dict[str, np.ndarray] = defaultdict(lambda: np.zeros(2))
    times = Counter(run.tender for run in runs)
    for run in runs:
        table[run.tender] += np.array(run.got[name]) / times[run.tender]
    both = np.array([table[tender] for tender in sorted(table)])
    return both[:, 0], both[:, 1]


def _mean_cost(runs: Sequence[Run]) -> float:
    """Of the tenders, each one with the mean of its readings (D-101)."""
    costs: dict[str, list[float]] = defaultdict(list)
    for run in runs:
        costs[run.tender].append(run.cost)
    return float(np.mean([np.mean(each) for each in costs.values()]))


def share(runs: Sequence[Run], name: str) -> float:
    """Every line is worth the same, whatever its tender is (D-059)."""
    got, total = _by_tender(runs, name)
    return float(got.sum() / total.sum()) if total.sum() else float("nan")


def interval(
    runs: Sequence[Run], name: str, other: Sequence[Run] | None = None, sure: float = 95
) -> tuple[float, float]:
    """Choosing tenders at random. With another system, the interval of the difference."""
    got, total = _by_tender(runs, name)
    if not total.sum():
        return math.nan, math.nan  # nothing to measure is neither better nor worse
    pick = np.random.default_rng(20261224).integers(0, len(got), (SAMPLES, len(got)))
    with np.errstate(invalid="ignore", divide="ignore"):
        values = got[pick].sum(1) / total[pick].sum(1)
        if other is not None:
            theirs, out_of = _by_tender(other, name)
            values = values - theirs[pick].sum(1) / out_of[pick].sum(1)
    low, high = np.nanpercentile(values, [(100 - sure) / 2, (100 + sure) / 2])
    return float(low), float(high)


def stability(runs: Sequence[Run]) -> float:
    """The share of the requirements that are seen in all the repetitions, or in none."""
    seen: dict[str, list[tuple[bool, ...]]] = defaultdict(list)
    for run in runs:
        seen[run.tender].append(run.seen)
    always = [len(set(states)) == 1 for each in seen.values() for states in zip(*each, strict=True)]
    return sum(always) / len(always)


def is_better(new: Sequence[Run], old: Sequence[Run], sure: float = SURE) -> dict[str, bool]:
    """The rule to accept a version (section 9 of the protocol). All of it has to be true."""
    if {(r.tender, r.repetition) for r in new} != {(r.tender, r.repetition) for r in old}:
        raise ValueError("the two systems have to read the same tenders, the same times")
    if left := sum(run.doubts for run in [*new, *old]):
        raise ValueError(f"nobody has won yet: {left} doubts have to be settled first")
    changes = [interval(new, name, old, sure) for name in DECIDE]
    _, false = interval(new, "true risks", old, sure)
    whole = "tenders with nothing missed"
    return {
        "clearly better": any(low > 0 for low, _ in changes),
        "nothing clearly worse": not any(high < 0 for _, high in changes),
        "no more false warnings": not false < 0,  # without any warning there is no number
        "no more tenders missed": share(old, whole) - share(new, whole) <= MORE_MISSED + 1e-9,
        "precision": share(new, "precision") >= LEAST_PRECISION,
        "citations": share(new, "citations") >= LEAST_CITATIONS,
        "cost": _mean_cost(new) <= MOST_COST + 1e-9,
    }


def with_tie_break(
    exam: dict[str, list[Run]], more: dict[str, list[Run]], new: str, old: str
) -> dict[str, list[Run]]:
    """The tenders of the exam and the ones that break the tie, together (D-101).

    Only after a tie: the new system lacks nothing but being clearly better. If it won, if it lost
    or if it does not reach a minimum, the exam has already answered.
    """
    rule = is_better(exam[new], exam[old], SURE_IN_TWO_LOOKS)
    if {name for name, good in rule.items() if not good} != {"clearly better"}:
        raise ValueError(f"the exam was not a tie between {new} and {old}: {rule}")
    if twice := {run.tender for run in exam[new]} & {run.tender for run in more[new]}:
        raise ValueError(f"these tenders are already in the exam: {sorted(twice)}")
    return {name: [*exam[name], *more[name]] for name in (new, old)}


def _answers(question: dict[str, Any]) -> list[str]:
    """A line cannot be the same as one of the key without saying which one."""
    known = question["key"] or question.get("line")
    return sorted(ANSWERS[question["question"]] - (set() if known else {SAME}))


def as_question(doubt: Doubt) -> dict[str, Any]:
    """What a person has to answer, with all that is needed to look for it in the document."""
    return {
        "tender": doubt.tender,
        "list": doubt.part,
        "question": doubt.question,
        "datum": doubt.datum,
        "said": {name: doubt.line[name] for name in SAID if name in doubt.line},
        "key": doubt.known and {name: doubt.known[name] for name in QUESTION_KEY},
        "answers": _answers({"question": doubt.question, "key": doubt.known}),
        "answer": None,
        "line": "",
        "why": "",
    }


def read_verdicts(*paths: Path) -> dict[str, dict[str, Any]]:
    """The answers of every file. If two of them have the same doubt, the first file wins."""
    verdicts: dict[str, dict[str, Any]] = {}
    for path in paths:
        content = json.loads(path.read_text()) if path.exists() else {}
        # What the judge does not know is still a doubt.
        known = {name: one for name, one in content.items() if one["answer"] != UNSURE}
        verdicts = known | verdicts
    for name, verdict in verdicts.items():
        if verdict["answer"] not in _answers(verdict) or not verdict["why"].strip():
            raise ValueError(f"{name}: it needs a reason, and one of these: {_answers(verdict)}")
    return verdicts


def read_runs(folder: Path) -> dict[tuple[str, str], dict[str, Any]]:
    """The reports of one system. Its files are called <tender>.<repetition>.json"""
    found = {}
    for path in sorted(folder.glob("*.json")):
        tender, repetition = path.stem.split(".")
        found[tender, repetition] = json.loads(path.read_text())
    counts = {tender: sum(t == tender for t, _ in found) for tender, _ in found}
    if len(set(counts.values())) != 1:
        raise ValueError(f"{folder}: every tender has to be read the same times: {counts}")
    return found


@cache
def _pages(folder: Path) -> Pages:
    """The documents are read once, and not once for each system and repetition."""
    return pages_of(folder)


NAMES = (
    "recall",
    "recall of what leaves out",
    "tenders with nothing missed",
    "tenders with all of it right",
    "precision",
    "citations",
    "serious risks",
    "minor risks",
    "true risks",
    "price",
    "documents",
    "abstention",
)


def measure(
    folder: Path, documents: Path, keys: Path, verdicts: dict[str, dict[str, Any]]
) -> tuple[dict[str, Any], dict[str, Any], list[Run]]:
    """The figures of a system, the doubts that are left, and its marks one by one."""
    settle = settled(verdicts)
    doubts: dict[str, Any] = {}
    by: Counter[str] = Counter()

    def ask(doubt: Doubt) -> str | None:
        answer = settle(doubt)
        if answer is None and not already_asked(doubt, doubts):
            doubts[doubt.id] = as_question(doubt)
        if verdict := verdict_of(doubt, verdicts):
            by[verdict.get("by", PERSON)] += 1
        return answer

    ways = {"now": (ask, None), "worst": (settle, False), "best": (settle, True)}
    marked: dict[str, list[Run]] = {way: [] for way in ways}
    for (tender, repetition), run in read_runs(folder).items():
        key, pages = read_key(keys / f"{tender}.json"), _pages(documents / tender)
        for way, (answer, best) in ways.items():
            marked[way].append(mark_run(tender, repetition, run, key, pages, answer, best))
    runs = marked["now"]
    figures: dict[str, Any] = {}
    for name in NAMES:
        low, high = share(marked["worst"], name), share(marked["best"], name)
        if math.isnan(share(runs, name)):
            figures[name] = None  # there was nothing to measure
        elif high - low > 1e-9:  # it is not a mark until its doubts are settled
            figures[name] = {"from": low, "to": high}
        else:
            figures[name] = {"mark": share(runs, name), "interval": interval(runs, name)}
    got, total = _by_tender(runs, "recall")
    summary = {
        "runs": len(runs),
        "tenders": len(got),
        "doubts": len(doubts),
        "settled by": dict(by),
        "marks": figures,
        "mean recall of the tenders": float(np.mean(got[total > 0] / total[total > 0])),
        "stability": stability(runs),
        "cost per tender": sum(run.cost for run in runs) / len(runs),
        "seconds per tender": sum(run.seconds for run in runs) / len(runs),
    }
    return summary, doubts, runs


def _as_text(mark: dict[str, Any] | None) -> str:
    if mark is None:
        return "nothing to measure"
    if "from" in mark:
        return f"from {mark['from']:.1%} to {mark['to']:.1%}, until its doubts are settled"
    low, high = mark["interval"]
    return f"{mark['mark']:.1%}, and 95 % of the times from {low:.1%} to {high:.1%}"


def main(arguments: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("runs", type=Path)
    parser.add_argument("documents", type=Path)
    parser.add_argument("--keys", type=Path, default=KEYS)
    parser.add_argument("--verdicts", type=Path, nargs="+", default=[VERDICTS])
    parser.add_argument("--winner", nargs=2, metavar=("NEW", "OLD"), help="apply the rule")
    parser.add_argument("--two-looks", action="store_true", help="a tie can be broken (D-101)")
    parser.add_argument(
        "--tie-break",
        nargs=3,
        type=Path,
        metavar=("RUNS", "DOCUMENTS", "KEYS"),
        help="the tenders that break a tie, to be judged together with the others (D-101)",
    )
    args = parser.parse_args(arguments)
    verdicts = read_verdicts(*args.verdicts)
    left: dict[str, Any] = {}
    marked: dict[str, list[Run]] = {}
    for folder in sorted(path for path in args.runs.iterdir() if path.is_dir()):
        summary, doubts, marked[folder.name] = measure(folder, args.documents, args.keys, verdicts)
        left |= doubts
        (args.runs / f"{folder.name}.score.json").write_text(json.dumps(summary, indent=1) + "\n")
        mistakes = [row for run in marked[folder.name] for row in run.mistakes]
        text = json.dumps(mistakes, indent=1, ensure_ascii=False)
        (args.runs / f"{folder.name}.mistakes.json").write_text(text + "\n")
        print(f"{folder.name}: {summary['runs']} runs, {summary['doubts']} doubts to settle")
        for who, many in summary["settled by"].items():
            print(f"  {many} settled by {who}")
        for name, mark in summary["marks"].items():
            print(f"  {name:28} {_as_text(mark)}")
        print(f"  cost {summary['cost per tender']:.4f} $, {summary['seconds per tender']:.0f} s")
    questions = dict(sorted(left.items(), key=lambda one: (one[1]["tender"], one[1]["list"])))
    text = json.dumps(questions, indent=1, ensure_ascii=False)
    (args.runs / "doubts.json").write_text(text + "\n")
    again = to_look_again(verdicts, args.keys)
    text = json.dumps(again, indent=1, ensure_ascii=False)
    (args.runs / "look_again.json").write_text(text + "\n")
    if again:
        print(f"{len(again)} answers leave out a sentence that the key has: see look_again.json")
    if args.winner:
        new, old = args.winner
        sure = SURE_IN_TWO_LOOKS if args.two_looks or args.tie_break else SURE
        if args.tie_break:
            runs, documents, keys = args.tie_break
            more = {one: measure(runs / one, documents, keys, verdicts)[2] for one in (new, old)}
            marked = with_tie_break(marked, more, new, old)
        rule = is_better(marked[new], marked[old], sure)
        print(f"{new} against {old}, {sure} % of the times")
        for name in DECIDE:
            low, high = interval(marked[new], name, marked[old], sure)
            print(f"  {name:21} from {low:+.1%} to {high:+.1%}")
        for name, good in rule.items():
            print(f"  {name:21} {'yes' if good else 'no'}")
        print(f"{new if all(rule.values()) else old} stays")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
