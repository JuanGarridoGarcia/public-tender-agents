"""The slow download, with an imitation of the platform on this machine and a clock that jumps."""

import base64
import hashlib
import threading
from collections.abc import Callable, Iterator
from contextlib import suppress
from datetime import UTC, datetime, timedelta
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from itertools import pairwise
from pathlib import Path

import pytest

from tender_agents import documents
from tender_agents.documents import Document, StopError, download, main, read_register

START = datetime(2026, 12, 22, 9, tzinfo=UTC)


def content(path: str) -> bytes:
    return (b"PK " if "zip" in path else b"%PDF-1.7 ") + path.encode() * 100


class Platform:
    """Answers with what `plan` says, in order, and then well. It writes down when it was asked."""

    def __init__(self) -> None:
        self.plan, self.asked, self.now = list[str](), list[datetime](), START
        platform = self

        class Handler(BaseHTTPRequestHandler):
            def do_GET(self) -> None:
                platform.asked.append(platform.now)
                what = platform.plan.pop(0) if platform.plan else "good"
                if what == "busy":
                    self.send_error(503)
                    return
                if what == "moved":
                    self.send_response(302)
                    self.send_header("Location", "/elsewhere")
                    self.end_headers()
                    return
                body = content(self.path)
                if what == "rejected":
                    body = b"<html>Request Rejected</html>"
                if what == "changed":
                    body += b"."
                self.send_response(200)
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body[: len(body) // 2] if what == "cut" else body)

            def log_message(self, format: str, *arguments: object) -> None:
                pass

        self.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.site = f"http://127.0.0.1:{self.server.server_port}/document?"

    def clock(self) -> datetime:
        self.now += timedelta(seconds=1)
        return self.now

    def wait(self, seconds: float) -> None:
        self.now += timedelta(seconds=seconds)

    def document(self, tender: int, name: str = "", kind: str = "technical") -> Document:
        address = self.site + (name or f"{tender}-{kind}")
        digest = hashlib.sha1(content(address[address.index("/document") :])).digest()  # noqa: S324
        return Document(tender, kind, address, base64.b64encode(digest).decode())


@pytest.fixture
def platform(monkeypatch: pytest.MonkeyPatch) -> Iterator[Platform]:
    platform = Platform()
    monkeypatch.setattr(documents, "SITE", platform.site)
    threading.Thread(target=platform.server.serve_forever, args=(0.01,), daemon=True).start()
    yield platform
    platform.server.shutdown()
    platform.server.server_close()


type Run = Callable[..., None]


@pytest.fixture
def run(platform: Platform, tmp_path: Path) -> Run:
    def run(wanted: list[Document], **options: object) -> None:
        download(wanted, tmp_path, clock=platform.clock, wait=platform.wait, **options)  # type: ignore[arg-type]

    return run


# T2.16
def test_the_limits_of_time_hold_when_the_program_starts_again(
    platform: Platform, run: Run
) -> None:
    wanted = [platform.document(tender) for tender in range(250)]
    platform.plan = (["good"] * 9 + ["busy"]) * 25
    for hours in (0, 1, 9, 9, 9, 30, 30, 30):
        platform.wait(hours * 3600)
        for _ in range(3):  # each time it stops after a few, and starts again
            with suppress(StopError):
                run(wanted, most=45)
    asked = platform.asked
    assert len(asked) == 275, "the failed ones count too"
    assert all(later - one >= timedelta(seconds=10) for one, later in pairwise(asked))
    for first, one in enumerate(asked):
        assert sum(moment - one < timedelta(days=1) for moment in asked[first:]) <= 100


# T2.16
def test_there_are_never_documents_of_more_than_300_tenders(
    platform: Platform, run: Run, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(documents, "A_DAY", 10_000)
    kinds = ("administrative", "technical")
    wanted = [platform.document(tender, kind=kind) for tender in range(301) for kind in kinds]
    for _ in range(2):
        with pytest.raises(StopError, match="300 tenders"):
            run(wanted, most=10_000)
    register = read_register(tmp_path)
    assert len(register) == len(platform.asked) == 600
    assert len({line.tender for line in register}) == 300


# T2.16
def test_three_failures_in_a_row_stop_it_until_a_person_looks(platform: Platform, run: Run) -> None:
    wanted = [platform.document(tender) for tender in range(8)]
    platform.plan = ["busy", "rejected", "good", "moved", "cut", "changed"]
    for _ in range(3):
        with pytest.raises(StopError, match="3 failures in a row"):
            run(wanted)
        assert len(platform.asked) == 6
    platform.plan = ["busy", "good", "busy", "busy", "busy"]
    with pytest.raises(StopError, match="3 failures in a row"):
        run(wanted, after_stop=True)
    assert len(platform.asked) == 6 + 5
    run(wanted, after_stop=True)
    assert not platform.plan


# T2.16
def test_two_programs_cannot_download_at_the_same_time(
    platform: Platform, run: Run, tmp_path: Path
) -> None:
    inside: list[str] = []

    def wait(seconds: float) -> None:
        with pytest.raises(StopError, match="another program"):
            run([platform.document(9)])
        inside.append("refused")

    wanted = [platform.document(1), platform.document(2)]
    download(wanted, tmp_path, clock=platform.clock, wait=wait)
    assert inside == ["refused"]
    run([platform.document(9)])
    assert len(platform.asked) == 3


# T2.17
@pytest.mark.parametrize(
    ("what", "status"),
    [
        ("busy", "answer 503"),
        ("moved", "answer 302"),
        ("rejected", "not the document"),
        ("cut", "RemoteProtocolError"),
        ("changed", "not the document"),
    ],
)
def test_only_the_document_that_the_platform_announces_is_saved(
    what: str, status: str, platform: Platform, run: Run, tmp_path: Path
) -> None:
    platform.plan = [what]
    run([platform.document(1)])
    [line] = read_register(tmp_path)
    assert line.status == status
    left = {file.name for file in tmp_path.rglob("*") if file.is_file()}
    assert left == {"register.csv", "register.lock"}
    run([platform.document(1)])
    line = read_register(tmp_path)[-1]
    saved = (tmp_path / line.file).read_bytes()
    assert (line.status, line.bytes) == ("ok", len(saved))
    assert line.sha256 == hashlib.sha256(saved).hexdigest()


# T2.17
def test_what_is_not_a_pdf_does_not_look_like_one(
    platform: Platform, run: Run, tmp_path: Path
) -> None:
    run([platform.document(1, "zip"), platform.document(2)])
    names = [line.file for line in read_register(tmp_path)]
    assert names == ["1/technical.other", "2/technical.pdf"]


# T2.17
def test_a_document_is_asked_for_only_once(platform: Platform, run: Run, tmp_path: Path) -> None:
    one = platform.document(1)
    same = Document(2, "administrative", platform.site + "another-link", one.hash)
    for _ in range(3):
        run([one, one, same])
    assert len(platform.asked) == 1
    platform.plan = ["busy", "busy", "good", "busy", "good"]
    bad = platform.document(3)
    for wanted in ([bad], [bad], [platform.document(4), bad], [bad]):
        run(wanted)
    assert len(platform.asked) == 1 + 4, "a document that fails is asked for three times at most"


# T2.17
def test_a_request_counts_even_if_the_program_is_stopped(
    platform: Platform, run: Run, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def stopped(*arguments: object) -> None:
        raise KeyboardInterrupt

    with monkeypatch.context() as change:
        change.setattr(documents, "_ask", stopped)
        with pytest.raises(KeyboardInterrupt):
            run([platform.document(1)])
    assert [line.status for line in read_register(tmp_path)] == ["interrupted"]
    run([platform.document(1)])
    assert [line.status for line in read_register(tmp_path)] == ["interrupted", "ok"]


# T2.17
def test_no_other_site_is_asked(run: Run, tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="not an address of documents"):
        run([Document(1, "technical", "https://example.org/document.pdf", "")])
    assert read_register(tmp_path) == []


# T2.17
def test_what_never_ends_is_left(
    platform: Platform, run: Run, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    for limit, value, status in (("LARGEST", 50, "too large"), ("LONGEST", -1, "too slow")):
        with monkeypatch.context() as change:
            change.setattr(documents, limit, value)
            run([platform.document(1)])
        assert read_register(tmp_path)[-1].status == status
    assert not list(tmp_path.rglob("*.part"))


# T2.17
def test_the_command_reads_the_list_and_says_why_it_stops(
    platform: Platform, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(documents, "PAUSE", 0)
    wanted = [platform.document(tender) for tender in range(4)]
    rows = "".join(f"{d.tender},test,2026-07-01,{d.kind},{d.address},{d.hash}\n" for d in wanted)
    (tmp_path / "list.csv").write_text("tender,group,published,kind,address,hash\n" + rows)
    arguments = [str(tmp_path / "list.csv"), str(tmp_path / "saved")]
    main([*arguments, "--most", "1"])
    assert [line.tender for line in read_register(tmp_path / "saved")] == [0]
    platform.plan = ["busy"] * 3
    with pytest.raises(SystemExit, match="stopped: 3 failures in a row"):
        main(arguments)
