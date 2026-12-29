"""A report waits for a person: who decides, going on days later, and until when.

The reports are the answer keys of the development tenders, which are real. Their documents are not
published, so here each page has only the sentences that the key takes from it.
"""

import json
import subprocess
import sys
import time
from collections import defaultdict
from collections.abc import Callable
from concurrent.futures import ProcessPoolExecutor
from copy import deepcopy
from datetime import UTC, datetime, timedelta
from multiprocessing import get_context
from pathlib import Path
from typing import Any

import pytest

from evaluation.keys import KEYS
from tender_agents import approval
from tender_agents.approval import (
    RECOVER,
    REMOVE,
    RIGHT,
    Approval,
    NotPossibleError,
    Source,
    last_moment,
)
from tender_agents.company import advice, compare
from tender_agents.report import LISTS, Documents, Report, read_line
from tender_agents.trace import Trace
from tests.client.imitation import Imitation
from tests.documents.test_quotes import TABLE
from tests.evaluation.test_company import CONTRACTS, THEATRE, TURNOVER, WORK
from tests.repository.files import ROOT

COPIED = "La actualización del servicio deberá producirse de manera continua"  # from TABLE

type Line = dict[str, Any]

NOW = datetime(2026, 12, 28, 9, tzinfo=UTC)
DEADLINE = last_moment("2027-01-15", "14:00:00")
SECOND = timedelta(seconds=1)
PRINTS = {"administrative": "a" * 64, "technical": "b" * 64}
TENDERS = sorted(path.stem for path in KEYS.glob("*.json"))
NET_WORTH = "20780311"  # its first requirement is a net worth of 35.520 €


def read(tender: str) -> tuple[Report, Documents]:
    key = json.loads((KEYS / f"{tender}.json").read_text(encoding="utf-8"))
    lists = {part: [read_line(line) for line in key[part]] for part in LISTS}  # without its notes
    said: dict[str, dict[int, list[str]]] = defaultdict(lambda: defaultdict(list))
    for place in (place for lines in lists.values() for line in lines for place in line["where"]):
        said[place["document"]][place["page"]].append(place["quote"])
    documents = {
        name: ["\n".join(pages[number]) for number in range(1, max(pages) + 1)]
        for name, pages in said.items()
    }
    return Report(lists, ["team"]), documents


def thrown_out(report: Report) -> Line:
    """The first warning of the tender, as if the reviewer had thrown it out."""
    line = report.lists["risks"][0]
    return line | {"dropped": {"why": "It is usual", "proof": line["where"][0]}}


def waiting(folder: Path, tender: str = NET_WORTH, **more: Any) -> Approval:
    report, documents = read(tender)
    source = Source(tender, "https://example.org", PRINTS, NOW, DEADLINE)
    return Approval.open(folder, source, report, documents, **more)


def answer_all(file: Approval, by: str = "Ana", now: datetime = NOW) -> None:
    for name in file.case().pending(now):
        file.answer(name, RIGHT, by, now)


def approve(file: Approval, by: str = "Ana", now: datetime = NOW) -> None:
    file.approve(file.case().version(), by, now)


def risks(file: Approval) -> list[Line]:
    return file.case().report().lists["risks"]


# T5.13
@pytest.mark.parametrize("tender", TENDERS)
def test_a_report_is_final_only_when_everything_was_answered(tmp_path: Path, tender: str) -> None:
    report, _ = read(tender)
    as_it_was = deepcopy(report.content())
    dropped = [thrown_out(report)] if report.lists["risks"] else []
    file = waiting(tmp_path, tender, dropped=dropped, missing=["money"])
    asked = file.case().pending(NOW)
    alone = len(report.lists["requirements"]) + len(report.lists["risks"]) + len(dropped)
    assert len(asked) == alone + len(["money", "documents", "price", "are they the same?"])
    for name in asked:  # one answer less than what is needed, every time
        with pytest.raises(NotPossibleError):
            approve(file)
        with pytest.raises(NotPossibleError):
            file.final()
        file.answer(name, RIGHT, "Ana", NOW)
    with pytest.raises(NotPossibleError):  # everything is answered, and nobody has approved
        file.final()
    approve(file)
    final = file.final()
    assert {name: final[name] for name in as_it_was} == as_it_was
    assert final["changes"] == []
    assert final["approved"] == {"by": "Ana", "at": NOW.isoformat()}


