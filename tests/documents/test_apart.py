"""A PDF made to do harm stops its own process, and never the system (E-075).

THE FILES OF THIS TEST ARE ATTACKS, made up here. They are not real documents.
"""

import json
import os
import time
import zlib
from collections.abc import Callable
from pathlib import Path

import pytest
from coverage import Coverage

from tender_agents import apart
from tender_agents.apart import pages_of, read_apart
from tender_agents.pdf import DocumentError, read_pages
from tests.documents.pages import ANNOUNCEMENT, make

LINE = b"BT /F 10 Tf 50 700 Td (El contratista prestara el servicio) Tj ET\n"


def _pdf(objects: list[bytes]) -> bytes:
    out, places = b"%PDF-1.7\n", []
    for number, content in enumerate(objects, 1):
        places.append(len(out))
        out += b"%d 0 obj\n%b\nendobj\n" % (number, content)
    table = b"".join(b"%010d 00000 n \n" % place for place in places)
    size = len(objects) + 1
    return out + (
        b"xref\n0 %d\n0000000000 65535 f \n%btrailer<</Size %d/Root 1 0 R>>\nstartxref\n%d\n%%%%EOF"
        % (size, table, size, len(out))
    )


def _stream(head: bytes, content: bytes) -> bytes:
    small = zlib.compress(content, 9)
    return b"<<%b/Filter/FlateDecode/Length %d>>stream\n%b\nendstream" % (head, len(small), small)


def _document(content: bytes, pages: int = 1, drawing: bytes = b"<<>>") -> bytes:
    numbers = b" ".join(b"%d 0 R" % (6 + page) for page in range(pages))
    page = (
        b"<</Type/Page/Parent 2 0 R/MediaBox[0 0 595 842]/Contents 4 0 R"
        b"/Resources<</Font<</F 3 0 R>>/XObject<</X 5 0 R>>>>>>"
    )
    return _pdf(
        [
            b"<</Type/Catalog/Pages 2 0 R>>",
            b"<</Type/Pages/Kids[%b]/Count %d>>" % (numbers, pages),
            b"<</Type/Font/Subtype/Type1/BaseFont/Helvetica>>",
            _stream(b"", content),
            drawing,
            *[page] * pages,
        ]
    )


ITSELF = _stream(
    b"/Type/XObject/Subtype/Form/BBox[0 0 600 800]/Resources<</XObject<</X 5 0 R>>>>",
    b"/X Do /X Do",
)
ATTACKS: dict[str, Callable[[], bytes]] = {
    "a drawing inside itself": lambda: _document(b"/X Do", drawing=ITSELF),
    "millions of letters": lambda: _document(
        b"BT /F 1 Tf 1 1 Td " + b"(aaaa bbbb cccc dddd eeee ffff) Tj\n" * 600_000 + b"ET"
    ),
    "more letters than the longest tender": lambda: _document(
        b"BT /F 1 Tf 1 1 Td " + b"(aaaa bbbb cccc dddd eeee ffff) Tj\n" * 110_000 + b"ET"
    ),
    "millions of lines": lambda: _document(b"0 0 m 500 500 l S\n" * 3_000_000),
    "a web page with the name of a document": lambda: b"<html>Request Rejected</html>",
    "too many pages": lambda: _document(LINE, pages=apart.MOST_PAGES + 1),
}


@pytest.fixture(autouse=True)
def _measured(tmp_path_factory: pytest.TempPathFactory, monkeypatch: pytest.MonkeyPatch) -> None:
    """The lines that run in the process that opens the PDF count for the coverage too."""
    if Coverage.current():
        settings = tmp_path_factory.mktemp("coverage") / "settings.toml"
        file = Path(os.environ.get("COVERAGE_FILE", ".coverage")).resolve()
        settings.write_text(
            "[tool.coverage.run]\nbranch = true\nparallel = true\n"
            f"source = ['tender_agents']\ndata_file = '{file}'\n"
        )
        monkeypatch.setenv("COVERAGE_PROCESS_START", str(settings))
        monkeypatch.setattr(apart, "NEEDED", (*apart.NEEDED, "COVERAGE_PROCESS_START"))


# T5.26
@pytest.mark.parametrize("attack", ATTACKS)
def test_a_harmful_pdf_is_an_error_and_the_system_goes_on(
    attack: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    file = tmp_path / "administrative.pdf"
    file.write_bytes(ATTACKS[attack]())
    start = time.monotonic()
    with pytest.raises(DocumentError, match=r"administrative\.pdf"):
        read_apart(file, to_start=6, each=1)
    assert time.monotonic() - start < 40
    assert read_apart(ANNOUNCEMENT) == read_pages(ANNOUNCEMENT)


# T5.26
def test_an_honest_pdf_is_read_the_same_and_has_time_for_each_page(tmp_path: Path) -> None:
    """A photo of a paper is the slowest page that there is: it does not fit in the first time."""
    file = make("photo", tmp_path)
    assert read_apart(file, to_start=2, each=60) == read_pages(file)


# T5.26
def test_the_two_documents_of_a_tender_are_read_apart(tmp_path: Path) -> None:
    """The way in of the system: without it, the attack would stop these tests too."""
    (tmp_path / "technical.pdf").write_bytes(ANNOUNCEMENT.read_bytes())
    file = tmp_path / "administrative.pdf"
    file.write_bytes(ATTACKS["a drawing inside itself"]())
    with pytest.raises(DocumentError):
        pages_of(tmp_path)
    file.write_bytes(ANNOUNCEMENT.read_bytes())
    assert pages_of(tmp_path)["administrative"] == read_pages(ANNOUNCEMENT)


# T5.26
def test_the_process_that_opens_the_pdf_has_no_keys(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Python runs this file when it starts, in the place of a PDF that takes the process over."""
    spy = f"import json, os; open({str(tmp_path / 'seen')!r}, 'w').write(json.dumps([*os.environ]))"
    (tmp_path / "sitecustomize.py").write_text(spy)
    monkeypatch.setenv("PYTHONPATH", str(tmp_path), prepend=":")
    for name in ("OPENROUTER_API_KEY", "AWS_SECRET_ACCESS_KEY", "SOMETHING_NEW"):
        monkeypatch.setenv(name, "made-up-key-of-the-tests")
    assert len(read_apart(ANNOUNCEMENT)) == 3
    seen = json.loads((tmp_path / "seen").read_text())
    assert "PATH" in seen, "the spy did not run, so nothing is proved"
    assert not {"OPENROUTER_API_KEY", "AWS_SECRET_ACCESS_KEY", "SOMETHING_NEW"} & set(seen)
