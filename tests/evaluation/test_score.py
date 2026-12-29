"""The final mark of a system, and the rule that says which one wins."""

import copy
import json
import random
import shutil
from pathlib import Path
from typing import Any

import pypdfium2 as pdfium
import pytest

from evaluation import judge, score
from evaluation.grade import ANSWERS, SAME_AS, Doubt
from evaluation.keys import KEYS, KINDS, Pages, read_key
from evaluation.score import (
    SURE_IN_TWO_LOOKS,
    Run,
    interval,
    is_better,
    mark_run,
    settled,
    share,
    stability,
    with_tie_break,
)
from tender_agents.apart import DOCUMENTS, pages_of
from tests.documents.pages import ANNOUNCEMENT

REAL = {path.stem: read_key(path) for path in sorted(KEYS.glob("*.json"))}
NOBODY = settled({})
Report = dict[str, Any]


def _pages(key: Report) -> Pages:
    """The documents are not published (D-008). These have only the sentences that the key cites."""
    pages = {name: [""] * 200 for name in DOCUMENTS}
    for part in KINDS:
        for line in key[part]:
            for place in line["where"]:
                pages[place["document"]][place["page"] - 1] += f"\n{place['quote']}."
    return pages


def _mark(
    tender: str,
    report: Report,
    settle: Any = NOBODY,
    repetition: str = "1",
    best: bool | None = None,
) -> Run:
    run = {"report": report, "cost": 0.01, "seconds": 60}
    return mark_run(tender, repetition, run, REAL[tender], _pages(REAL[tender]), settle, best)


def _absent(key: Report) -> list[str]:
    return sorted(KINDS["requirements"] - {line["kind"] for line in key["requirements"]})


# T4.13
def test_the_perfect_report_gets_every_mark_of_the_protocol() -> None:
    runs = [_mark(tender, key | {"absent": _absent(key)}) for tender, key in REAL.items()]
    assert {name: share(runs, name) for name in score.NAMES} == dict.fromkeys(score.NAMES, 1.0)
    assert interval(runs, "recall") == (1.0, 1.0)
    assert sum(run.doubts for run in runs) == 0


# T4.14
def test_a_sentence_on_another_page_is_a_wrong_citation() -> None:
    report = copy.deepcopy(REAL["20846195"])
    places = [place for part in KINDS for line in report[part] for place in line["where"]]
    places[0]["page"] = 190
    places[1]["page"] = 999
    places[2]["quote"] = "una frase que nadie ha escrito"
    assert _mark("20846195", report).got["citations"] == (len(places) - 3, len(places))
    report["risks"][0]["where"] = []  # a line that does not say where it is
    got, total = _mark("20846195", report).got["citations"]
    assert total - got == 4


# T4.14
def test_what_is_not_asked_for_has_to_be_said_and_not_guessed() -> None:
    """20897374 does not ask for solvency (page 8), and has only two requirements."""
    key = REAL["20897374"]
    absent = _absent(key)
    asked = sorted(KINDS["requirements"] - set(absent))
    assert {"economic solvency", "technical solvency"} <= set(absent)

    def got(*said: str) -> float:
        right, total = _mark("20897374", key | {"absent": list(said)}).got["abstention"]
        return right / total

    assert got(*absent) == 1
    assert got() == 0
    assert got(*absent[1:]) == pytest.approx(1 - 1 / len(absent))
    assert got(*absent, *asked) < 1  # saying that nothing is asked for is not a way to win


# T4.14
def test_a_guarantee_does_not_leave_anybody_out() -> None:
    """The final guarantee of 20846195 is only asked of the winner."""
    needs = REAL["20846195"]["requirements"]
    for number, expected in ((13, 1), (0, 12 / 13)):  # the guarantee, and the turnover
        report = REAL["20846195"] | {"requirements": needs[:number] + needs[number + 1 :]}
        run = _mark("20846195", report)
        assert share([run], "recall") == pytest.approx(13 / 14)
        assert share([run], "recall of what leaves out") == pytest.approx(expected)


# T4.14
def test_a_tender_counts_only_if_nothing_that_leaves_out_is_missed() -> None:
    """What a company lives is the whole tender, and not each requirement (D-074)."""
    needs = REAL["20846195"]["requirements"]
    assert needs[13]["kind"] == "guarantee"
    wrong = copy.deepcopy(needs)
    wrong[0]["data"] = dict.fromkeys(wrong[0]["data"], "999.999")
    cases: list[tuple[list[Report], int, int]] = [
        (needs, 1, 1),
        (needs[:13], 1, 1),  # without the guarantee
        (needs[1:], 0, 0),  # one of thirteen is enough
        (wrong, 1, 0),  # it is seen, and its figures are wrong
        ([], 0, 0),
    ]
    for said, missed, right in cases:
        run = _mark("20846195", REAL["20846195"] | {"requirements": said}, lambda _: "wrong")
        got = [run.got[f"tenders with {name}"] for name in ("nothing missed", "all of it right")]
        assert got == [(missed, 1), (right, 1)]


# T4.14
def test_a_minor_risk_does_not_change_the_mark_of_the_serious_ones() -> None:
    """The example of D-058, with 21025398: four serious risks and a minor one."""
    key = REAL["21025398"]
    minor = [line for line in key["risks"] if line.get("level") == "minor"]
    serious = [line for line in key["risks"] if line.get("level") != "minor"]
    assert (len(serious), len(minor)) == (4, 1)
    without_one = _mark("21025398", key | {"risks": [*serious[1:], *minor]}).got
    assert (without_one["serious risks"], without_one["minor risks"]) == ((3, 4), (1, 1))
    without_minor = _mark("21025398", key | {"risks": serious}).got
    assert (without_minor["serious risks"], without_minor["minor risks"]) == ((4, 4), (0, 1))