# T5.13
def test_the_agents_cannot_approve() -> None:
    """No part of the system knows this file. Only what a person uses will be able to."""
    allowed = {"approval.py"}
    for path in (ROOT / "src").rglob("*.py"):
        assert path.name in allowed or "approval" not in path.read_text(encoding="utf-8"), (
            f"{path.name} can approve. If a person is the one who uses it, add it to the test"
        )


# T5.13
def test_what_was_approved_cannot_be_changed_by_hand(tmp_path: Path) -> None:
    file = waiting(tmp_path)
    answer_all(file)
    approve(file)
    written = file.path.read_text(encoding="utf-8")
    assert "35.520" in written
    file.path.write_text(written.replace("35.520", "5.520"), encoding="utf-8")
    with pytest.raises(NotPossibleError, match="by hand"):
        file.final()


# T5.14
def test_another_program_goes_on_days_later(tmp_path: Path) -> None:
    file = waiting(tmp_path)
    file.answer("requirements/1", REMOVE, "Ana", NOW)
    program = """
import sys
from datetime import datetime
from pathlib import Path
from tender_agents.approval import Approval
file, now = Approval(Path(sys.argv[1])), datetime.fromisoformat(sys.argv[2])
for name in file.case().pending(now):
    file.answer(name, "right", "Luis", now)
file.approve(file.case().version(), "Luis", now)
"""
    later = NOW + timedelta(days=17)
    command = [sys.executable, "-c", program, str(file.path), later.isoformat()]
    subprocess.run(command, check=True, cwd=ROOT)
    final = file.final()
    assert final["approved"] == {"by": "Luis", "at": later.isoformat()}
    assert [(change["name"], change["by"]) for change in final["changes"]] == [
        ("requirements/1", "Ana")
    ]
    assert final["requirements"] == read(NET_WORTH)[0].lists["requirements"][1:]


# T5.14
def test_a_line_cut_in_half_never_happened(tmp_path: Path) -> None:
    file = waiting(tmp_path)
    answer_all(file)
    version = file.case().version()
    before = file.path.read_bytes()
    file.approve(version, "Ana", NOW)
    whole = file.path.read_bytes()
    for size in range(len(before), len(whole)):
        file.path.write_bytes(whole[:size])
        assert file.state(NOW) == "waiting", size
        assert file.path.read_bytes() == before
    file.approve(version, "Luis", NOW)
    assert file.final()["approved"]["by"] == "Luis"
    # Cut while it was being left there: it can be left again.
    file.path.write_bytes(whole[:1000])
    with pytest.raises(NotPossibleError):
        file.case()
    assert waiting(tmp_path).state(NOW) == "waiting"


def decide(path: Path, by: str, version: str, start: float) -> str:
    """One person of several, each one in a program of their own."""
    file = Approval(path)
    time.sleep(max(0, start - time.time()))
    try:
        if by.startswith("no"):
            file.reject("It is not for us", by, NOW)
        else:
            file.approve(version, by, NOW)
    except NotPossibleError as refused:
        return str(refused)
    return "done"


# T5.15
def test_only_one_of_eight_people_at_once_decides(tmp_path: Path) -> None:
    people = [f"{'yes' if number % 2 else 'no'} {number}" for number in range(8)]
    with ProcessPoolExecutor(len(people), get_context("spawn")) as pool:
        for tender in TENDERS:
            file = waiting(tmp_path, tender)
            answer_all(file)
            version, start = file.case().version(), time.time() + (3 if tender == TENDERS[0] else 0)
            tries = [pool.submit(decide, file.path, by, version, start) for by in people]
            said = [one.result() for one in tries]
            end = file.case().end
            assert end is not None
            assert said.count("done") == 1
            assert people[said.index("done")] == end["by"]
            for refused in said:
                assert refused == "done" or (end["by"] in refused and end["at"] in refused)
            written = file.path.read_text(encoding="utf-8").splitlines()
            ends = [json.loads(line)["event"] in ("approved", "rejected") for line in written]
            assert ends.count(True) == 1
            assert ends[-1]


