"""A team reads the tender: three readers at once, and a reviewer.

One reader looks only for what leaves the company out, and another one only for the money. The
general one answers every question, so what one of them misses has a second chance. It works in two
calls, as the single agent does (D-068): the whole report, and then only the contradictions.

The order is fixed (D-091), so the program decides who works, and never a model. LangGraph runs it
(D-092): it starts the readers at once, waits for them and keeps what each one said.

If the reader of the money or the general one fail, the report goes on and says what is missing.
Without the one of the access there is no report: a list without requirements would look like a
tender that asks for nothing. If the reviewer fails, all the warnings stay. Running it again with
the same recordings pays only for what is missing.
"""

import json
from collections.abc import Callable
from dataclasses import asdict, dataclass
from functools import cache, partial
from typing import Annotated, Any, Protocol, TypedDict

from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph
from langgraph.runtime import Runtime
from langsmith import tracing_context

from tender_agents.budget import LimitReachedError, RoundLimitError
from tender_agents.citations import on_their_pages
from tender_agents.joining import add_lines
from tender_agents.quotes import is_on_page
from tender_agents.report import (
    LISTS,
    Documents,
    Report,
    ReportError,
    all_pages,
    read_contradictions,
    read_object,
    read_report,
    shown,
)
from tender_agents.single import add_contradictions, asked_twice, prompt
from tender_agents.trace import Trace

NEEDED = "access"  # without what it says, there is no report


@dataclass(frozen=True)
class Reader:
    """One question about the whole tender."""

    prompts: tuple[str, ...]
    read: Callable[[str], Report]


READERS = {
    "access": Reader(("access", "line"), partial(read_report, lists=("requirements", "documents"))),
    "money": Reader(("money", "line"), partial(read_report, lists=("risks", "price"))),
    "general": Reader(("report",), read_report),
    "contradictions": Reader(("contradictions",), read_contradictions),  # the general one, again
}


def _both[T](some: dict[str, T], others: dict[str, T]) -> dict[str, T]:
    return some | others


class State(TypedDict, total=False):
    """What the team knows. It never has the text of the tender, and it can be written as JSON."""

    said: Annotated[dict[str, dict[str, Any]], _both]  # by each reader
    lost: Annotated[dict[str, str], _both]  # who failed, and why
    report: dict[str, Any]
    dropped: list[dict[str, Any]]  # the warnings that the reviewer threw out, and why


@dataclass(frozen=True)
class Desk:
    """What every agent has in front of it."""

    trace: Trace
    documents: Documents

    def ask[T](self, name: str, task: str, question: str, read: Callable[[str], T]) -> T:
        return asked_twice(self.trace, name, task, question, read)


class _Node(Protocol):
    def __call__(self, state: State, runtime: Runtime[Desk]) -> State: ...


def _reader(name: str) -> _Node:
    reader = READERS[name]

    def look(state: State, runtime: Runtime[Desk]) -> State:
        desk = runtime.context
        places = all_pages(desk.documents)
        desk.trace.note("give pages", to=name, pages=places)
        try:
            question = shown(desk.documents, places)
            said = desk.ask(name, prompt(*reader.prompts), question, reader.read)
        except RoundLimitError:
            raise
        except (ReportError, LimitReachedError) as error:
            desk.trace.note("lost look", lost=name, why=str(error))
            return {"lost": {name: str(error)}}
        return {"said": {name: asdict(said)}}

    return look


def _join(state: State, runtime: Runtime[Desk]) -> State:
    """One report with what they said. Each sentence goes to its real page (D-067)."""
    said, lost = state.get("said", {}), state.get("lost", {})
    if NEEDED not in said:
        raise ReportError(f"nobody read the requirements: {lost.get(NEEDED)}")
    report = Report({name: [] for name in LISTS})
    for name in READERS:
        if name not in said:
            continue
        report.refused += said[name]["refused"]
        for part, lines in said[name]["lists"].items():
            if name == "contradictions":
                add_contradictions(report.lists[part], lines)
            else:
                add_lines(report.lists[part], lines)
    # What one of them did not find can be in the list of another one.
    found = {line["kind"] for line in report.lists["requirements"]}
    absent = [kind for name in READERS if name in said for kind in said[name]["absent"]]
    report.absent = [kind for kind in dict.fromkeys(absent) if kind not in found]
    report, moved = on_their_pages(report, runtime.context.documents)
    count = {name: len(lines) for name, lines in report.lists.items()}
    runtime.context.trace.note("join", lines=count, moved=moved)
    return {"report": asdict(report)}