# T4.14
def test_the_annex_says_how_far_each_wrong_figure_was() -> None:
    """20897195 asks for a coordinator with a degree and three years."""
    key = REAL["20897195"]
    report = copy.deepcopy(key)
    report["requirements"][3]["data"]["years"] = "5 años"
    (row,) = _mark("20897195", report, lambda _: "wrong").mistakes
    assert (row["mark"], row["not right"]) == (0.75, {"years": "wrong"})
    assert row["how far"] == {"years": pytest.approx(2 / 3, abs=0.001)}
    del report["requirements"][3]
    (row,) = _mark("20897195", report).mistakes
    assert (row["mark"], row["the report says"], row["how far"]) == (0, [], {})


# T4.14
def test_the_annex_gives_no_distance_between_two_standards() -> None:
    """20845616 asks for ISO/IEC 27017. The name of a standard is not an amount (E-071)."""
    key = REAL["20845616"]
    report = copy.deepcopy(key)
    (asked,) = [
        line for line in report["requirements"] if line["data"].get("standard") == "ISO/IEC 27017"
    ]
    asked["data"]["standard"] = "ISO/IEC 27018:2019"
    (row,) = _mark("20845616", report, lambda _: "wrong").mistakes
    assert (row["mark"], row["not right"]) == (0.5, {"standard": "wrong"})
    assert row["how far"] == {"standard": None}


def _spoiled(tender: str) -> Report:
    """A report with doubts of every kind."""
    report = copy.deepcopy(REAL[tender])
    for part in KINDS:
        for number, line in enumerate(report[part]):
            if number % 2:
                line["what"] = "Something else"
                line["where"][0]["page"] = 190
            else:
                line["data"] = {name: f"hasta {value}" for name, value in line["data"].items()}
    return report


# T4.15
@pytest.mark.parametrize("tender", ["20846195", "20897195", "21025398"])
def test_the_final_mark_is_inside_the_range_that_was_told(tender: str) -> None:
    """Whatever is answered. A judge can say that a line is the same as any one of the key."""
    chance = random.Random(0)  # noqa: S311
    report = _spoiled(tender)
    assert _mark(tender, report).doubts > 10
    worst, best = (_mark(tender, report, best=best) for best in (False, True))
    assert worst.got["recall"] < best.got["recall"]
    for _ in range(50):
        answers: dict[str, str] = {}

        def answer(doubt: Doubt, answers: dict[str, str] = answers) -> str:
            possible = sorted(ANSWERS[doubt.question] - (set() if doubt.known else {"same"}))
            if doubt.question == "line":
                possible += [SAME_AS + line["what"] for line in REAL[tender][doubt.part]]
            return answers.setdefault(doubt.id, chance.choice(possible))

        final = _mark(tender, report, answer)
        assert final.doubts == 0
        for name in score.NAMES:
            if final.got[name][1]:
                low, mark, high = (share([run], name) for run in (worst, final, best))
                assert low - 1e-9 <= mark <= high + 1e-9, name


# T4.15
def test_each_open_line_can_be_worth_one_line_of_the_key_and_no_more() -> None:
    """20845616 without its first three requirements, and with three doubts."""
    tender, places = "20845616", [{"document": "administrative", "page": 999, "quote": "un taller"}]
    key = copy.deepcopy(REAL[tender])
    unknown: list[dict[str, Any]] = [
        {"kind": "team", "what": what, "data": {}, "where": places}
        for what in ("A driver", "Somebody for the van")
    ]
    kept, first = key["requirements"][3:], key["price"][0]
    kept[0]["data"]["amount"] = "hasta " + kept[0]["data"]["amount"]
    report = key | {"requirements": [*kept, *unknown], "price": [*key["price"][1:], unknown[0]]}
    runs = [_mark(tender, report, best=best) for best in (None, False, True)]
    assert runs[0].doubts == 4
    many = len(REAL[tender]["requirements"])
    # The amount is half of its line, and each unknown line can be one of the three that are left.
    assert [run.got["recall"] for run in runs] == [
        (many - 3.5, many),
        (many - 3.5, many),
        (many - 1, many),
    ]
    # At their worst, the amount is wrong and each line has a mistake about one that was right.
    assert [run.got["precision"] for run in runs[1:]] == [
        (many - 6, many - 3),
        (many - 1, many - 1),
    ]
    datums = sum(len(line["data"]) for line in key["price"])
    assert [datums - run.got["price"][0] for run in runs] == [len(first["data"])] * 2 + [0]
    # With nothing else in the report, there is nothing to spoil: the lines are just not true.
    alone = _mark(tender, key | {"requirements": unknown}, best=False)
    assert (alone.got["recall"], alone.got["precision"]) == ((0, many), (0, 2))


# T4.15
def test_an_answer_needs_a_reason_and_has_to_be_possible(tmp_path: Path) -> None:
    path = tmp_path / "verdicts.json"
    assert score.read_verdicts(path) == {}
    good = {"question": "line", "key": None, "answer": "ignored", "why": "It is not a requirement"}
    path.write_text(json.dumps({"1": good}))
    assert score.read_verdicts(path) == {"1": good}
    for wrong in (
        {"why": " "},
        {"answer": None},
        {"answer": "right"},
        {"answer": "same"},  # there is no line in the key to be the same as
        {"question": "datum", "key": {}, "answer": "ignored"},
    ):
        path.write_text(json.dumps({"1": good, "2": good | wrong}))
        with pytest.raises(ValueError, match="2: it needs a reason"):
            score.read_verdicts(path)


