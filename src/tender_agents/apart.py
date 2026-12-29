"""Reads a PDF in a process of its own, with limits (E-075).

The documents come from outside, and the library that opens them is not written in Python: a file
made on purpose can stop the whole program, or keep it busy for ever. Here only its own process
stops, and whoever asked gets a `DocumentError`. That process does not receive the keys either.
"""

import json
import os
import resource
import signal
import subprocess
import sys
from pathlib import Path

import pypdfium2

from tender_agents.pdf import DocumentError, read_pages

# The largest of the 542 real documents has 245 pages, the longest one 0.7 million letters, and
# none needs 0.4 GB. The slowest one is 184 pages without their text: 140 seconds on 4 cores.
MOST_PAGES = 1000
MOST_LETTERS = 3_000_000
TO_START = 60  # seconds
EACH_PAGE = 10  # seconds more
MOST_SECONDS = 1800
MOST_MEMORY = 3 << 30  # bytes
# What the process needs to start. Everything else, and so any key, stays out.
NEEDED = ("PATH", "PYTHONPATH", "LD_LIBRARY_PATH", "LANG", "OMP_THREAD_LIMIT")

# The development tenders were downloaded for the audit, with the short Spanish names.
DOCUMENTS = {
    "administrative": ("administrative.pdf", "pcap.pdf"),
    "technical": ("technical.pdf", "ppt.pdf"),
}


def read_apart(path: Path, to_start: int = TO_START, each: int = EACH_PAGE) -> list[str]:
    """The text of each page, in order. The two times are in seconds."""
    command = [sys.executable, "-m", "tender_agents.apart", str(path.resolve())]
    command += [str(to_start), str(each)]
    env = {name: os.environ[name] for name in NEEDED if name in os.environ}
    try:
        done = subprocess.run(command, env=env, capture_output=True, timeout=2 * MOST_SECONDS)  # noqa: S603
    except subprocess.TimeoutExpired:
        raise DocumentError(f"{path.name}: it takes too long") from None
    try:
        said = json.loads(done.stdout)
    except ValueError:  # it was stopped before it could say anything
        why = "it takes too long" if done.returncode == -signal.SIGALRM else "the reader stopped"
        raise DocumentError(f"{path.name}: {why}") from None
    if "error" in said:
        raise DocumentError(said["error"])
    pages: list[str] = said["pages"]
    return pages


def pages_of(folder: Path) -> dict[str, list[str]]:
    """The two documents of a tender, page by page, each one read in its own process."""
    pages = {}
    for name, files in DOCUMENTS.items():
        found = [folder / file for file in files if (folder / file).exists()]
        if len(found) != 1:
            raise FileNotFoundError(f"{folder}: it needs one of {files}, and it has {len(found)}")
        pages[name] = read_apart(found[0])
    return pages


def _read(path: Path, to_start: int, each: int) -> dict[str, str | list[str]]:
    resource.setrlimit(resource.RLIMIT_AS, (MOST_MEMORY, MOST_MEMORY))
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    try:
        with pypdfium2.PdfDocument(path) as document:
            count = len(document)
        if count > MOST_PAGES:
            return {"error": f"{path.name}: {count} pages, and the most is {MOST_PAGES}"}
        # The system stops it, also in the middle of the library.
        signal.alarm(min(to_start + each * count, MOST_SECONDS))
        pages = read_pages(path)
    except DocumentError as error:
        return {"error": str(error)}
    except pypdfium2.PdfiumError as error:
        return {"error": f"{path.name}: {error}"}
    letters = sum(map(len, pages))
    if letters > MOST_LETTERS:
        return {"error": f"{path.name}: {letters} letters, and the most is {MOST_LETTERS}"}
    return {"pages": pages}


if __name__ == "__main__":
    print(json.dumps(_read(Path(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3]))))
