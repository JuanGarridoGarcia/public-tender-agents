"""A file where things are only added, one per line, by one user at a time.

A line counts when it is whole. If the program dies while it writes one, that line never happened.
"""

import fcntl
import json
import os
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Any, TextIO


@contextmanager
def alone(path: Path) -> Iterator[TextIO]:
    """The file, for one user at a time: another thread or program waits."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a+", encoding="utf-8") as file:
        fcntl.flock(file, fcntl.LOCK_EX)
        _drop_half_line(file)
        yield file


def write(file: TextIO, entry: dict[str, Any]) -> None:
    file.write(json.dumps(entry) + "\n")
    file.flush()
    os.fsync(file.fileno())


def _drop_half_line(file: TextIO) -> None:
    """Removes a last line that a dying program left half written."""
    file.seek(0)
    text = file.read()
    if text and not text.endswith("\n"):
        file.truncate(len(text[: text.rfind("\n") + 1].encode()))