# T5.15
def test_after_the_end_nothing_changes(tmp_path: Path) -> None:
    file = waiting(tmp_path)
    answer_all(file)
    approve(file)
    written = file.path.read_bytes()
    report, documents = read(NET_WORTH)
    line = report.lists["risks"][0]
    tries: list[Callable[[], object]] = [
        lambda: approve(file),
        lambda: approve(file, "Luis"),
        lambda: file.reject("I changed my mind", "Ana", NOW),
        lambda: file.answer("price", RIGHT, "Luis", NOW),
        lambda: file.correct("risks/1", line, documents, "Luis", NOW),
        lambda: file.published({}, DEADLINE, NOW),
        lambda: waiting(tmp_path),
    ]
    for one in tries:
        with pytest.raises(NotPossibleError):
            one()
    assert file.path.read_bytes() == written


# T5.15
def test_after_a_rejection_the_tender_can_be_read_again(tmp_path: Path) -> None:
    file = waiting(tmp_path)
    answer_all(file)
    with pytest.raises(NotPossibleError):  # there is one waiting already
        waiting(tmp_path)
    with pytest.raises(NotPossibleError, match="why"):
        file.reject(" ", "Ana", NOW)
    file.reject("The net worth is wrong", "Ana", NOW)
    with pytest.raises(NotPossibleError):
        file.final()
    again = waiting(tmp_path)
    assert again.state(NOW) == "waiting"
    assert again.case().answers == {}  # the old answers were about another report
    assert "The net worth is wrong" in again.path.read_text(encoding="utf-8")


# T5.16
def test_a_line_is_corrected_with_a_sentence_of_the_tender(tmp_path: Path) -> None:
    file = waiting(tmp_path)
    report, documents = read(NET_WORTH)
    first = report.lists["requirements"][0]
    place = first["where"][0]
    # Only the figure, with the same sentence.
    file.correct("requirements/1", first | {"data": {"amount": "36.000 €"}}, documents, "Ana", NOW)
    assert "requirements/1" not in file.case().pending(NOW)  # who corrects it has answered it
    # Something that the agents did not see.
    other = report.lists["requirements"][1]
    file.correct("requirements", other, documents, "Luis", NOW)
    file.correct("requirements", other, documents, "Luis", NOW)
    written = file.path.read_bytes()
    last = documents["administrative"][-1]
    wrong: list[Any] = [
        None,
        [],
        {},
        first | {"what": " "},
        first | {"kind": " "},
        first | {"where": []},
        first | {"where": None},
        *(
            first | {"where": [place | change]}
            for change in (
                {"quote": "El licitador regalará un coche al alcalde"},
                {"quote": ""},
                {"page": 0},
                {"page": 0, "quote": last.splitlines()[0]},  # it is not the last one
                {"page": -1},
                {"page": 10**9},
                {"page": float("inf")},
                {"page": place["page"] + 1},
                {"document": "another one"},
            )
        ),
        # One that is right does not hide the other.
        first | {"where": [place, place | {"quote": "El licitador regalará un coche al alcalde"}]},
    ]
    for line in wrong:
        with pytest.raises(NotPossibleError):
            file.correct("requirements/1", line, documents, "Ana", NOW)
    for name in ("", "requirements/99", "dropped/1", "missing/money", "company"):
        with pytest.raises(NotPossibleError):
            file.correct(name, first, documents, "Ana", NOW)
        with pytest.raises(NotPossibleError):
            file.answer(name, RIGHT, "Ana", NOW)
    with pytest.raises(NotPossibleError):  # it is not known who
        file.answer("price", RIGHT, " ", NOW)
    assert file.path.read_bytes() == written
    answer_all(file)
    approve(file)
    final = file.final()
    assert final["requirements"][0]["data"] == {"amount": "36.000 €"}
    assert final["requirements"][1:] == [*report.lists["requirements"][1:], other, other]
    corrected, *added = final["changes"]
    assert (corrected["by"], corrected["before"]) == ("Ana", first)
    assert [(change["by"], change["before"]) for change in added] == [("Luis", None)] * 2


