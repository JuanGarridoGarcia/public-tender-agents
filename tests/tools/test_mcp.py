"""The tools give the same through MCP, with the same limits (D-088)."""

import asyncio
import json
import shutil
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

import pypdfium2
import pytest
from mcp import Client, StdioServerParameters
from mcp.client.stdio import stdio_client

from tender_agents.mcp_server import serve
from tender_agents.pdf import read_pages
from tender_agents.record import Record
from tender_agents.report import shown
from tender_agents.tools import found_by, places_of
from tests.documents.pages import ANNOUNCEMENT

TENDER = 16559659
BROKEN = 16616258
COMPANY = "A35038900"

type Request = tuple[str, dict[str, Any]]


@pytest.fixture(scope="module")
def folder(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """The documents of a tender. The real ones are not published, so it has the announcement."""
    path = tmp_path_factory.mktemp("documents")
    for tender in (TENDER, BROKEN):
        (path / str(tender)).mkdir()
        for name in ("administrative", "technical"):
            shutil.copyfile(ANNOUNCEMENT, path / str(tender) / f"{name}.pdf")
    (path / str(BROKEN) / "technical.pdf").write_text("this is not a PDF")
    (path.parent / "secret").mkdir(exist_ok=True)
    shutil.copytree(path / str(TENDER), path.parent / "secret", dirs_exist_ok=True)
    return path


def ask(target: Any, *requests: Request) -> list[tuple[bool, list[Any]]]:
    """If each answer is an error, and what it says."""

    async def talk() -> list[tuple[bool, list[Any]]]:
        async with Client(target) as client:
            said = [await client.call_tool(name, given) for name, given in requests]
        return [
            (bool(one.is_error), [getattr(part, "text", part) for part in one.content])
            for one in said
        ]

    return asyncio.run(talk())


def as_json(value: Any) -> Any:
    return json.loads(json.dumps(value, default=str))


# T5.5
def test_both_doors_give_the_same(record: Record, folder: Path) -> None:
    documents = {name: read_pages(ANNOUNCEMENT) for name in ("administrative", "technical")}
    pages = {"document": "technical", "first": 2, "last": 900}
    later = {"moment": "2030-01-01", "date": "2030-01-01", "until": "2030-01-01"}
    requests: list[Request] = [
        ("search_tender", {"tender": TENDER, "words": "contrato servicios"}),
        ("read_tender_pages", {"tender": TENDER, **pages}),
        ("company_contracts", {"tender": TENDER, "company": COMPANY}),
        ("price_forecast", {"tender": TENDER}),
    ]
    answers = ask(serve(record, folder), *requests)
    assert not any(wrong for wrong, _ in answers)
    [found], [opened], [contracts], prices = (said for _, said in answers)
    assert found == found_by(documents, "contrato servicios")
    assert opened == shown(documents, places_of(documents, "technical", 2, 900))
    own = as_json(record.contracts(TENDER, COMPANY))
    assert json.loads(contracts) == {"total": len(own), "last ones": own}
    assert len(own) == 1
    assert [json.loads(one) for one in prices] == as_json(record.price(TENDER))
    # Asking for another day changes nothing.
    with_a_date: list[Request] = [(name, given | later) for name, given in requests]
    assert ask(serve(record, folder), *with_a_date) == answers


# T5.4
def test_several_tenders_are_opened_at_the_same_time(
    record: Record, folder: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The library of the PDF files stops the whole program with two at once (E-063).

    The server opens each file in its own process. Whoever reads here waits for its turn.
    """
    tenders = (8027306, 16051904, 16559659, 17275270)
    for tender in tenders:
        shutil.copytree(folder / str(TENDER), tmp_path / str(tender))
    now, most = [], []

    class Watched(pypdfium2.PdfDocument):  # type: ignore[misc]
        def __enter__(self) -> Any:
            now.append(self)
            most.append(len(now))
            time.sleep(0.05)  # time for the others to come in, if nobody stops them
            return super().__enter__()

        def __exit__(self, *failure: Any) -> None:
            super().__exit__(*failure)
            now.remove(self)

    monkeypatch.setattr(pypdfium2, "PdfDocument", Watched)

    async def talk() -> list[Any]:
        async with Client(serve(record, tmp_path)) as client:
            given = [{"tender": tender, "words": "contrato"} for tender in tenders]
            return await asyncio.gather(*(client.call_tool("search_tender", one) for one in given))

    answers = asyncio.run(talk())
    assert most == [], "the server opened a file in its own process"
    with ThreadPoolExecutor(4) as pool:
        texts = list(pool.map(read_pages, [ANNOUNCEMENT] * 4))
    assert most == [1] * 4
    documents = dict.fromkeys(("administrative", "technical"), texts[0])
    assert {one.content[0].text for one in answers} == {found_by(documents, "contrato")}


# T5.5
def test_a_wrong_request_through_mcp_says_nothing_private(
    record: Record,
    folder: Path,
    capfd: pytest.CaptureFixture[str],
    caplog: pytest.LogCaptureFixture,
) -> None:
    person = f"{12345678}Z"
    explained: list[Request] = [
        ("company_contracts", {"tender": TENDER, "company": person}),
        ("price_forecast", {"tender": 6142194}),
        ("read_tender_pages", {"tender": TENDER, "document": "../x", "first": 1, "last": 2}),
        ("search_tender", {"tender": 8027306, "words": "solvencia"}),  # without documents
        ("search_tender", {"tender": 999, "words": "solvencia"}),
    ]
    refused: list[Request] = [
        ("price_forecast", {"tender": person}),
        ("search_tender", {"tender": "../secret", "words": "contrato"}),
        ("search_tender", {"tender": "../secret/", "words": "contrato"}),
        ("company_contracts", {"tender": TENDER}),
        ("delete", {"tender": TENDER}),
    ]
    inside: list[Request] = [("search_tender", {"tender": BROKEN, "words": "contrato"})]
    good: Request = ("price_forecast", {"tender": TENDER})
    answers = ask(serve(record, folder), *explained, *refused, *inside, good)
    assert [wrong for wrong, _ in answers] == [True] * (len(answers) - 1) + [False]
    texts = [" ".join(said) for _, said in answers[:-1]]
    for text, reason in zip(
        texts, ("tax number", "no forecast", "The documents are", "are not here", "no published"),
        strict=False,
    ):  # fmt: skip
        assert reason in text
    for text in texts:
        assert str(folder) not in text
        assert person not in text
        assert "page" not in text or "document" in text
    # What fails inside is not told to whoever asked.
    assert "PDF" not in texts[-1]
    assert "Traceback" not in texts[-1]
    written = capfd.readouterr()
    assert person not in written.out + written.err + caplog.text


# T5.5
def test_another_program_can_start_it(
    stores: Path, models: Path, engine: Path, folder: Path
) -> None:
    """As a program that speaks MCP does it: it starts the server and talks to it."""
    command = StdioServerParameters(
        command=sys.executable,
        args=["-m", "tender_agents.mcp_server", *map(str, (stores, models, folder, engine))],
    )

    async def look() -> tuple[list[Any], Any]:
        async with Client(stdio_client(command)) as client:
            tools = (await client.list_tools()).tools
            contracts = {"tender": TENDER, "company": COMPANY}
            return tools, await client.call_tool("company_contracts", contracts)

    tools, answer = asyncio.run(look())
    assert json.loads(answer.content[0].text)["total"] == 1
    assert len(tools) == 4
    for tool in tools:
        assert tool.annotations.read_only_hint is True
        assert tool.description
        asked = set(tool.input_schema["properties"])
        assert asked <= {"tender", "words", "document", "first", "last", "company"}
