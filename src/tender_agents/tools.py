"""The tools that a model asks for, to look at the documents of a tender again.

The single agent and the team use the same ones (D-089). What the program always looks for by
itself, the contracts of a company and the price, is in `record.py`.

A wrong request gets an explanation of how to ask well, and never stops the agent.
"""

import json
from typing import Any

from tender_agents.model import Message
from tender_agents.quotes import pieces
from tender_agents.report import Documents, shown
from tender_agents.trace import Trace

PAGES_IN_A_TURN = 12  # the most that a tool gives at once
MOST_FOUND = 15  # pages in the answer of a search

TOOLS: list[Message] = [
    {
        "type": "function",
        "function": {
            "name": "search",
            "description": "Says which pages have these words, the best ones first.",
            "parameters": {
                "type": "object",
                "properties": {"words": {"type": "string"}},
                "required": ["words"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "read_pages",
            "description": f"Gives the text of consecutive pages, {PAGES_IN_A_TURN} at most.",
            "parameters": {
                "type": "object",
                "properties": {
                    "document": {"type": "string", "enum": ["administrative", "technical"]},
                    "first": {"type": "integer"},
                    "last": {"type": "integer"},
                },
                "required": ["document", "first", "last"],
            },
        },
    },
]


class ToolError(ValueError):
    """The request cannot be answered. The text is for whoever asked."""


def search(documents: Documents, words: str) -> list[tuple[str, int, int]]:
    """The pages with more of the words: document, page and how many different ones it has."""
    wanted = {piece[:6] for piece in pieces(words) if len(piece) > 2 or piece[0].isdigit()}
    found = []
    for name, pages in documents.items():
        for number, text in enumerate(pages, 1):
            has = wanted & {piece[:6] for piece in pieces(text)}
            if has:
                found.append((name, number, len(has)))
    return sorted(found, key=lambda one: (-one[2], one[0], one[1]))[:MOST_FOUND]


def found_by(documents: Documents, words: str) -> str:
    """The answer of a search, as a model reads it."""
    lines = [f"{name}, page {page}: {has} words" for name, page, has in search(documents, words)]
    return "\n".join(lines) or "No page has those words."


def places_of(documents: Documents, document: str, first: int, last: int) -> dict[str, list[int]]:
    """The pages that a request can open, which are PAGES_IN_A_TURN at most."""
    if document not in documents:
        raise ToolError(f"There is no {document!r}. The documents are {', '.join(documents)}.")
    first = max(1, first)
    last = min(last, first + PAGES_IN_A_TURN - 1, len(documents[document]))
    if last < first:
        raise ToolError(f"Those pages do not exist. It has {len(documents[document])} pages.")
    return {document: list(range(first, last + 1))}


def use(trace: Trace, documents: Documents, call: dict[str, Any]) -> str:
    """Runs the tool that a model asks for, and writes down which pages it opened (E-012)."""
    name = call["function"]["name"]
    try:
        asked = json.loads(call["function"]["arguments"])
        if name == "search":
            words = str(asked["words"])
            trace.note("search", words=words, found=len(search(documents, words)))
            return found_by(documents, words)
        if name == "read_pages":
            places = places_of(
                documents, str(asked["document"]), int(asked["first"]), int(asked["last"])
            )
            trace.note("open pages", pages=places)
            return shown(documents, places)
        return f"There is no tool called {name}."
    except ToolError as error:
        trace.note("wrong request", tool=name)
        return f"Wrong request: {error}"
    except (ValueError, KeyError, TypeError, OverflowError) as error:
        trace.note("wrong request", tool=name)
        return f"Wrong request: {error!r}. The documents are {', '.join(documents)}."