# T5.16
@pytest.mark.parametrize(
    ("name", "part"), [("requirements/1", "lot"), ("requirements/11", "condition")]
)
def test_a_correction_does_not_delete_what_it_does_not_name(
    tmp_path: Path, name: str, part: str
) -> None:
    """A screen that did not show the condition deleted it, and nobody knew (E-066)."""
    tender = "20845616"  # with two lots, and a guarantee only for abnormally low bids
    report, documents = read(tender)
    line = report.lists["requirements"][int(name.split("/")[1]) - 1]
    silent = {field: value for field, value in line.items() if field != part}
    file = waiting(tmp_path, tender)

    def now() -> Line:
        return file.case().lists["requirements"][name]

    file.correct(name, silent | {"what": "Better said"}, documents, "Ana", NOW)
    assert now() == line | {"what": "Better said"}
    file.correct(name, line | {part: "Another one"}, documents, "Ana", NOW)
    file.correct(name, silent, documents, "Ana", NOW)
    assert now() == line | {part: "Another one"}  # as the person left it, not the agents
    file.correct(name, line | {part: ""}, documents, "Ana", NOW)
    assert now() == silent


# T5.16
def test_a_sentence_that_is_not_in_the_tender_is_told(tmp_path: Path) -> None:
    """Three of every hundred lines of the agents have one. The person can still correct them."""
    report, documents = read(NET_WORTH)
    said = report.lists["requirements"][0]
    strange = said["where"][0] | {"quote": "Una frase que no ha escrito nadie en el pliego"}
    report.lists["requirements"][0] = said | {"where": [strange]}
    source = Source(NET_WORTH, "", PRINTS, NOW, DEADLINE)
    dropped = thrown_out(report) | {"where": [strange]}
    file = Approval.open(tmp_path, source, report, documents, [dropped])
    assert file.case().unproven == {"requirements/1", "dropped/1"}
    file.correct("dropped/1", dropped | {"what": "Better said"}, documents, "Ana", NOW)
    assert risks(file)[-1]["what"] == "Better said"  # who corrects it has recovered it
    file.answer("dropped/1", RIGHT, "Ana", NOW)
    # In a table, the file mixes the words of two columns. The person copies only one (T4.24).
    copied = {"document": "technical", "page": 1, "quote": COPIED}
    table = documents | {"technical": [TABLE]}
    file.correct("risks/1", said | {"where": [copied]}, table, "Ana", NOW)
    only_the_figure = said | {"data": {"amount": "1 €"}, "where": [strange]}
    file.correct("requirements/1", only_the_figure, documents, "Ana", NOW)
    assert file.case().unproven == {"requirements/1", "dropped/1"}
    file.correct("requirements/1", said, documents, "Ana", NOW)
    assert file.case().unproven == {"dropped/1"}
    # The "no" of a box is not of the next sentence (E-069), and any other "no" is.
    boxes = documents | {"technical": ["☒ SI ☐ NO Se exigirá certificado. No Procede el seguro"]}
    after = {"document": "technical", "page": 1}
    asked = said | {"where": [after | {"quote": "Se exigirá certificado"}]}
    file.correct("requirements/1", asked | {"data": {}}, boxes, "Ana", NOW)
    assert file.case().unproven == {"dropped/1"}
    hidden = said | {"where": [after | {"quote": "Procede el seguro"}]}
    with pytest.raises(NotPossibleError):
        file.correct("requirements/1", hidden | {"data": {}}, boxes, "Ana", NOW)


