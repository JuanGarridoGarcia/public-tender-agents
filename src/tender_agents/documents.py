"""Downloads the documents of the tenders: slowly, few, and each one only once (D-008).

`register.csv`, next to the documents, has a line for each request, also for the failed ones. The
limits are counted with it, so they hold when the program is stopped and started again.

The platform publishes the SHA-1 of every document. A download with another one is not saved, and
a document that is already in the folder is not asked for again, even if its link is another.
"""

import argparse
import base64
import csv
import fcntl
import hashlib
import sys
import time
from collections.abc import Callable, Iterable, Iterator
from contextlib import contextmanager
from dataclasses import asdict, dataclass, fields
from datetime import UTC, datetime, timedelta
from pathlib import Path

import httpx

SITE = "https://contrataciondelestado.es/FileSystem/servlet/GetDocumentByIdServlet?"
PAUSE = 10  # seconds between two requests
A_DAY = 100  # requests in any 24 hours
TENDERS = 340  # in total. More than that needs a new decision (D-008)
IN_A_ROW = 3  # failures that stop everything
TIMES = 3  # that a document is asked for, at most
LARGEST = 200_000_000  # bytes. The largest one of step 0.2 has 49 million
LONGEST = 600  # seconds for one document


class StopError(Exception):
    """No more documents can be asked for now. The message says why."""


@dataclass(frozen=True)
class Document:
    tender: int
    kind: str  # administrative or technical
    address: str
    hash: str  # the SHA-1 that the platform publishes, in base 64


@dataclass(frozen=True)
class Line:
    """A line of the register."""

    when: str
    tender: int
    kind: str
    status: str  # ok, or what failed
    bytes: int
    sha256: str
    hash: str
    file: str
    address: str


def read_register(folder: Path) -> list[Line]:
    file = folder / "register.csv"
    if not file.exists():
        return []
    with file.open(newline="") as text:
        return [
            Line(tender=int(row.pop("tender")), bytes=int(row.pop("bytes")), **row)
            for row in csv.DictReader(text)
        ]


def _write(folder: Path, line: Line) -> None:
    file = folder / "register.csv"
    is_new = not file.exists()
    with file.open("a", newline="") as text:
        writer = csv.DictWriter(text, [field.name for field in fields(Line)])
        if is_new:
            writer.writeheader()
        writer.writerow(asdict(line))


@contextmanager
def _alone(folder: Path) -> Iterator[None]:
    """Two programs at once would ask twice as fast."""
    folder.mkdir(parents=True, exist_ok=True)
    with (folder / "register.lock").open("w") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as error:
            raise StopError("another program is downloading documents") from error
        yield


def _check_failures(lines: list[Line]) -> None:
    last = [line.status for line in lines[-IN_A_ROW:]]
    if len(last) == IN_A_ROW and "ok" not in last:
        raise StopError(f"{IN_A_ROW} failures in a row, the last one: {last[-1]}")


def _check_limits(register: list[Line], tender: int, now: datetime) -> None:
    day = now - timedelta(days=1)
    if sum(datetime.fromisoformat(line.when) > day for line in register) >= A_DAY:
        raise StopError(f"{A_DAY} requests in the last 24 hours")
    if len({line.tender for line in register} | {tender}) > TENDERS:
        raise StopError(f"{TENDERS} tenders, the most that was decided")


def _ask(document: Document, part: Path) -> tuple[str, str]:
    """Saves what arrives in `part`. Returns the status and the SHA-256."""
    sha1, sha256, size = hashlib.sha1(usedforsecurity=False), hashlib.sha256(), 0
    start = time.monotonic()
    try:
        with httpx.stream("GET", document.address, timeout=60) as answer:
            if answer.status_code != 200:
                return f"answer {answer.status_code}", ""
            with part.open("wb") as out:
                for block in answer.iter_bytes(1 << 16):
                    size += len(block)
                    if size > LARGEST:
                        return "too large", ""
                    if time.monotonic() - start > LONGEST:
                        return "too slow", ""
                    out.write(block)
                    sha1.update(block)
                    sha256.update(block)
    except httpx.HTTPError as error:
        return type(error).__name__, ""
    if base64.b64encode(sha1.digest()).decode() != document.hash:
        return "not the document", ""
    return "ok", sha256.hexdigest()


def download(
    wanted: Iterable[Document],
    folder: Path,
    *,
    most: int = A_DAY,
    after_stop: bool = False,
    clock: Callable[[], datetime] = lambda: datetime.now(UTC),
    wait: Callable[[float], None] = time.sleep,
) -> None:
    """The documents of the list that are not in the folder yet, `most` of them at the most.

    `StopError` says that a limit was met. After several failures in a row nothing is asked for
    again until a person has looked at it and uses `after_stop`.
    """
    with _alone(folder):
        register = read_register(folder)
        before = len(register)
        if not after_stop:
            _check_failures(register)
        for document in wanted:
            if not document.address.startswith(SITE):
                raise ValueError(f"not an address of documents: {document.address[:80]}")
            if len(register) - before >= most:
                return
            asked = sum(line.address == document.address for line in register)
            if any(line.status == "ok" and line.hash == document.hash for line in register):
                continue
            if asked >= TIMES:
                continue
            _check_limits(register, document.tender, clock())
            if register:
                since = (clock() - datetime.fromisoformat(register[-1].when)).total_seconds()
                wait(max(0.0, PAUSE - since))
            place = folder / str(document.tender)
            place.mkdir(exist_ok=True)
            part = place / f"{document.kind}.part"
            status, sha256, name, size = "interrupted", "", "", 0
            try:
                status, sha256 = _ask(document, part)
                if status == "ok":
                    size = part.stat().st_size
                    with part.open("rb") as start:
                        is_pdf = b"%PDF" in start.read(1024)
                    name = f"{document.tender}/{document.kind}" + (".pdf" if is_pdf else ".other")
                    part.rename(folder / name)
            finally:
                part.unlink(missing_ok=True)
                line = Line(
                    clock().isoformat(timespec="seconds"),
                    document.tender,
                    document.kind,
                    status,
                    size,
                    sha256,
                    document.hash,
                    name,
                    document.address,
                )
                _write(folder, line)
                register.append(line)
            _check_failures(register[before:] if after_stop else register)


def read_list(file: Path) -> list[Document]:
    with file.open(newline="") as text:
        return [
            Document(int(row["tender"]), row["kind"], row["address"], row["hash"])
            for row in csv.DictReader(text)
        ]


def main(arguments: list[str]) -> None:
    parser = argparse.ArgumentParser(description="Downloads the documents of a list")
    parser.add_argument("list", type=Path)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--most", type=int, default=A_DAY)
    parser.add_argument("--after-stop", action="store_true", help="after looking at the failures")
    options = parser.parse_args(arguments)
    try:
        download(
            read_list(options.list),
            options.folder,
            most=options.most,
            after_stop=options.after_stop,
        )
    except StopError as reason:
        sys.exit(f"stopped: {reason}")


if __name__ == "__main__":
    main(sys.argv[1:])