def _run(
    tender: int, recall: float, repetition: int = 1, cost: float = 0.01, got: Any = None
) -> Run:
    """7 requirements, as the tenders of the exam have on average."""
    marks: dict[str, tuple[float, float]] = {
        "recall": (recall, 7),
        "serious risks": (3, 5),
        "precision": (90, 100),
        "citations": (98, 100),
        "true risks": (4, 5),
        "tenders with nothing missed": (1, 1),
    }
    marks |= got or {}
    return Run(str(tender), str(repetition), marks, cost=cost)


def _more(run: Run, more: float) -> Run:
    return _run(int(run.tender), run.got["recall"][0] + more, int(run.repetition))


# T4.16
def test_every_requirement_is_worth_the_same() -> None:
    """The two tenders of D-059: one has 14 requirements, and the other one has 1."""
    long, short = REAL["20846195"], REAL["20867499"]
    needs = [len(key["requirements"]) for key in (long, short)]
    assert needs == [14, 1]
    for tender, key in (("20846195", long), ("20867499", short)):
        without_one = key | {"requirements": key["requirements"][1:]}
        other = "20867499" if tender == "20846195" else "20846195"
        runs = [_mark(tender, without_one), _mark(other, REAL[other])]
        assert share(runs, "recall") == pytest.approx(14 / 15)


# T4.16
def test_the_interval_says_what_is_luck() -> None:
    chance = random.Random(0)  # noqa: S311
    old = [_run(t, chance.uniform(3, 6), repetition=r) for t in range(20) for r in range(3)]
    better = [_more(run, 1) for run in old]
    low, high = interval(better, "recall", old)
    assert low == pytest.approx(1 / 7)
    assert high == pytest.approx(1 / 7)
    # Up in half of the tenders and down in the other half.
    luck = [_more(run, (-1) ** int(run.tender)) for run in old]
    low, high = interval(luck, "recall", old)
    assert low < 0 < high
    # The three repetitions of a tender look like each other. They are not three tenders.
    once = [run for run in luck if run.repetition == "0"]
    alone = interval(once, "recall", [run for run in old if run.repetition == "0"])
    assert high - low == pytest.approx(alone[1] - alone[0], rel=0.05)


# T4.16
def test_the_mark_is_inside_its_interval_with_long_and_short_tenders() -> None:
    long = [_run(tender, 0, got={"recall": (12, 12)}) for tender in range(10)]
    short = [_run(tender, 0, got={"recall": (0, 1)}) for tender in range(10, 20)]
    low, high = interval([*long, *short], "recall")
    assert share([*long, *short], "recall") == pytest.approx(120 / 130)
    assert low < 120 / 130 < high


OLD = [_run(tender, 4) for tender in range(20)]


# T4.16
@pytest.mark.parametrize(
    ("change", "fails"),
    [
        ({}, set()),
        ({"got": {"precision": (84, 100)}}, {"precision"}),
        ({"got": {"citations": (94, 100)}}, {"citations"}),
        ({"cost": 0.031}, {"cost"}),
        ({"got": {"precision": (85, 100), "citations": (95, 100)}, "cost": 0.03}, set()),
        # A tie is for the one that was there.
        ({"got": {"recall": (4, 7)}}, {"clearly better"}),
        ({"got": {"recall": (3, 7)}}, {"clearly better", "nothing clearly worse"}),
        # Either of the two can win (D-072), but not at the cost of the other one.
        ({"got": {"recall": (4, 7), "serious risks": (4, 5)}}, set()),
        ({"got": {"serious risks": (4, 5)}}, set()),
        ({"got": {"serious risks": (2, 5)}}, {"nothing clearly worse"}),
        ({"got": {"recall": (3, 7), "serious risks": (4, 5)}}, {"nothing clearly worse"}),
        # The business can veto a winner (D-093).
        ({"got": {"true risks": (3, 5)}}, {"no more false warnings"}),
        ({"got": {"true risks": (5, 5)}}, set()),
        ({"got": {"true risks": (0, 0)}}, set()),  # it does not warn about anything
        ({"got": {"tenders with nothing missed": (0, 1)}}, {"no more tenders missed"}),
    ],
)
def test_a_new_version_needs_all_the_conditions(change: dict[str, Any], fails: set[str]) -> None:
    new = [_run(tender, 5, **copy.deepcopy(change)) for tender in range(20)]
    assert {name for name, good in is_better(new, OLD).items() if not good} == fails


# T4.16
def test_what_can_be_luck_does_not_win() -> None:
    """Better on average, but worse in four tenders out of ten."""
    new = [_run(tender, 5 if tender % 10 < 6 else 3) for tender in range(20)]
    assert share(new, "recall") > share(OLD, "recall")
    assert not is_better(new, OLD)["clearly better"]


# T4.16
@pytest.mark.parametrize(("missed", "good"), [(0, True), (1, True), (2, False)])
def test_a_winner_cannot_leave_out_a_requirement_in_more_tenders(missed: int, good: bool) -> None:
    """One tender more can be luck, and two are not accepted. The rival already misses two."""
    whole = "tenders with nothing missed"
    old = [_run(t, 4, r, got={whole: (t >= 2, 1)}) for t in range(20) for r in range(3)]
    new = [_run(t, 5, r, got={whole: (t >= 2 + missed, 1)}) for t in range(20) for r in range(3)]
    fails = {name for name, passed in is_better(new, old).items() if not passed}
    assert fails == (set() if good else {"no more tenders missed"})