# T5.16
def test_what_was_removed_or_thrown_out_can_come_back(tmp_path: Path) -> None:
    report, documents = read(NET_WORTH)
    all_of_them = report.lists["risks"]
    dropped = thrown_out(report)
    recovered = {name: value for name, value in dropped.items() if name != "dropped"}
    file = waiting(tmp_path, dropped=[dropped])
    untouched = file.case().version()

    file.answer("risks/2", REMOVE, "Ana", NOW)
    assert risks(file) == [all_of_them[0], *all_of_them[2:]]
    file.correct("risks/2", all_of_them[1], documents, "Ana", NOW)
    assert risks(file) == all_of_them
    file.answer("risks/2", REMOVE, "Ana", NOW)
    file.answer("risks/2", RIGHT, "Ana", NOW)
    assert file.case().version() == untouched

    file.answer("dropped/1", RECOVER, "Ana", NOW)
    assert risks(file) == [*all_of_them, recovered]
    file.answer("dropped/1", RIGHT, "Ana", NOW)
    assert file.case().version() == untouched

    file.correct("dropped/1", recovered | {"what": "Better said"}, documents, "Ana", NOW)
    file.answer("dropped/1", RIGHT, "Ana", NOW)
    file.answer("dropped/1", RECOVER, "Ana", NOW)  # as the person left it
    assert [line["what"] for line in risks(file)][len(all_of_them) :] == ["Better said"]
    for name, said in (("dropped/1", REMOVE), ("risks/1", RECOVER), ("price", REMOVE)):
        with pytest.raises(NotPossibleError):
            file.answer(name, said, "Ana", NOW)
    answer_all(file)
    approve(file)
    assert len(file.final()["changes"]) == 9


