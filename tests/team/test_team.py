"""The team, without paying anything: who fails, the money, the reviewer and what leaves."""

import os
import subprocess
import sys
from collections.abc import Callable
from dataclasses import replace
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from threading import Thread
from typing import Any

import pytest

from tender_agents.budget import RoundLimitError
from tender_agents.model import Model, ModelError
from tender_agents.pdf import read_pages
from tender_agents.recordings import Recordings
from tender_agents.report import ReportError
from tender_agents.settings import read_settings
from tender_agents.team import Done, read_as_team
from tender_agents.trace import Trace
from tests.client.imitation import Imitation
from tests.client.test_limit import LONGEST, REPORT_LIMIT
from tests.documents.pages import ANNOUNCEMENT
from tests.repository.files import ROOT
from tests.team.agents import CLASH, FIRST, SAID, SECOND, USELESS, VALUE, WEIGHT, Agents, line

NewModel = Callable[..., Model]
PAGES = read_pages(ANNOUNCEMENT)
DOCUMENTS = {"administrative": PAGES, "technical": PAGES}
READERS = ("access", "money", "general", "contradictions")
WHAT = [FIRST["what"], SECOND["what"], CLASH["what"]]


def long_tender() -> dict[str, list[str]]:
    """As long as the longest one of the audit, with the words of the announcement."""
    size = sum(map(len, PAGES))
    return {"administrative": PAGES * (LONGEST // size), "technical": PAGES}


@pytest.fixture
def desk(new_model: NewModel, tmp_path: Path) -> Callable[..., Trace]:
    """Where a team works. All the desks of a test keep the same recordings."""

    def create(**changes: Any) -> Trace:
        return Trace(replace(new_model(**changes), recordings=Recordings(tmp_path / "answers")))

    return create


def warnings(done: Done) -> list[str]:
    return [line["what"] for line in done.report.lists["risks"]]


# T5.8
@pytest.mark.parametrize(
    ("useless", "kept"),
    [
        ((), WHAT),
        (("money",), WHAT[2:]),
        (("general",), WHAT),
        (("contradictions",), WHAT[:2]),
        (("review",), WHAT),
        (("money", "contradictions"), []),
    ],
)
def test_without_some_agents_the_report_says_what_nobody_did(
    openrouter: Imitation, desk: Callable[..., Trace], useless: tuple[str, ...], kept: list[str]
) -> None:
    said: dict[str, Any] = dict.fromkeys(useless, USELESS)
    agents = Agents(openrouter, **said)
    done = read_as_team(desk(), DOCUMENTS)
    assert done.missing == sorted(useless)
    assert warnings(done) == kept
    assert done.report.lists["requirements"] == SAID["access"]["requirements"]
    assert done.report.absent == ["team"]
    assert done.dropped == []
    # Who fails is asked again twice, and nobody else is. Without warnings there is no review.
    working = {*READERS, *(["review"] if kept else [])}
    assert agents.asked == {name: 3 if name in useless else 1 for name in working}


# T5.8
def test_the_general_reader_gives_what_the_others_missed_and_repeats_nothing(
    openrouter: Imitation, desk: Callable[..., Trace]
) -> None:
    missed = {**VALUE, "kind": "team", "what": "The team"}
    Agents(
        openrouter,
        access={"requirements": [VALUE], "documents": [], "absent": ["team", "certificate"]},
        general={
            "requirements": [VALUE, missed], "documents": [], "risks": [FIRST, SECOND],
            "price": [WEIGHT], "absent": ["certificate", "habilitation"],
        },
    )  # fmt: skip
    done = read_as_team(desk(), DOCUMENTS)
    assert done.report.lists["requirements"] == [VALUE, missed]
    assert done.report.lists["price"] == [WEIGHT]
    assert warnings(done) == WHAT
    # What one of them found is not absent, even if another one says so.
    assert done.report.absent == ["certificate", "habilitation"]


# T5.12
def test_a_contradiction_seen_in_the_two_calls_is_told_once(
    openrouter: Imitation, desk: Callable[..., Trace]
) -> None:
    """The first call cites other sentences of the same page, and the values the other way round."""
    seen = line("contradiction", "Seen", {"first": "60%", "second": "847.583"}, 1, PAGES[0][:60])
    general = SAID["general"] | {"risks": [seen]}
    Agents(openrouter, general=general)
    done = read_as_team(desk(), DOCUMENTS)
    assert warnings(done) == [*WHAT[:2], "Seen"]


# T5.8
def test_without_the_reader_of_the_access_there_is_no_report(
    openrouter: Imitation, desk: Callable[..., Trace]
) -> None:
    agents = Agents(openrouter, access=USELESS)
    with pytest.raises(ReportError, match="requirements"):
        read_as_team(desk(), DOCUMENTS)
    assert agents.asked == {"access": 3, "money": 1, "general": 1, "contradictions": 1}


# T5.8
@pytest.mark.parametrize("failure", ["busy", "cut"])
@pytest.mark.parametrize("name", [*READERS, "review"])
def test_without_the_provider_it_stops_and_goes_on_from_there(
    openrouter: Imitation, desk: Callable[..., Trace], name: str, failure: str
) -> None:
    said: dict[str, Any] = {name: failure}
    Agents(openrouter, **said)
    with pytest.raises(ModelError):
        read_as_team(desk(), DOCUMENTS)
    agents = Agents(openrouter)
    done = read_as_team(desk(), DOCUMENTS)
    assert (warnings(done), done.missing) == (WHAT, [])
    assert agents.asked == dict.fromkeys({name, "review"}, 1)


# T5.9
def test_the_longest_tender_is_read_by_everybody_on_the_worst_day(
    openrouter: Imitation, desk: Callable[..., Trace]
) -> None:
    """The most that three calls can cost does not fit in a report, but what they cost does."""
    dear = read_settings().routes[1:]
    # Slow, so nobody comes back before the others ask for their money.
    agents = Agents(openrouter, slow=0.5)
    done = read_as_team(desk(routes=dear), long_tender())
    assert (warnings(done), done.missing) == (WHAT, [])
    assert agents.asked == dict.fromkeys([*READERS, "review"], 1)
    assert REPORT_LIMIT / 5 < openrouter.bill <= REPORT_LIMIT


# T5.9
def test_a_team_without_money_for_a_call_does_not_wait_for_ever(
    openrouter: Imitation, desk: Callable[..., Trace]
) -> None:
    agents = Agents(openrouter)
    with pytest.raises(ReportError, match="next call can cost"):
        read_as_team(desk(report_limit=0.005), DOCUMENTS)
    assert not agents.asked


# T5.9
@pytest.mark.parametrize(("limit", "calls"), [(0.027, 2), (0.030, 3)])
def test_the_money_of_the_round_stops_the_team_and_is_not_a_failure_of_an_agent(
    openrouter: Imitation, desk: Callable[..., Trace], limit: float, calls: int
) -> None:
    """It ends with a reader still to ask, and with only the reviewer left."""
    first = Agents(openrouter)
    trace = desk(round_limit=limit)
    with pytest.raises(RoundLimitError):
        read_as_team(trace, long_tender())
    assert not [step for step in trace.steps if "lost" in step]
    assert 0 < openrouter.bill <= limit
    assert first.asked.total() == calls
    assert not first.asked["review"]
    second = Agents(openrouter)
    done = read_as_team(desk(), long_tender())
    assert (warnings(done), done.missing) == (WHAT, [])
    # What was paid is not paid again.
    assert first.asked + second.asked == dict.fromkeys([*READERS, "review"], 1)


def _wrong(number: Any = 1, why: Any = "It is the value", **place: Any) -> dict[str, Any]:
    return {"number": number, "wrong": True, "why": why, "where": [FIRST["where"][0] | place]}


# T5.10
@pytest.mark.parametrize(
    ("wrong", "dropped"),
    [
        ([_wrong()], [0]),
        ([_wrong(3), _wrong(1)], [0, 2]),
        ([_wrong(), _wrong()], [0]),
        # The sentence is in the tender, but on another page.
        ([_wrong(page=3)], [0]),
        ([_wrong(page=77)], [0]),
        # Without a real sentence, the warning stays.
        ([_wrong(quote="El contratista no tiene ninguna penalidad")], []),
        ([_wrong(quote="de")], []),
        ([_wrong(quote="")], []),
        ([_wrong(document="another")], []),
        # Without a reason, too.
        ([_wrong(why="")], []),
        ([_wrong(why=None)], []),
        # And without the number of one warning.
        ([_wrong(0), _wrong(4), _wrong(-1), _wrong("1"), _wrong(True), _wrong(1.0)], []),
        ([_wrong() | {"where": None}, _wrong() | {"where": []}, _wrong() | {"where": {}}], []),
        # It checked the warning and it is right, or it is not clear what it says.
        ([_wrong() | {"wrong": said} for said in (False, None, "true", "no", 1)], []),
        ([{"number": 1, "wrong": False, "about": "The value"}, _wrong(2)], [1]),
        # One without shape does not save the others.
        ([None, _wrong(quote="de"), _wrong(2)], [1]),
    ],
)
def test_a_warning_is_only_thrown_out_with_a_sentence_of_the_tender(
    openrouter: Imitation, desk: Callable[..., Trace], wrong: list[Any], dropped: list[int]
) -> None:
    Agents(openrouter, review={"checked": wrong})
    done = read_as_team(desk(), DOCUMENTS)
    assert warnings(done) == [what for number, what in enumerate(WHAT) if number not in dropped]
    # What is thrown out is told apart, with the reason and where it is.
    assert [line["what"] for line in done.dropped] == [WHAT[number] for number in dropped]
    for one in done.dropped:
        assert one["dropped"]["why"] == "It is the value"
        assert one["dropped"]["proof"] == FIRST["where"][0]
    assert done.missing == []


# T5.10
@pytest.mark.parametrize(
    ("printed", "dropped"), [("☐ SI ☒ NO Se paga una vez", 1), ("No Se paga una vez", 0)]
)
def test_the_reviewer_can_prove_it_with_the_sentence_after_a_box(
    openrouter: Imitation, desk: Callable[..., Trace], printed: str, dropped: int
) -> None:
    documents = DOCUMENTS | {"technical": [printed]}
    proof = _wrong(quote="Se paga una vez", document="technical")
    Agents(openrouter, review={"checked": [proof]})
    assert len(read_as_team(desk(), documents).dropped) == dropped


# T5.10
def test_the_reviewer_has_the_whole_tender_and_every_warning(
    openrouter: Imitation, desk: Callable[..., Trace]
) -> None:
    agents = Agents(openrouter)
    read_as_team(desk(), DOCUMENTS)
    asked = dict(agents.questions)
    text = asked["review"]["messages"][1]["content"]
    tender = asked["access"]["messages"][1]["content"]
    assert text.startswith(tender)
    for number, what in enumerate(WHAT, 1):
        [one] = [line for line in text.splitlines() if what in line]
        assert f'"number": {number},' in one


# What a program that uses the team does, in a process of its own: the library reads its
# variables only once.
PROGRAM = """
import contextlib, sys, tempfile
from pathlib import Path
from dataclasses import replace
from langchain_core.tracers.langchain import wait_for_all_tracers
from tender_agents import team
from tender_agents.budget import Budget
from tender_agents.model import Model
from tender_agents.settings import read_settings
from tender_agents.trace import Trace
from tests.client.imitation import running
from tests.team.agents import Agents

if sys.argv[1] == "open":
    team.tracing_context = lambda **_: contextlib.nullcontext()
with running() as openrouter, tempfile.TemporaryDirectory() as folder:
    Agents(openrouter)
    settings = replace(read_settings(), address=openrouter.address)
    trace = Trace(Model(settings, Budget(Path(folder) / "ledger", "report", 0.1, 40, 1)))
    done = team.read_as_team(trace, {"administrative": ["Valor estimado: 847.583"]})
    wait_for_all_tracers()
    print(len(done.report.lists["risks"]))
"""


# T5.11
@pytest.mark.parametrize("guard", ["closed", "open"])
def test_nothing_of_the_team_is_sent_to_its_maker(guard: str) -> None:
    """With the door open on purpose something arrives, so the test would see it."""
    received = []

    class Handler(BaseHTTPRequestHandler):
        def do_POST(self) -> None:
            self.rfile.read(int(self.headers.get("Content-Length") or 0))
            self._told()

        def do_GET(self) -> None:
            self._told()

        def _told(self) -> None:
            received.append(self.path)
            self.send_response(202)
            self.send_header("Content-Length", "0")
            self.end_headers()

        def log_message(self, *arguments: Any) -> None:
            pass

    server = HTTPServer(("127.0.0.1", 0), Handler)
    Thread(target=server.serve_forever, daemon=True).start()
    address = f"http://127.0.0.1:{server.server_port}"
    environment = os.environ | {
        "LANGSMITH_TRACING": "true",
        "LANGCHAIN_TRACING_V2": "true",  # its old name still works
        "LANGSMITH_API_KEY": "made-up",
        "LANGSMITH_ENDPOINT": address,
        "PYTHONPATH": f"{ROOT / 'src'}:{ROOT}",
    }
    result = subprocess.run(
        [sys.executable, "-c", PROGRAM, guard],
        env=environment, cwd=ROOT, capture_output=True, text=True, timeout=60, check=False,
    )  # fmt: skip
    server.shutdown()
    server.server_close()
    assert result.returncode == 0, result.stderr
    assert int(result.stdout) > 0, "the team did not work, so this proves nothing"
    assert bool(received) == (guard == "open")
