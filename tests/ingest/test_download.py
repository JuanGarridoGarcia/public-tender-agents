"""The download, with an imitation of the server of the platform on this machine."""

import threading
from collections.abc import Iterator
from datetime import UTC, datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest

from tender_agents import ingest
from tender_agents.download import DATASETS, DownloadError, download_month
from tests.ingest.conftest import MakeMonth


class Platform:
    """Answers with what `plan` says, in order, and then well."""

    def __init__(self, original: bytes) -> None:
        self.original, self.plan, self.requests = original, list[str](), 0
        platform = self

        class Handler(BaseHTTPRequestHandler):
            def do_GET(self) -> None:
                platform.requests += 1
                what = platform.plan.pop(0) if platform.plan else "good"
                if what == "busy":
                    self.send_error(503)
                    return
                body = platform.original if what != "page" else b"<html>Request Rejected</html>"
                self.send_response(200)
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body[: len(body) // 2] if what == "cut" else body)

            def log_message(self, format: str, *arguments: object) -> None:
                pass

        self.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.address = f"http://127.0.0.1:{self.server.server_port}/{{month}}.zip"


@pytest.fixture
def platform(make_month: MakeMonth) -> Iterator[Platform]:
    platform = Platform(make_month("202609").read_bytes())
    threading.Thread(target=platform.server.serve_forever, daemon=True).start()
    yield platform
    platform.server.shutdown()
    platform.server.server_close()


def no_wait(seconds: float) -> None:
    assert seconds > 0


# T2.4
@pytest.mark.parametrize("plan", [[], ["cut"], ["page", "busy"]], ids=str)
def test_only_a_whole_file_gets_its_name(
    plan: list[str], platform: Platform, tmp_path: Path
) -> None:
    platform.plan = list(plan)
    file = download_month(platform.address, "202609", tmp_path, wait=no_wait)
    assert file.read_bytes() == platform.original
    assert platform.requests == len(plan) + 1


# T2.4
def test_it_gives_up_at_the_third_try(platform: Platform, tmp_path: Path) -> None:
    platform.plan = ["cut", "page", "busy", "good"]
    with pytest.raises(DownloadError, match="503"):
        download_month(platform.address, "202609", tmp_path, wait=no_wait)
    assert platform.requests == 3
    assert not list(tmp_path.glob("*.zip*")), "something that is not whole was left there"


# T2.4
def test_an_original_is_never_written_over(platform: Platform, tmp_path: Path) -> None:
    (tmp_path / "202609.zip").write_bytes(b"the original")
    file = download_month(platform.address, "202609", tmp_path)
    assert file.read_bytes() == b"the original"
    assert platform.requests == 0


# T2.4
def test_a_month_that_is_not_over_is_not_downloaded(platform: Platform, tmp_path: Path) -> None:
    last_day = datetime(2026, 9, 30, 23, 59, tzinfo=UTC)
    with pytest.raises(DownloadError):
        download_month(platform.address, "202609", tmp_path, now=last_day)
    assert platform.requests == 0
    next_day = datetime(2026, 10, 1, 0, 1, tzinfo=UTC)
    assert download_month(platform.address, "202609", tmp_path, now=next_day).exists()


# T2.4
def test_one_month_that_fails_does_not_stop_the_others(
    platform: Platform,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.setitem(DATASETS, "state", platform.address)
    options = ["--originals", str(tmp_path / "o"), "--store", str(tmp_path / "s")]
    assert ingest.main(["209901", "202609", *options]) == 1
    said = capsys.readouterr()
    assert "209901" in said.err
    assert "202609" in said.out
    assert (tmp_path / "s" / "state" / "202609").is_dir()
    assert ingest.main(["202609", *options]) == 0
    with pytest.raises(SystemExit):
        ingest.main(["2026-09", *options])
