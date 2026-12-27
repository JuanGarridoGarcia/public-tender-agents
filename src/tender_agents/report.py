"""The report of an agent: its lists, read from what the model wrote.

What does not have the shape of a line is thrown away and told. Nothing is corrected here: a wrong
page or a wrong figure stays as the model wrote it, so that the evaluation can see it.
"""

import json
from collections.abc import Sequence
from dataclasses import dataclass, field
from typing import Any

from tender_agents.quotes import pieces

LISTS = ("requirements", "risks", "price", "documents")
OPTIONAL = ("lot", "condition")

type Documents = dict[str, list[str]]


class ReportError(RuntimeError):
    """The answer was paid and it is not a report."""


@dataclass
class Report:
    lists: dict[str, list[dict[str, Any]]] = field(default_factory=dict)
    absent: list[str] = field(default_factory=list)
    refused: list[str] = field(default_factory=list)  # what had no shape, and why

    def content(self) -> dict[str, Any]:
        return {**self.lists, "absent": self.absent}


def shown(documents: Documents, places: dict[str, list[int]]) -> str:
    """The text of some pages, each one with its mark."""
    return "\n\n".join(
        f"[{name} document, page {number}]\n{documents[name][number - 1]}"
        for name, numbers in places.items()
        for number in numbers
    )


def all_pages(documents: Documents) -> dict[str, list[int]]:
    return {name: list(range(1, len(pages) + 1)) for name, pages in documents.items()}


def versions(text: str) -> list[dict[str, Any]]:
    """The JSON objects of an answer. It is one, but the model can correct itself (E-068)."""
    found: list[dict[str, Any]] = []
    start = text.find("{")
    try:
        while start >= 0:
            content, end = json.JSONDecoder().raw_decode(text, start)
            found.append(content)
            start = text.find("{", end)
    except ValueError as error:
        raise ReportError(f"the answer is not JSON: {error}") from None
    if not found:
        raise ReportError("the answer is not JSON: it has no object")
    return found


def read_object(text: str, lists: Sequence[str] = LISTS) -> dict[str, Any]:
    """The JSON object that has the lists of a report, even with some words around it.

    If there are several versions it is the last one, and only if all of them are whole.
    """
    content = versions(text)[-1]
    if not isinstance(content, dict) or not all(
        isinstance(content.get(one), list) for one in lists
    ):
        raise ReportError(f"the answer does not have its lists: {', '.join(lists)}")
    return content


def read_report(text: str, lists: Sequence[str] = LISTS) -> Report:
    """The lists that an agent was asked for, which are all of them if it works alone."""
    content = read_object(text, lists)
    report = Report({name: [] for name in lists})
    for name in lists:
        for line in content[name]:
            try:
                report.lists[name].append(read_line(line))
            except (AttributeError, KeyError, TypeError, ValueError) as error:
                report.refused.append(f"{name}: {error!r} in {json.dumps(line)[:200]}")
    absent = content.get("absent")
    report.absent = [str(kind) for kind in absent] if isinstance(absent, list) else []
    return report


def read_contradictions(text: str) -> Report:
    """The answer of the second look. A contradiction needs a place and two different values."""
    report = Report({"risks": []})
    for said in read_object(text, ["contradictions"])["contradictions"]:
        try:
            line = read_line(said | {"kind": "contradiction"})
            line["data"] = {name: line["data"][name] for name in ("first", "second")}
            if not line["where"] or pieces(line["data"]["first"]) == pieces(line["data"]["second"]):
                raise ValueError("no place, or the same value twice")
            report.lists["risks"].append(line)
        except (AttributeError, KeyError, TypeError, ValueError) as error:
            report.refused.append(f"contradictions: {error!r} in {json.dumps(said)[:200]}")
    return report


def read_line(line: Any) -> dict[str, Any]:
    return {
        **{name: str(line[name]) for name in OPTIONAL if line.get(name)},
        "kind": str(line["kind"]),
        "what": str(line["what"]),
        "data": {
            str(name): str(value)
            for name, value in (line.get("data") or {}).items()
            if value not in (None, "", [], {})  # "level": "" says nothing
        },
        "where": [
            {
                "document": str(place["document"]),
                "page": int(place["page"]),
                "quote": str(place["quote"]),
            }
            for place in line["where"]
        ],
    }