# T5.17
def test_the_advice_is_about_the_requirements_that_are_approved(
    openrouter: Imitation,
    new_model: Callable[..., Any],
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """With a real tender and the real contracts of who won it. The model is an imitation."""
    said = {
        "requirements": [
            {"requirement": 1, "asks": "best year", "amount": 40974.39, "years": 3, "similar": []},
            {"requirement": 2, "asks": "turnover", "amount": 58534.84, "years": 3, "similar": []},
        ],
        "similar": [],
    }
    report = Report({**{name: [] for name in LISTS}, "requirements": [WORK, TURNOVER]})
    documents = {"administrative": [""] * 23 + [" ".join(_quotes(WORK, TURNOVER))]}
    source = Source("20697894", "", PRINTS, NOW, DEADLINE)
    trace = Trace(new_model())

    def answers(*orders: int) -> None:
        openrouter.questions.clear()
        lines = [
            one | {"requirement": new}
            for new, one in enumerate((said["requirements"][order] for order in orders), 1)
        ]
        text = json.dumps(said | {"requirements": lines})
        openrouter.plan = [{"choices.0.message.content": text}] * 4

    def advise(now: datetime = NOW) -> None:
        file.advise(trace, THEATRE, CONTRACTS, now)

    answers(0, 1)
    checks, similar = compare(trace, report, THEATRE, CONTRACTS)
    advised = {"advice": advice(report, checks, similar), "similar": similar, "checks": checks}
    file = Approval.open(tmp_path / "files", source, report, documents, advised=advised)

    answers(1)
    with pytest.raises(NotPossibleError, match="already"):
        advise()
    file.answer("requirements/1", REMOVE, "Ana", NOW)
    seen = file.case().version()
    with pytest.raises(NotPossibleError, match="requirements/2"):  # it could change again
        advise()
    answer_all(file)
    with pytest.raises(NotPossibleError, match="advice"):
        approve(file)
    with pytest.raises(NotPossibleError):
        advise(DEADLINE)
    assert openrouter.questions == []  # nothing of that has been paid

    advise()
    assert openrouter.questions
    with pytest.raises(NotPossibleError, match="look at it again"):  # Ana has not seen it
        file.approve(seen, "Ana", NOW)
    now_advised = file.case().advised
    assert now_advised is not None
    assert len(now_advised["checks"]) == 1

    # Luis puts the requirement back while the program is asking.
    file.correct("requirements/2", TURNOVER | {"what": "Turnover"}, documents, "Ana", NOW)

    def slow(*given: Any) -> Any:
        found = compare(*given)
        file.answer("requirements/1", RIGHT, "Luis", NOW)
        return found

    with monkeypatch.context() as patch:
        patch.setattr(approval, "compare", slow)
        advise()
    with pytest.raises(NotPossibleError, match="advice"):
        approve(file)
    answers(0, 1)
    advise()
    approve(file)
    final = file.final()
    assert len(final["requirements"]) == len(final["advised"]["checks"]) == 2


def _quotes(*lines: Line) -> list[str]:
    return [place["quote"] for line in lines for place in line["where"]]


# T5.18
def test_it_can_be_approved_until_the_last_second(tmp_path: Path) -> None:
    assert datetime(2027, 1, 15, 13, tzinfo=UTC) == DEADLINE  # 14:00 in Madrid, in winter
    assert last_moment("2026-07-15", "14:00:00") == datetime(2026, 7, 15, 12, tzinfo=UTC)
    for missing in ((None, None), ("2027-01-15", None), ("", "")):
        with pytest.raises(ValueError, match="deadline"):
            last_moment(*missing)
    file = waiting(tmp_path)
    answer_all(file, now=DEADLINE - SECOND)
    assert file.state(DEADLINE) == "expired"
    for late in (DEADLINE, DEADLINE + timedelta(days=3)):
        with pytest.raises(NotPossibleError, match="time to send the bid"):
            approve(file, now=late)
        with pytest.raises(NotPossibleError):
            file.answer("price", RIGHT, "Ana", late)
    approve(file, now=DEADLINE - SECOND)
    assert file.state(DEADLINE + SECOND) == "approved"  # what was approved in time stays
    other = waiting(tmp_path, TENDERS[1])
    other.reject("We did not have time", "Ana", DEADLINE + SECOND)
    assert other.state(DEADLINE + SECOND) == "rejected"


# T5.18
def test_the_deadline_can_move(tmp_path: Path) -> None:
    file = waiting(tmp_path)
    file.published(PRINTS, DEADLINE + timedelta(days=7), DEADLINE + SECOND)
    answer_all(file, now=DEADLINE + SECOND)
    file.published(PRINTS, DEADLINE - timedelta(days=7), DEADLINE - timedelta(days=8))
    with pytest.raises(NotPossibleError):
        approve(file, now=DEADLINE - timedelta(days=7))


# T5.18
@pytest.mark.parametrize(
    "change",
    [{"administrative": "c" * 64}, {"additional": "c" * 64}],
    ids=["another version", "one more"],
)
def test_other_documents_need_another_reading(tmp_path: Path, change: dict[str, str]) -> None:
    file = waiting(tmp_path)
    answer_all(file)
    written = file.path.read_bytes()
    file.published(PRINTS, DEADLINE, NOW)  # nothing new
    assert file.path.read_bytes() == written
    file.published(PRINTS | change, DEADLINE, NOW)
    assert file.state(NOW) == "outdated"
    with pytest.raises(NotPossibleError, match="documents"):
        approve(file)
    # The new ones have their own file. If the change is taken back, the old one is good again.
    report, documents = read(NET_WORTH)
    source = Source(NET_WORTH, "", PRINTS | change, NOW, DEADLINE)
    assert Approval.open(tmp_path, source, report, documents).path != file.path
    file.published(PRINTS, DEADLINE, NOW)
    approve(file)


# T5.18
def test_that_the_documents_are_the_same_is_asked_every_day(tmp_path: Path) -> None:
    file = waiting(tmp_path)
    answer_all(file)
    day = timedelta(days=1)
    assert file.case().pending(NOW + day) == []
    assert file.case().pending(NOW + day + SECOND) == ["source"]
    with pytest.raises(NotPossibleError, match="source"):
        approve(file, now=NOW + 9 * day)
    file.answer("source", RIGHT, "Ana", NOW + 9 * day)
    approve(file, now=NOW + 9 * day)


# T5.18
def test_a_file_is_left_only_with_what_it_needs(tmp_path: Path) -> None:
    report, documents = read(NET_WORTH)
    for wrong in (
        Source("../../20780311", "", PRINTS, NOW, DEADLINE),
        Source(NET_WORTH, "", PRINTS, NOW, datetime(2027, 1, 15, 14)),  # which country?
        Source(NET_WORTH, "", PRINTS, datetime(2026, 12, 28, 9), DEADLINE),
    ):
        with pytest.raises(ValueError, match=r"tender|zone"):
            Approval.open(tmp_path / "files", wrong, report, documents)
    with pytest.raises(ValueError, match="zone"):
        waiting(tmp_path).published(PRINTS, datetime(2027, 1, 15, 14), NOW)
    with pytest.raises(NotPossibleError):
        Approval(tmp_path / "files" / "nothing.jsonl").case()
    assert not (tmp_path / "files").exists()