# T4.16
def test_some_more_false_warnings_can_be_luck() -> None:
    """Worse in some tenders and better in others is not a veto."""
    new = [_run(t, 5, got={"true risks": (3 if t % 5 < 2 else 5, 5)}) for t in range(20)]
    new_worse = [_run(t, 5, got={"true risks": (3 if t % 5 else 5, 5)}) for t in range(20)]
    assert is_better(new, OLD)["no more false warnings"]
    assert not is_better(new_worse, OLD)["no more false warnings"]


# T4.16
@pytest.mark.parametrize("name", ["recall", "serious risks"])
def test_the_two_marks_that_decide_have_to_be_just_as_sure(name: str) -> None:
    """Better in 14 tenders and much worse in 2: enough for 95 % of the times, not for 97.5 %."""
    ups = [1] * 14 + [-2] * 2 + [0] * 4
    marks = {"recall": 4, "serious risks": 3}
    of = {"recall": 7, "serious risks": 5}
    new = [_run(t, 4, got={name: (marks[name] + up, of[name])}) for t, up in enumerate(ups)]
    assert interval(new, name, OLD)[0] > 0
    assert not is_better(new, OLD)["clearly better"]
    # The other way round, what can be luck does not stop a version either.
    assert is_better(OLD, new)["nothing clearly worse"]


# T4.16
def test_a_system_that_says_nothing_does_not_win() -> None:
    new = [_run(tender, 5, got={"precision": (0, 0)}) for tender in range(20)]
    assert not is_better(new, OLD)["precision"]


# T4.16
def test_nobody_wins_with_doubts_or_with_other_tenders() -> None:
    new = [_run(tender, 5) for tender in range(20)]
    for wrong in (new[1:], [*new, _run(20, 5)], [_run(t, 5, repetition=2) for t in range(20)]):
        with pytest.raises(ValueError, match="the same tenders"):
            is_better(wrong, OLD)
    new[3].doubts = 1
    for first, second in ((new, OLD), (OLD, new)):
        with pytest.raises(ValueError, match="1 doubts have to be settled"):
            is_better(first, second)


def _exam(ups: list[int], **change: Any) -> list[Run]:
    """20 tenders read three times. It finds some requirements more, or fewer, than `OLD`."""
    return [_run(t, 4 + ups[t % len(ups)], r, **change) for t in range(20) for r in range(3)]


def _closed(ups: list[int]) -> list[Run]:
    """The 114 closed tenders, read once."""
    return [_run(100 + t, 4 + ups[t % len(ups)]) for t in range(114)]


SAME, LUCK = [0], [1, 1, 1, -2, 0]  # `LUCK` is a little better, and 20 tenders do not prove it
TIED = {"old": _exam(SAME), "new": _exam(LUCK)}


# T5.23
def test_a_tie_in_the_exam_is_broken_with_the_closed_tenders() -> None:
    """The advantage is the same one in the 134, and now it can be told from luck."""
    rule = is_better(TIED["new"], TIED["old"], SURE_IN_TWO_LOOKS)
    assert [name for name, good in rule.items() if not good] == ["clearly better"]
    more = {"new": _closed([1, 1, 1, -1, 0]), "old": _closed(SAME)}
    together = with_tie_break(TIED, more, "new", "old")
    assert {name: len(runs) for name, runs in together.items()} == {"new": 174, "old": 174}
    assert all(is_better(together["new"], together["old"], SURE_IN_TWO_LOOKS).values())
    # If the closed ones do not say so either, the one that was there stays.
    still = with_tie_break(TIED, more | {"new": _closed([1, -1])}, "new", "old")
    assert not is_better(still["new"], still["old"], SURE_IN_TWO_LOOKS)["clearly better"]


# T5.23
@pytest.mark.parametrize(
    "new",
    [
        pytest.param(_exam([1]), id="it won"),
        pytest.param(_exam([-1]), id="it lost"),
        pytest.param(_exam(LUCK, cost=0.031), id="it is too expensive"),
        pytest.param(_exam(LUCK, got={"precision": (84, 100)}), id="too much is false"),
        pytest.param(_exam(LUCK, got={"citations": (94, 100)}), id="its pages are wrong"),
        pytest.param(_exam(LUCK, got={"true risks": (3, 5)}), id="more false warnings"),
        pytest.param(_exam([1], got={"true risks": (3, 5)}), id="better, and vetoed"),
    ],
)
def test_there_is_no_second_chance_if_the_exam_has_already_answered(new: list[Run]) -> None:
    more = {"new": _closed([1]), "old": _closed(SAME)}
    with pytest.raises(ValueError, match="not a tie"):
        with_tie_break(TIED | {"new": new}, more, "new", "old")


# T5.23
def test_a_tender_of_the_exam_cannot_break_the_tie_too() -> None:
    again = {"new": [_run(3, 5)], "old": [_run(3, 4)]}
    with pytest.raises(ValueError, match=r"already in the exam: \['3'\]"):
        with_tie_break(TIED, again, "new", "old")


# T5.23
def test_two_chances_of_winning_need_to_be_surer() -> None:
    """Better in 10 tenders and worse in 2: enough for one look, and not for two."""
    ups = [1] * 10 + [-1] * 2 + [0] * 8
    new, old = _exam(ups), _exam(SAME)
    assert is_better(new, old)["clearly better"]
    assert not is_better(new, old, SURE_IN_TWO_LOOKS)["clearly better"]
    # So in the exam it is still a tie, and the closed tenders are read.
    more = {"new": _closed([1]), "old": _closed(SAME)}
    assert len(with_tie_break({"new": new, "old": old}, more, "new", "old")["new"]) == 174
    # The veto for false warnings is just as sure.
    worse = [_run(t, 5, got={"true risks": (4 - up, 5)}) for t, up in enumerate(ups)]
    assert not is_better(worse, OLD)["no more false warnings"]
    assert is_better(worse, OLD, SURE_IN_TWO_LOOKS)["no more false warnings"]


