"""What has been spent, and the limits that stop the spending (D-019).

Every call is written to a file twice: before it leaves, with the most it can cost, and after
it, with what was charged. A call without its second line counts as the most. So the limit holds
when several reports run at once, and when the program dies and starts again.
"""

import fcntl
import json
import os
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass, field
from pathlib import Path
from threading import Condition
from typing import Any, TextIO
from uuid import uuid4

# The longest wait for another call of the same report, in seconds. No call takes this long.
PATIENCE = 1200


class LimitReachedError(RuntimeError):
    """The next call does not fit in what is left, so it was not made."""


class RoundLimitError(LimitReachedError):
    """The money of the whole round is over, which is not the fault of this report."""


@dataclass(frozen=True)
class Budget:
    """The money of one report inside a round. The reports of a round share the file."""

    ledger: Path
    report: str
    report_limit: float
    report_calls: int
    round_limit: float
    # The calls of this report that have not come back, when several agents work at once.
    _away: set[str] = field(default_factory=set, init=False, repr=False, compare=False)
    _back: Condition = field(default_factory=Condition, init=False, repr=False, compare=False)

    def reserve(self, most: float) -> str:
        """Sets aside the most that a call can cost and gives its number, or refuses it.

        A call costs much less than what is set aside for it. So, if it does not fit while other
        calls of the same report are away, it waits for what they give back (E-064).
        """
        with self._back:
            while True:
                try:
                    number = self._reserve(most)
                except LimitReachedError:
                    if not self._away or not self._back.wait(PATIENCE):
                        raise
                else:
                    self._away.add(number)
                    return number

    def _reserve(self, most: float) -> str:
        with self._open() as file:
            calls = _calls(file)
            mine = [call for call in calls.values() if call["report"] == self.report]
            # Refused calls cost nothing and do not count: a busy provider is not a loop.
            made = sum(call.get("cost") != 0 for call in mine)
            if made >= self.report_calls:
                raise LimitReachedError(f"{self.report}: {made} calls made, the most allowed")
            for name, spent, limit in (
                (self.report, _total(mine), self.report_limit),
                ("the round", _total(calls.values()), self.round_limit),
            ):
                if spent + most > limit:
                    kind = LimitReachedError if name == self.report else RoundLimitError
                    raise kind(
                        f"{name}: {spent:.4f} $ spent of {limit} $, and the next call "
                        f"can cost {most:.4f} $"
                    )
            number = uuid4().hex
            _write(file, {"call": number, "report": self.report, "most": most})
        return number

    def settle(self, number: str, cost: float, **details: Any) -> None:
        """Writes what the call cost in the end."""
        with self._open() as file:
            _write(file, {"call": number, "cost": cost, **details})
        with self._back:
            self._away.discard(number)
            self._back.notify_all()

    def spent(self) -> float:
        """What this report has cost so far."""
        with self._open() as file:
            return _total(call for call in _calls(file).values() if call["report"] == self.report)

    def seconds(self) -> float:
        """How long the provider took with this report, also in the runs that were cut."""
        with self._open() as file:
            mine = [call for call in _calls(file).values() if call["report"] == self.report]
        return float(sum(call.get("seconds", 0) for call in mine))

    def round_spent(self) -> float:
        """What the whole round has cost so far."""
        with self._open() as file:
            return _total(_calls(file).values())

    @contextmanager
    def _open(self) -> Iterator[TextIO]:
        """The file, for one user at a time: another thread or program waits."""
        self.ledger.parent.mkdir(parents=True, exist_ok=True)
        with self.ledger.open("a+") as file:
            fcntl.flock(file, fcntl.LOCK_EX)
            _drop_half_line(file)
            yield file


def _drop_half_line(file: TextIO) -> None:
    """Removes a last line that a dying program left half written.

    It is safe: a call leaves only after its first line is complete, and without its second
    line it counts as the most it can cost.
    """
    file.seek(0)
    text = file.read()
    if text and not text.endswith("\n"):
        file.truncate(len(text[: text.rfind("\n") + 1].encode()))


def _calls(file: TextIO) -> dict[str, dict[str, Any]]:
    """Each call with its lines joined."""
    calls: dict[str, dict[str, Any]] = {}
    file.seek(0)
    for line in file:
        entry = json.loads(line)
        calls.setdefault(entry["call"], {}).update(entry)
    return calls


def _total(calls: Any) -> float:
    return sum(call.get("cost", call["most"]) for call in calls)


def _write(file: TextIO, entry: dict[str, Any]) -> None:
    file.write(json.dumps(entry) + "\n")
    file.flush()
    os.fsync(file.fileno())
