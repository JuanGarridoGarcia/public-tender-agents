"""One agent reads the tender alone. The team of phase F5 has to beat it with the same budget.

There are three ways of giving it the documents (L-09): the whole tender in one call, looking for
pages with tools, or a few pages at a time and then joining the notes. The first one can have a
second look, only for contradictions (D-068).
"""

import json
from collections.abc import Callable
from importlib.resources import files
from typing import Any

from tender_agents.budget import LimitReachedError, RoundLimitError
from tender_agents.citations import on_their_pages
from tender_agents.model import Answer, Message
from tender_agents.quotes import pieces
from tender_agents.report import (
    Documents,
    Report,
    ReportError,
    all_pages,
    read_contradictions,
    read_object,
    read_report,
    shown,
    versions,
)
from tender_agents.tools import TOOLS, use
from tender_agents.trace import Places, Trace

MOST_TURNS = 20
PAGES_IN_A_GROUP = 12


def prompt(*names: str) -> str:
    folder = files("tender_agents") / "prompts"
    return "".join((folder / f"{name}.md").read_text(encoding="utf-8") for name in names)


def _asked(task: str, question: str) -> list[Message]:
    return [{"role": "system", "content": task}, {"role": "user", "content": question}]


def _whole[T](
    trace: Trace, name: str, messages: list[Message], answer: Answer, read: Callable[[str], T]
) -> T:
    """What the answer says. If it cannot be read, the model has two more chances (D-105)."""
    try:
        return _read(trace, answer, read)
    except ReportError as error:
        again = f"That answer cannot be used: {error}. Write it again, whole and shorter."
        told = [*messages, answer.message, {"role": "user", "content": again}]
    try:
        return _read(trace, trace.ask(f"{name}, again", told), read)
    except ReportError as error:
        # From the start: with its own answer in front, it can copy the same mistake (E-072).
        last = f"Two answers could not be used: {error}. Write one JSON object, whole and shorter."
        try:
            answer = trace.ask(f"{name}, last", [*messages, {"role": "user", "content": last}])
        except RoundLimitError:
            raise
        except LimitReachedError:  # what is lost is the answer, as if there were no third chance
            raise error from None
    return _read(trace, answer, read)


def asked_twice[T](
    trace: Trace, name: str, task: str, question: str, read: Callable[[str], T]
) -> T:
    messages = _asked(task, question)
    return _whole(trace, name, messages, trace.ask(name, messages), read)


def _read[T](trace: Trace, answer: Answer, read: Callable[[str], T]) -> T:
    if answer.cut_short:
        raise ReportError("it reached the maximum length, so it is not whole")
    said = read(answer.text)
    if (given := len(versions(answer.text))) > 1:
        trace.note("the last version is used", given=given)
    return said


def read_whole(trace: Trace, documents: Documents) -> Report:
    """The whole tender in one call. It sees everything, and it cannot look again."""
    places = all_pages(documents)
    messages = _asked(prompt("report"), shown(documents, places))
    trace.note("give pages", pages=places)
    return _whole(trace, "report", messages, trace.ask("report", messages), read_report)


def read_searching(trace: Trace, documents: Documents) -> Report:
    """It decides which pages to open. It can look again, and it can miss a page."""
    index = "\n".join(f"- {name}: {len(pages)} pages" for name, pages in documents.items())
    messages = _asked(prompt("report", "search"), f"The documents:\n{index}")
    for turn in range(1, MOST_TURNS + 1):
        answer = trace.ask(f"turn {turn}", messages, TOOLS)
        if not answer.tool_calls and trace.pages():
            return _whole(trace, "report", messages, answer, read_report)
        messages = [*messages, answer.message]
        if not answer.tool_calls:  # it answers about a tender that it has not read (E-012)
            again = "You have not opened any page. Read the documents with the tools first."
            messages.append({"role": "user", "content": again})
        for call in answer.tool_calls:
            given = use(trace, documents, call)
            messages.append({"role": "tool", "tool_call_id": call["id"], "content": given})
    if not trace.pages():
        raise ReportError("it did not open any page")
    messages.append({"role": "user", "content": "Stop reading. Write the report now."})
    return _whole(trace, "report", messages, trace.ask("report", messages), read_report)


def groups(documents: Documents) -> list[Places]:
    """Consecutive pages. Each group starts with the last page of the one before.

    So a clause that goes on in the next page is whole in one of the two.
    """
    step = PAGES_IN_A_GROUP - 1
    return [
        {name: list(range(first, min(first + step, len(pages)) + 1))}
        for name, pages in documents.items()
        for first in range(1, max(2, len(pages)), step)
    ]


def read_in_groups(trace: Trace, documents: Documents) -> Report:
    """It reads every page, a few at a time, and then writes the report with its notes."""
    notes = []
    for places in groups(documents):
        messages = _asked(prompt("report", "notes"), shown(documents, places))
        trace.note("give pages", pages=places)
        name = "notes of " + ", ".join(f"{one} {n[0]} to {n[-1]}" for one, n in places.items())
        try:
            notes.append(_whole(trace, name, messages, trace.ask(name, messages), read_object))
        except ReportError as error:  # the other pages are still worth it
            trace.note("lost pages", lost=places, why=str(error))
    if not notes:
        raise ReportError("no group of pages gave any notes")
    everything = "\n\n".join(json.dumps(one, ensure_ascii=False) for one in notes)
    messages = _asked(prompt("report", "join"), everything)
    return _whole(trace, "report", messages, trace.ask("report", messages), read_report)


def read_twice(trace: Trace, documents: Documents) -> Report:
    """The whole tender in one call, and then again only to find where it contradicts itself."""
    report = read_whole(trace, documents)
    messages = _asked(prompt("contradictions"), shown(documents, all_pages(documents)))
    name = "contradictions"
    try:
        found = _whole(trace, name, messages, trace.ask(name, messages), read_contradictions)
    except RoundLimitError:
        raise
    except (ReportError, LimitReachedError) as error:  # the first report is still good
        trace.note("lost look", lost=name, why=str(error))
        return report
    new = add_contradictions(report.lists["risks"], found.lists["risks"])
    trace.note("join", found=len(found.lists["risks"]), new=new)
    report.refused += found.refused
    return report


def add_contradictions(risks: list[dict[str, Any]], found: list[dict[str, Any]]) -> int:
    """Puts them with the risks, each one only once, and says how many were new."""
    before = len(risks)
    for line in found:
        if not any(_is_same(line, known) for known in risks):
            risks.append(line)
    return len(risks) - before


def _is_same(some: dict[str, Any], other: dict[str, Any]) -> bool:
    """Whether two contradictions are the same: the same values, in any order, and a common page."""
    values, pages = [], []
    for line in (some, other):
        values.append(sorted(pieces(value) for value in line["data"].values()))
        pages.append({(place["document"], place["page"]) for place in line["where"]})
    return some["kind"] == other["kind"] and values[0] == values[1] and bool(pages[0] & pages[1])


WAYS: dict[str, Callable[[Trace, Documents], Report]] = {
    "whole": read_whole,
    "searching": read_searching,
    "groups": read_in_groups,
    "twice": read_twice,
}


def read_tender(way: str, trace: Trace, documents: Documents) -> Report:
    """The report of the agent, with the page of each sentence checked (D-067)."""
    report, moved = on_their_pages(WAYS[way](trace, documents), documents)
    trace.note("check the pages", moved=moved)
    return report