# T5.23
def test_a_tender_is_worth_the_same_read_once_or_three_times() -> None:
    whole = "tenders with nothing missed"
    marks = [(4, 7), (5, 7), (6, 7)]
    often = [_run(1, got, n, cost=0.01 * n) for n, (got, _) in enumerate(marks, 1)]
    once = _run(2, 7, cost=0.04, got={"recall": (7, 7), whole: (0, 1)})
    assert share([*often, once], "recall") == pytest.approx((5 + 7) / 14)
    assert share([*often, once], whole) == pytest.approx(1 / 2)
    # Its cost is 0.02 and 0.04 $, which is just the most that is accepted.
    assert is_better([*often, once], [*often, once])["cost"]
    once.cost = 0.041
    assert not is_better([*often, once], [*often, once])["cost"]
    # With the same readings of every tender nothing changes: 15 of 21.
    assert share(often, "recall") == pytest.approx(15 / 21)


# T5.23
@pytest.mark.parametrize(("missed", "good"), [(6, True), (7, False)])
def test_the_veto_for_missed_requirements_is_one_of_each_20_tenders(
    missed: int, good: bool
) -> None:
    """One more was accepted in 20 tenders, and in 134 it is the same share."""
    whole = "tenders with nothing missed"
    old = [_run(t, 4, got={whole: (1, 1)}) for t in range(134)]
    new = [_run(t, 5, got={whole: (t >= missed, 1)}) for t in range(134)]
    assert is_better(new, old, SURE_IN_TWO_LOOKS)["no more tenders missed"] == good


# T4.16
def test_a_requirement_is_stable_if_it_is_always_seen_or_never() -> None:
    seen = [(True, True, False), (True, False, False), (True, True, False)]
    assert stability([Run("1", str(n), seen=each) for n, each in enumerate(seen)]) == 2 / 3


def _line(kind: str, what: str, data: dict[str, str], page: int, quote: str) -> Report:
    place = {"document": "administrative", "page": page, "quote": quote}
    return {"kind": kind, "what": what, "data": data, "where": [place]}


VALUE = _line("economic solvency", "Value", {"amount": "847.583"}, 1, "Valor estimado: 847.583")
KEY = {
    "tender": "030",
    "requirements": [VALUE],
    "risks": [],
    "price": [_line("price", "Price", {"points": "60"}, 2, "Económico (Ponderación: 60%)")],
    "documents": [_line("document", "Offer", {"envelope": "A"}, 3, "Fecha de envío del anuncio")],
}


@pytest.fixture
def desk(tmp_path: Path) -> Path:
    """The announcement of the gazette as the two documents of a tender, its key and two systems."""
    for folder in ("keys", "pdf/030", "runs/new", "runs/old"):
        (tmp_path / folder).mkdir(parents=True)
    shutil.copy(ANNOUNCEMENT, tmp_path / "pdf/030/pcap.pdf")
    with pdfium.PdfDocument(ANNOUNCEMENT) as document:
        document.new_page(600, 800, 0)  # so the two documents are not the same
        document.save(tmp_path / "pdf/030/ppt.pdf")
    (tmp_path / "keys/030.json").write_text(json.dumps(KEY))
    wrong = copy.deepcopy(KEY)
    wrong["requirements"] = [VALUE | {"data": {"amount": "947.583"}}]
    for system, report in (("new", KEY), ("old", wrong)):
        for repetition in (1, 2):
            run = {"report": report, "cost": 0.01, "seconds": 30}
            (tmp_path / f"runs/{system}/030.{repetition}.json").write_text(json.dumps(run))
    return tmp_path