def _review(state: State, runtime: Runtime[Desk]) -> State:
    return review(state["report"], runtime.context)


def review(report: dict[str, Any], desk: Desk) -> State:
    """Throws out the warnings that a sentence of the tender proves wrong, and keeps them apart."""
    risks = report["lists"]["risks"]
    if not risks:
        return {"dropped": []}
    warnings = "\n".join(
        json.dumps({"number": number} | line, ensure_ascii=False)
        for number, line in enumerate(risks, 1)
    )
    question = f"{shown(desk.documents, all_pages(desk.documents))}\n\n# The warnings\n\n{warnings}"
    try:
        wrong = desk.ask("review", prompt("review"), question, _read_review)
    except RoundLimitError:
        raise
    except (ReportError, LimitReachedError) as error:
        desk.trace.note("lost look", lost="review", why=str(error))
        return {"lost": {"review": str(error)}, "dropped": []}
    out = {}
    for one in wrong:
        proof = _proof(one, desk.documents)
        if proof and 1 <= one["number"] <= len(risks):
            out[one["number"]] = {"why": one["why"], "proof": proof}
    kept = [line for number, line in enumerate(risks, 1) if number not in out]
    dropped = [risks[number - 1] | {"dropped": reason} for number, reason in sorted(out.items())]
    desk.trace.note("review", warnings=len(risks), wrong=len(wrong), dropped=sorted(out))
    lists = report["lists"] | {"risks": kept}
    return {"report": report | {"lists": lists}, "dropped": dropped}


def _read_review(text: str) -> list[dict[str, Any]]:
    """What the reviewer calls wrong. What has no shape is left out, so that warning stays.

    It has to answer about every warning, so it looks at all of them, but only these count.
    """
    found = []
    for one in read_object(text, ["checked"])["checked"]:
        try:
            if one["wrong"] is not True:
                continue
            place = one["where"][0] if isinstance(one["where"], list) else one["where"]
            where = {
                "document": str(place["document"]),
                "page": int(place["page"]),
                "quote": str(place["quote"]),
            }
            # "true" is also a 1 for Python, and it would throw out the first warning.
            if type(one["number"]) is int and one["why"]:
                found.append({"number": one["number"], "why": str(one["why"]), "where": where})
        except (IndexError, KeyError, TypeError, ValueError, OverflowError):
            continue
    return found


def _proof(one: dict[str, Any], documents: Documents) -> dict[str, Any] | None:
    """Its sentence, if it is in the tender. The reviewer cannot throw out a warning without it."""
    report, _ = on_their_pages(Report({"risks": [{"where": [one["where"]]}]}), documents)
    place: dict[str, Any] = report.lists["risks"][0]["where"][0]
    pages = documents.get(place["document"], [])
    there = 1 <= place["page"] <= len(pages)
    return place if there and is_on_page(place["quote"], pages[place["page"] - 1]) else None


@cache
def team() -> CompiledStateGraph[State, Desk, State, State]:
    """The readers at once, then the program joins them, and then the reviewer."""
    graph = StateGraph(State, context_schema=Desk)
    for name in READERS:
        graph.add_node(name, _reader(name))
        graph.add_edge(START, name)
    graph.add_node("join", _join)
    graph.add_edge(list(READERS), "join")
    graph.add_node("review", _review)
    graph.add_edge("join", "review")
    graph.add_edge("review", END)
    return graph.compile()


@dataclass(frozen=True)
class Done:
    """The report of the team, and what whoever reads it has to know."""

    report: Report
    dropped: list[dict[str, Any]]  # the warnings that the reviewer threw out, and why
    missing: list[str]  # what nobody did: "money", "general", "contradictions", "review"


def read_as_team(trace: Trace, documents: Documents) -> Done:
    # LangGraph brings a library that can send every step to a service. Here it never does.
    with tracing_context(enabled=False):
        done = team().invoke({"said": {}, "lost": {}}, context=Desk(trace, documents))
    return Done(Report(**done["report"]), done["dropped"], sorted(done["lost"]))
