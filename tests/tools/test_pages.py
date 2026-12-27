"""What an agent asks for to look at a tender again (D-089)."""

import json
from pathlib import Path
from typing import Any

import pytest

from tender_agents.budget import Budget
from tender_agents.model import Model
from tender_agents.pdf import read_pages
from tender_agents.report import Documents
from tender_agents.settings import read_settings
from tender_agents.tools import TOOLS, use
from tender_agents.trace import Trace
from tests.documents.pages import ANNOUNCEMENT


@pytest.fixture(scope="module")
def documents() -> Documents:
    announcement = read_pages(ANNOUNCEMENT)
    # A real document has 3 pages, and here it is repeated until it is longer than one answer.
    return {"administrative": announcement * 10, "technical": announcement}


@pytest.fixture
def trace(tmp_path: Path) -> Trace:
    # Without any money: a tool that called the model would fail.
    return Trace(Model(read_settings(), Budget(tmp_path / "ledger.jsonl", "tools", 0, 0, 0)))


def ask(trace: Trace, documents: Documents, name: str, given: Any) -> str:
    text = given if isinstance(given, str) else json.dumps(given)
    return use(trace, documents, {"id": "1", "function": {"name": name, "arguments": text}})


# T5.3
@pytest.mark.parametrize(
    ("name", "given"),
    [
        ("read_pages", {"document": "../../etc/passwd", "first": 1, "last": 2}),
        ("read_pages", {"document": "technical", "first": 4, "last": 9}),
        ("read_pages", {"document": "technical", "first": 3, "last": 1}),
        ("read_pages", {"document": "technical", "first": "one", "last": 2}),
        ("read_pages", '{"document": "technical", "first": 1e999, "last": 2}'),
        ("read_pages", {"document": "technical"}),
        ("read_pages", "not even JSON"),
        ("read_pages", "[1, 2]"),
        ("search", {}),
        ("search", "null"),
        ("delete", {}),
    ],
)
def test_a_wrong_request_is_explained_and_opens_nothing(
    name: str, given: Any, trace: Trace, documents: Documents
) -> None:
    said = ask(trace, documents, name, given)
    assert "Wrong request" in said or "no tool" in said
    assert "BOE" not in said
    assert trace.pages() == {}
    # The agent can go on: the next request is a good one.
    assert "[technical document, page 2]" in ask(
        trace, documents, "read_pages", {"document": "technical", "first": 2, "last": 2}
    )
    assert trace.pages() == {"technical": [2]}


# T5.3
def test_an_answer_has_a_limit(trace: Trace, documents: Documents) -> None:
    pages = ask(
        trace, documents, "read_pages", {"document": "administrative", "first": -8, "last": 10**20}
    )
    assert pages.count("[administrative document, page ") == 12
    assert trace.pages() == {"administrative": list(range(1, 13))}
    found = ask(trace, documents, "search", {"words": "contrato servicios"})
    assert len(found.splitlines()) == 15
    assert {tool["function"]["name"] for tool in TOOLS} == {"search", "read_pages"}