# T4.16
def test_the_whole_way_from_the_reports_to_the_winner(
    desk: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    verdicts = desk / "verdicts.json"
    runs, pdf, keys = str(desk / "runs"), str(desk / "pdf"), str(desk / "keys")
    shutil.copytree(desk / "runs/new", desk / "runs/zero_doubts")  # the last one to be read
    order = [runs, pdf, "--keys", keys, "--verdicts", str(verdicts)]
    assert score.main(order) == 0
    first = json.loads((desk / "runs/old.score.json").read_text())
    assert first["marks"]["recall"] == {"from": 0.5, "to": 1}
    assert first["marks"]["serious risks"] is None  # this tender has none
    perfect = json.loads((desk / "runs/new.score.json").read_text())
    assert (perfect["marks"]["recall"]["mark"], perfect["doubts"]) == (1, 0)
    assert (perfect["cost per tender"], perfect["seconds per tender"]) == (0.01, 30)

    # Said twice, it is asked once, and the question does not say who.
    text = (desk / "runs/doubts.json").read_text()
    questions = json.loads(text)
    assert len(questions) == 1
    assert not {"new", "old"} & set(text.replace('"', " ").split())
    with pytest.raises(ValueError, match="nobody has won yet"):
        score.main([*order, "--winner", "new", "old"])

    for question in questions.values():
        question |= {"answer": "wrong", "why": "Page 1 says 847.583"}
    verdicts.write_text(json.dumps(questions))
    capsys.readouterr()
    assert score.main([*order, "--winner", "new", "old"]) == 0
    assert "new stays" in capsys.readouterr().out
    assert score.main([*order, "--winner", "old", "new"]) == 0
    assert "new stays" in capsys.readouterr().out
    assert json.loads((desk / "runs/doubts.json").read_text()) == {}
    after = json.loads((desk / "runs/old.score.json").read_text())["marks"]
    assert (after["recall"]["mark"], after["precision"]["mark"]) == (0.5, 0)
    # The annex says what to look at, once for each repetition.
    assert json.loads((desk / "runs/new.mistakes.json").read_text()) == []
    row, _ = json.loads((desk / "runs/old.mistakes.json").read_text())
    assert (row["not right"], row["where"]) == ({"amount": "wrong"}, [["administrative", 1]])
    assert row["how far"] == {"amount": 0.118}


# T5.23
def test_the_tie_break_goes_from_the_reports_to_the_winner(
    desk: Path, tmp_path_factory: pytest.TempPathFactory, capsys: pytest.CaptureFixture[str]
) -> None:
    """The closed tenders have their own reports, documents and keys, in other folders."""
    more = tmp_path_factory.mktemp("more")
    for folder in ("keys", "pdf"):
        shutil.copytree(desk / folder, more / folder)
    (more / "pdf/030").rename(more / "pdf/031")
    (more / "keys/030.json").unlink()
    (more / "keys/031.json").write_text(json.dumps(KEY | {"tender": "031"}))
    for system in ("new", "old"):
        (more / "runs" / system).mkdir(parents=True)
        shutil.copy(desk / f"runs/{system}/030.1.json", more / f"runs/{system}/031.1.json")
    order = [str(desk / "runs"), str(desk / "pdf"), "--keys", str(desk / "keys")]
    order += ["--verdicts", str(desk / "verdicts.json"), "--winner", "new", "old"]
    tie = ["--tie-break", *(str(more / folder) for folder in ("runs", "pdf", "keys"))]

    # In the exam both say the same, and in the closed one `old` has a wrong figure.
    for repetition in (1, 2):
        shutil.copy(desk / f"runs/new/030.{repetition}.json", desk / "runs/old")
    with pytest.raises(ValueError, match="nobody has won yet"):
        score.main([*order, *tie])  # its doubts count too
    shutil.copy(more / "runs/new/031.1.json", more / "runs/old")
    capsys.readouterr()
    for looks in (["--two-looks"], tie):
        assert score.main([*order, *looks]) == 0
        assert "98.75 %" in (said := capsys.readouterr().out)
        assert "old stays" in said
    assert score.main(order) == 0
    assert "97.5 %" in capsys.readouterr().out


# T4.15
def test_what_has_nothing_to_measure_is_not_a_number(desk: Path) -> None:
    """The only requirement that it says is not in the key, and nobody has looked at it yet."""
    other = VALUE | {"kind": "team", "what": "A driver", "data": {}}
    other["where"] = [VALUE["where"][0] | {"page": 2, "quote": "Fecha de envío del anuncio"}]
    for path in (desk / "runs/new").iterdir():
        path.write_text(
            json.dumps(json.loads(path.read_text()) | {"report": {**KEY, "requirements": [other]}})
        )
    score.main([str(desk / "runs"), str(desk / "pdf"), "--keys", str(desk / "keys")])
    text = (desk / "runs/new.score.json").read_text()
    assert "NaN" not in text
    assert json.loads(text)["marks"]["precision"] is None


# T4.16
def test_a_tender_that_was_read_fewer_times_is_told(desk: Path) -> None:
    shutil.copy(desk / "runs/new/030.1.json", desk / "runs/new/031.1.json")
    with pytest.raises(ValueError, match="the same times"):
        score.read_runs(desk / "runs/new")


def _settle(desk: Path, said: dict[str, Any], name: str = "judge", /, **answer: Any) -> Path:
    """The new system only says this line. Its doubt gets this answer, in a file of verdicts."""
    for path in (desk / "runs/new").iterdir():
        run = json.loads(path.read_text())
        run["report"] = {**KEY, "requirements": [said]}
        path.write_text(json.dumps(run))
    _measure(desk)
    [(doubt, question)] = json.loads((desk / "runs/doubts.json").read_text()).items()
    path = desk / f"{name}.json"
    path.write_text(json.dumps({doubt: question | {"why": "Page 2"} | answer}))
    return path


def _measure(desk: Path, *verdicts: Path) -> dict[str, Any]:
    order = [str(desk / "runs"), str(desk / "pdf"), "--keys", str(desk / "keys"), "--verdicts"]
    shutil.rmtree(desk / "runs/old", ignore_errors=True)
    assert score.main([*order, *(str(path) for path in verdicts or [desk / "none.json"])]) == 0
    found: dict[str, Any] = json.loads((desk / "runs/new.score.json").read_text())
    return found


@pytest.fixture
def two(desk: Path) -> Path:
    """The key asks for two things, and the report says one of them in its own way."""
    second = _line("team", "A driver", {}, 2, "Fecha, hora y lugar de apertura")
    (desk / "keys/030.json").write_text(json.dumps({**KEY, "requirements": [VALUE, second]}))
    return desk


STRANGE = _line("team", "Somebody for the van", {}, 3, "Fecha de envío del anuncio")


# T4.27
def test_the_judge_can_name_another_line_of_the_key(two: Path) -> None:
    # The credit is of the line that it names. The report does not give the amount of the second.
    for line, recall in (("A driver", 0.5), ("Value", 0.25)):
        path = _settle(two, STRANGE, answer="same", line=line, by="a judge")
        found = _measure(two, path)
        assert found["marks"]["recall"]["mark"] == recall
        assert found["settled by"] == {"a judge": 2}  # once for each repetition


# T4.15
def test_the_range_that_is_told_has_the_mark_that_comes_after(two: Path) -> None:
    """A line that looks like nothing in the key, and the judge says which one it is (E-039)."""
    path = _settle(two, STRANGE, answer="same", line="A driver")
    for run in (two / "runs/new").iterdir():
        content = json.loads(run.read_text())
        content["report"]["requirements"].append(VALUE)
        run.write_text(json.dumps(content))
    before, after = _measure(two)["marks"], _measure(two, path)["marks"]
    assert before["recall"] == {"from": 0.5, "to": 1.0}
    assert before["precision"] == {"from": 0.0, "to": 1.0}
    assert (after["recall"]["mark"], after["precision"]["mark"]) == (1.0, 1.0)


# T4.27
def test_same_without_a_line_is_the_one_that_the_program_thought(two: Path) -> None:
    near = _line("certificate", "Driver", {}, 2, "Fecha, hora y lugar de apertura")
    path = _settle(two, near, answer="same")
    [question] = json.loads(path.read_text()).values()
    assert (question["key"]["what"], question["line"]) == ("A driver", "")
    assert _measure(two, path)["marks"]["recall"]["mark"] == 0.5


# T4.27
@pytest.mark.parametrize(
    ("answer", "precision"), [("ignored", None), ("missed", None), ("false", 0.0)]
)
def test_only_a_line_that_is_not_true_takes_marks_away(
    two: Path, answer: str, precision: float | None
) -> None:
    marks = _measure(two, _settle(two, STRANGE, answer=answer, by="a judge"))["marks"]
    assert marks["recall"]["mark"] == 0
    assert (marks["precision"] and marks["precision"]["mark"]) == precision


# T4.27
def test_what_the_judge_does_not_know_is_still_a_doubt(two: Path) -> None:
    found = _measure(two, _settle(two, STRANGE, answer="unsure", why="", by="a judge"))
    assert (found["doubts"], found["settled by"]) == (1, {})


# T4.27
def test_a_person_goes_before_the_judge(two: Path) -> None:
    judge = _settle(two, STRANGE, "judge", answer="ignored", by="a judge")
    person = _settle(two, STRANGE, "person", answer="same", line="A driver")
    found = _measure(two, person, judge)
    assert found["marks"]["recall"]["mark"] == 0.5
    assert found["settled by"] == {"a person": 2}
    assert _measure(two, judge, person)["settled by"] == {"a judge": 2}
    # A person who does not know does not hide what the judge said.
    unsure = _settle(two, STRANGE, "person", answer="unsure")
    assert _measure(two, unsure, judge)["settled by"] == {"a judge": 2}


# T4.27
def test_a_line_that_is_no_longer_in_the_key_stops_it(two: Path) -> None:
    path = _settle(two, STRANGE, answer="same", line="A line that was corrected", by="a judge")
    with pytest.raises(ValueError, match=r"A line that was corrected.*it changed"):
        _measure(two, path)


def _old(tender: str, part: str, said: Report, answer: str = "missed") -> dict[str, Any]:
    """An answer that was given before the key had this line."""
    known = {"tender": tender, "list": part, "question": "line", "said": said, "answer": answer}
    return {"old": known}


# T4.28
def test_an_old_answer_does_not_hide_any_line_of_the_real_keys() -> None:
    """Each line of the keys, as if the judge had said before that it was missing (E-041)."""
    for tender, key in REAL.items():
        for part in KINDS:
            for line in key[part]:
                [(name, found)] = score.to_look_again(_old(tender, part, line), KEYS).items()
                quotes = {place["quote"] for place in line["where"]}
                assert name == "old"
                assert quotes & {place["quote"] for place in found["key"]["where"]}, line["what"]


# T4.28
@pytest.mark.parametrize("answer", ["missed", "ignored", "false"])
def test_an_old_answer_is_told_only_if_its_sentence_is_in_the_key(answer: str) -> None:
    line = next(one for one in REAL["20876933"]["requirements"] if one["data"].get("years"))
    [place] = line["where"]

    def told(tender: str = "20876933", part: str = "requirements", **change: Any) -> bool:
        said = line | {"where": [place | change]}
        return bool(score.to_look_again(_old(tender, part, said, answer), KEYS))

    words = place["quote"].split()
    assert told()
    assert told(quote=" ".join(["Asimismo,", *words[2:], "y otras cosas"]))  # another cut of it
    assert told(quote=place["quote"].upper())
    assert told(quote=" ".join(words[3:9]))  # shorter, and whole inside
    assert told(quote=f"{' '.join(words[2:10])} pero lo demás no se parece en nada")  # eight
    assert not told(quote=f"{' '.join(words[2:9])} pero lo demás no se parece en nada")
    assert not told(page=place["page"] + 1)
    assert not told(document="technical")
    assert not told(quote="")
    assert not told(part="risks")
    assert not told(tender="20846195")
    assert not told(tender="a tender without a key")


# T4.28
def test_the_line_that_shares_most_words_is_the_one_told(two: Path) -> None:
    """Two engineers of 20846195 are on the same page, and the first one was told for both."""
    words = [f"palabra{number}" for number in range(60)]
    many = _line("team", "Many short pieces", {}, 1, " ".join(words[:9]))
    one = _line("team", "One long piece", {}, 1, " ".join(words[30:42]))
    for line, starts in ((many, (10, 20)), (one, (50,))):
        line["where"] += [
            line["where"][0] | {"quote": " ".join(words[start : start + 9])} for start in starts
        ]
    said = _line("team", "Somebody", {}, 1, " ".join(words))
    for lines in ([many, one], [one, many]):
        (two / "keys/030.json").write_text(json.dumps({**KEY, "requirements": lines}))
        [found] = score.to_look_again(_old("030", "requirements", said), two / "keys").values()
        assert found["key"]["what"] == "One long piece"


# T4.28
def test_a_short_sentence_of_the_key_is_found_whole_in_a_long_one(two: Path) -> None:
    said = _line(
        "team", "Somebody", {}, 1, "El presupuesto, con su Valor estimado: 847.583, sin IVA"
    )
    old = _old("030", "requirements", said)["old"]
    answers = {
        "of a list without lines": old | {"list": "risks"},
        "of a tender without a key": old | {"tender": "031"},
        "first": old,
        "second": old | {"answer": "ignored"},
    }
    assert list(score.to_look_again(answers, two / "keys")) == ["first", "second"]


# T4.28
def test_an_answer_that_is_not_about_a_line_left_out_is_not_told() -> None:
    line = REAL["20876933"]["requirements"][0]
    same = _old("20876933", "requirements", line, "same")
    datum = {"old": _old("20876933", "requirements", line, "wrong")["old"] | {"question": "datum"}}
    assert score.to_look_again(same, KEYS) == score.to_look_again(datum, KEYS) == {}


# T4.28
def test_the_warning_goes_away_when_the_answer_is_given_again(
    two: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """The judge says that a line is missing, the line is added to the key, and nobody sees it."""
    judge = _settle(two, STRANGE, answer="missed", by="a judge")
    warning = two / "runs/look_again.json"
    _measure(two, judge)
    assert json.loads(warning.read_text()) == {}
    assert "look_again" not in capsys.readouterr().out

    added = _line("team", "Conductor", {}, 3, "Fecha de envío del anuncio")
    key = json.loads((two / "keys/030.json").read_text())
    key["requirements"].append(added)
    (two / "keys/030.json").write_text(json.dumps(key))
    # Another answer, about a page where nothing has changed, is not counted.
    [asked] = json.loads(judge.read_text()).values()
    place = asked["said"]["where"][0] | {"page": 2}
    other = two / "other.json"
    other.write_text(json.dumps({"1": asked | {"said": asked["said"] | {"where": [place]}}}))
    _measure(two, judge, other)
    [(name, old)] = json.loads(warning.read_text()).items()
    assert (old["answer"], old["key"]["what"]) == ("missed", "Conductor")
    assert "1 answers" in capsys.readouterr().out

    person = two / "person.json"
    person.write_text(json.dumps({name: old | {"answer": "same", "line": "Conductor"}}))
    assert _measure(two, person, judge)["marks"]["recall"]["mark"] == pytest.approx(1 / 3)
    assert json.loads(warning.read_text()) == {}


# T4.27
def test_the_file_of_the_judge_can_be_used_as_it_is(two: Path) -> None:
    """What `evaluation.judge` writes is what this program reads."""
    [(name, doubt)] = json.loads(_settle(two, STRANGE).read_text()).items()
    pages = pages_of(two / "pdf/030")
    said = {"doubt": 1, "answer": "same", "line": 2, "why": "It is the same"}
    said |= {"document": "administrative", "page": 3, "quote": "Fecha de envío del anuncio"}
    key = read_key(two / "keys/030.json")
    [verdict] = judge.read_answers(json.dumps({"answers": [said]}), [doubt], key, pages)
    file = two / "judge.json"
    file.write_text(json.dumps({name: doubt | verdict | {"by": "a judge"}}))
    assert _measure(two, file)["marks"]["recall"]["mark"] == 0.5


# T4.13
def test_the_same_question_with_other_words_is_asked_once(two: Path) -> None:
    where = [STRANGE["where"][0] | {"quote": "Fecha de envío del anuncio: 11 de diciembre"}]
    again = STRANGE | {"what": "Somebody for the van, for the team", "where": where}
    other = STRANGE | {"what": "Somebody for the van", "data": {"years": "3"}}
    for said, questions in ((again, 1), (other, 2)):
        for number, line in enumerate((STRANGE, said), 1):
            path = two / f"runs/new/030.{number}.json"
            run = json.loads(path.read_text()) | {"report": {**KEY, "requirements": [line]}}
            path.write_text(json.dumps(run))
        assert _measure(two)["doubts"] == questions
        [(name, first), *_] = json.loads((two / "runs/doubts.json").read_text()).items()
        file = two / "person.json"
        file.write_text(json.dumps({name: first | {"answer": "ignored", "why": "Page 3"}}))
        # Its answer is good for the other one, and only if it was the same.
        assert _measure(two, file)["doubts"] == questions - 1


# T4.13
def test_the_same_words_in_another_question_are_another_doubt() -> None:
    line, known = STRANGE | {"data": {"years": "3"}}, VALUE | {"what": "Another"}
    asked = Doubt("030", "requirements", "datum", line, VALUE, "years")
    questions = {"1": score.as_question(asked)}
    assert score.already_asked(asked, questions) == "1"
    for other in (
        Doubt("031", "requirements", "datum", line, VALUE, "years"),
        Doubt("030", "risks", "datum", line, VALUE, "years"),
        Doubt("030", "requirements", "line", line, VALUE, "years"),
        Doubt("030", "requirements", "datum", line, VALUE, "amount"),
        Doubt("030", "requirements", "datum", line, known, "years"),
    ):
        assert score.already_asked(other, questions) is None
