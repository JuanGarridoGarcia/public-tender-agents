"""A report waits here until a person approves it. Without that, it is never final.

Each report has its own file, where everything that happens is added and nothing is changed: the
report as the agents left it, each answer of the person, and the end. Nothing runs while it waits,
so it can go on days later, in another machine or with a newer version of the program.

What can leave the company out or cost it money is answered line by line, and so is every warning
that the reviewer threw out. The documents and the price are confirmed as a whole (D-096, D-097).
It can wait until the last moment to send the bid, and it is no longer good if the documents of the
tender change (D-098).
"""

import hashlib
import json
from collections.abc import Sequence
from copy import deepcopy
from dataclasses import dataclass, field, replace
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any, TextIO
from zoneinfo import ZoneInfo

from tender_agents.company import Contract, Tender, advice, compare
from tender_agents.journal import alone, write
from tender_agents.quotes import is_across_columns, is_on_page
from tender_agents.report import LISTS, OPTIONAL, Documents, Report, read_line
from tender_agents.trace import Trace

type Line = dict[str, Any]
type Prints = dict[str, str]  # the fingerprint of the file of each document

ONE_BY_ONE = ("requirements", "risks")
AS_A_WHOLE = ("documents", "price")
RIGHT, REMOVE, RECOVER = "right", "remove", "recover"
LOOKED = timedelta(days=1)  # how long "the documents are still the same" is believed


MADRID = ZoneInfo("Europe/Madrid")


class NotPossibleError(RuntimeError):
    """What the person asked for was not done, and the reason is for them to read."""


def last_moment(date: str | None, time: str | None) -> datetime:
    """The deadline of a tender, from what the Platform publishes."""
    if not date or not time:
        raise ValueError("the Platform does not say the deadline: a person has to give it")
    return datetime.fromisoformat(f"{date}T{time}").replace(tzinfo=MADRID)


@dataclass(frozen=True)
class Source:
    """What the report was made from, and until when it is of any use."""

    tender: str
    link: str
    documents: Prints
    read_at: datetime
    deadline: datetime  # the last moment to send the bid


@dataclass
class Case:
    """How a report is now, after everything that has happened to it."""

    source: Source
    lists: dict[str, dict[str, Line]]  # each line has a name that never changes
    absent: list[str]
    dropped: dict[str, Line]
    missing: list[str]
    unproven: set[str]  # the lines with a sentence that is not where they say
    advised: dict[str, Any] | None  # the checks with the company, and the advice
    answers: dict[str, dict[str, Any]]
    changes: list[dict[str, Any]]
    removed: set[str] = field(default_factory=set)
    end: dict[str, Any] | None = None  # who approved it or rejected it, and when
    outdated: bool = False

    def pending(self, now: datetime) -> list[str]:
        """What the person has not answered. That the documents are the same is asked every day."""
        lines = [name for part in ONE_BY_ONE for name in self.lists[part]]
        absent = [f"missing/{name}" for name in self.missing]
        wanted = [*lines, *self.dropped, *absent, *AS_A_WHOLE, "source"]
        left = [name for name in dict.fromkeys(wanted) if name not in self.answers]
        looked = self.answers.get("source")
        if looked and now - datetime.fromisoformat(looked["at"]) > LOOKED:
            left.append("source")
        return left

    def version(self) -> str:
        """It changes when anything that the person sees and approves does."""
        return _print([self.report().content(), self.advised])

    def asked(self) -> str:
        return _print(self.report().lists["requirements"])

    def needs_advice(self) -> bool:
        """A requirement changed after the advice, so the advice is about another tender."""
        return self.advised is not None and self.advised["asked"] != self.asked()

    def report(self) -> Report:
        """The report without what the person removed."""
        lists = {
            part: [line for name, line in lines.items() if name not in self.removed]
            for part, lines in self.lists.items()
        }
        return Report(lists, self.absent)


@dataclass(frozen=True)
class Approval:
    """The file of a report that waits for a person."""

    path: Path

    @classmethod
    def open(
        cls,
        folder: Path,
        source: Source,
        report: Report,
        documents: Documents,
        dropped: Sequence[Line] = (),
        missing: Sequence[str] = (),
        advised: dict[str, Any] | None = None,
    ) -> "Approval":
        """Leaves the report waiting. The same documents have one file, and one report at a time.

        After a rejection the documents can be read again, and the file keeps both.
        """
        if source.deadline.tzinfo is None or source.read_at.tzinfo is None:
            raise ValueError("a time without its zone can be another time")
        if not source.tender.isdigit():  # it is the name of a file
            raise ValueError(f"{source.tender!r} is not the number of a tender")
        new = cls(folder / f"{source.tender}.{_print(source.documents)}.jsonl")
        lists = {
            part: {f"{part}/{n}": line for n, line in enumerate(report.lists.get(part, []), 1)}
            for part in LISTS
        }
        thrown = {f"dropped/{n}": line for n, line in enumerate(dropped, 1)}
        every = {name: line for lines in [*lists.values(), thrown] for name, line in lines.items()}
        first = {
            "event": "opened",
            "source": {
                "tender": source.tender,
                "link": source.link,
                "documents": source.documents,
                "read_at": source.read_at.isoformat(),
                "deadline": source.deadline.isoformat(),
            },
            "lists": lists,
            "absent": report.absent,
            "dropped": thrown,
            "unproven": [name for name, line in every.items() if _not_there(line, documents)],
            "missing": list(missing),
            "advised": advised and advised | {"asked": _print(report.lists["requirements"])},
        }
        with alone(new.path) as file:
            entries = _entries(file)
            if entries and entries[-1]["event"] != "rejected":
                raise NotPossibleError("there is already a report of these documents")
            write(file, first)
        return new

    def case(self) -> Case:
        if not self.path.exists():
            raise NotPossibleError("there is no report here")
        with alone(self.path) as file:
            return _replay(_entries(file))

    def state(self, now: datetime | None = None) -> str:
        case = self.case()
        if case.end:
            return str(case.end["event"])
        return "outdated" if case.outdated else "expired" if _is_late(case, now) else "waiting"

    def answer(self, name: str, said: str, by: str, now: datetime | None = None) -> None:
        """What the person says of a line, of a warning thrown out or of a whole list."""

        def check(case: Case) -> dict[str, Any]:
            if name in case.dropped:
                possible = {RIGHT, RECOVER}
            elif name in {line for lines in case.lists.values() for line in lines}:
                possible = {RIGHT, REMOVE}
            else:
                possible = {RIGHT}
                if name not in {*AS_A_WHOLE, "source", *(f"missing/{one}" for one in case.missing)}:
                    raise NotPossibleError(f"there is nothing called {name} in the report")
            if said not in possible:
                raise NotPossibleError(f"{name} can only be {' or '.join(sorted(possible))}")
            return {"event": "answered", "name": name, "said": said}

        self._add(check, by, now)

    def correct(
        self, name: str, line: Line, documents: Documents, by: str, now: datetime | None = None
    ) -> None:
        """Writes a line again. `name` is the line, or the list if the agents did not see it."""

        def check(case: Case) -> dict[str, Any]:
            if name not in {*case.lists, *case.dropped} and not _list_of(case, name):
                raise NotPossibleError(f"there is no line called {name} in the report")
            part = _list_of(case, name)
            old = case.lists[part][name] if part else case.dropped.get(name, {})
            read = _checked(line, old, documents)
            unproven = bool(_not_there(read, documents))
            return {"event": "corrected", "name": name, "line": read, "unproven": unproven}

        self._add(check, by, now)

    def advise(
        self,
        trace: Trace,
        tender: Tender,
        contracts: Sequence[Contract],
        now: datetime | None = None,
    ) -> None:
        """Compares the company again with the requirements as they are now. It costs money."""

        def check(case: Case) -> None:
            if not case.needs_advice():
                raise NotPossibleError("the advice is already about these requirements")
            if left := [one for one in case.pending(_now(now)) if one.startswith("requirements")]:
                raise NotPossibleError(f"answer first {left}, to pay for the advice only once")

        self._add(check, "the program", now)  # before spending anything
        case = self.case()
        checks, similar = compare(trace, case.report(), tender, contracts)
        advised = {
            "advice": advice(case.report(), checks, similar),
            "similar": similar,
            "checks": checks,
            "asked": case.asked(),
        }
        self._add(lambda _: {"event": "advised", "advised": advised}, "the program", now)

    def published(self, documents: Prints, deadline: datetime, now: datetime | None = None) -> None:
        """What the tender says today: it can have other documents or another deadline."""
        if deadline.tzinfo is None:
            raise ValueError("a time without its zone can be another time")

        def check(case: Case) -> dict[str, Any] | None:
            same = (documents != case.source.documents) == case.outdated
            if same and deadline == case.source.deadline:
                return None
            return {
                "event": "published",
                "documents": documents,
                "deadline": deadline.isoformat(),
            }

        self._add(check, "the program", now, even_late=True)

    def approve(self, version: str, by: str, now: datetime | None = None) -> None:
        """Makes it final. `version` is the one that the person had in front of them."""

        def check(case: Case) -> dict[str, Any]:
            if pending := case.pending(_now(now)):
                raise NotPossibleError(f"there are {len(pending)} answers left: {pending}")
            if case.needs_advice():
                raise NotPossibleError("a requirement changed, so the advice has to be made again")
            if version != case.version():
                raise NotPossibleError(
                    "the report has changed since you opened it: look at it again"
                )
            return {"event": "approved", "version": version}

        self._add(check, by, now)

    def reject(self, why: str, by: str, now: datetime | None = None) -> None:
        if not why.strip():
            raise NotPossibleError("say why, so that the fault can be corrected")
        self._add(lambda _: {"event": "rejected", "why": why}, by, now, even_late=True)

    def final(self) -> dict[str, Any]:
        """The approved report, with what the person changed. There is no other way to get it."""
        case = self.case()
        if not case.end or case.end["event"] != "approved":
            raise NotPossibleError("nobody has approved this report")
        if case.end["version"] != case.version():
            raise NotPossibleError("this is not what was approved: the file was changed by hand")
        return {
            **case.report().content(),
            "advised": case.advised,
            "changes": case.changes,
            "approved": {"by": case.end["by"], "at": case.end["at"]},
        }

    def _add(self, check: Any, by: str, now: datetime | None, even_late: bool = False) -> None:
        """Looks and writes without letting anybody else in between."""
        if not by.strip():
            raise NotPossibleError("say who you are")
        with alone(self.path) as file:
            case = _replay(_entries(file))
            if case.end:
                done, who, when = (case.end[name] for name in ("event", "by", "at"))
                raise NotPossibleError(f"it was already {done} by {who} on {when}")
            if not even_late:
                if case.outdated:
                    raise NotPossibleError("the documents of the tender have changed")
                if _is_late(case, now):
                    raise NotPossibleError(f"the time to send the bid ended {case.source.deadline}")
            if entry := check(case):
                write(file, entry | {"by": by, "at": _now(now).isoformat()})


def _now(now: datetime | None) -> datetime:
    return now or datetime.now(UTC)


def _is_late(case: Case, now: datetime | None) -> bool:
    return _now(now) >= case.source.deadline


def _list_of(case: Case, name: str) -> str:
    """The list that has a line. A warning that was recovered is with the risks."""
    return next((part for part, lines in case.lists.items() if name in lines), "")


def _print(content: Any) -> str:
    text = json.dumps(content, sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(text.encode()).hexdigest()[:16]


def _not_there(line: Line, documents: Documents) -> list[Line]:
    """The sentences of a line that are not where it says."""

    def is_there(place: Line) -> bool:
        pages = documents.get(place["document"], [])
        if not 1 <= place["page"] <= len(pages):
            return False
        page = pages[place["page"] - 1]
        return is_on_page(place["quote"], page) or is_across_columns(place["quote"], page)

    return [place for place in line["where"] if not is_there(place)]


def _checked(line: Line, old: Line, documents: Documents) -> Line:
    """A line that a person writes also needs a sentence of the tender.

    What the line said before is not checked again: the person can be correcting only its figure.
    """
    try:
        read = read_line(line)
    except (AttributeError, KeyError, OverflowError, TypeError, ValueError) as error:
        raise NotPossibleError(f"the line is not whole: {error!r}") from None
    if not read["kind"].strip() or not read["what"].strip() or not read["where"]:
        raise NotPossibleError("say what it is and where the tender says it")
    for place in _not_there(read, documents):
        if place not in old.get("where", []):
            raise NotPossibleError(f"that sentence is not on page {place['page']}")
    # A screen that does not show the lot or the condition would delete them without anybody
    # knowing (E-066). To take one away it has to be sent empty.
    return {name: old[name] for name in OPTIONAL if name in old and name not in line} | read


def _entries(file: TextIO) -> list[dict[str, Any]]:
    file.seek(0)
    return [json.loads(line) for line in file]


def _replay(entries: Sequence[dict[str, Any]]) -> Case:
    if not entries:
        raise NotPossibleError("there is no report here")
    start = max(n for n, entry in enumerate(entries) if entry["event"] == "opened")
    first, *rest = deepcopy(list(entries[start:]))
    source = first["source"]
    times = {name: datetime.fromisoformat(source[name]) for name in ("read_at", "deadline")}
    case = Case(
        source=Source(**(source | times)),
        lists=first["lists"],
        absent=first["absent"],
        dropped=first["dropped"],
        missing=first["missing"],
        unproven=set(first["unproven"]),
        advised=first["advised"],
        answers={},
        changes=[],
    )
    for entry in rest:
        _apply(case, entry)
    return case


def _apply(case: Case, entry: dict[str, Any]) -> None:
    match entry["event"]:
        case "approved" | "rejected":
            case.end = entry
        case "published":
            deadline = datetime.fromisoformat(entry["deadline"])
            case.source = replace(case.source, deadline=deadline)
            case.outdated = entry["documents"] != case.source.documents
        case "advised":
            case.advised = entry["advised"]
        case "corrected":
            _correct(case, entry)
        case "answered":
            _answer(case, entry)


def _correct(case: Case, entry: dict[str, Any]) -> None:
    name = entry["name"]
    if name in case.lists:  # the agents did not see it
        part, name = name, f"{name}/{len(case.changes) + 1}, added"
    else:
        part = _list_of(case, name) or "risks"
    before = case.lists[part].get(name, case.dropped.get(name))
    case.changes.append(entry | {"name": name, "before": before})
    case.lists[part][name] = entry["line"]
    case.removed.discard(name)
    case.answers[name] = entry
    (case.unproven.add if entry["unproven"] else case.unproven.discard)(name)


def _answer(case: Case, entry: dict[str, Any]) -> None:
    name, said = entry["name"], entry["said"]

    def is_in() -> bool:
        return bool(_list_of(case, name)) and name not in case.removed

    before = is_in()
    case.answers[name] = entry
    if said == RECOVER:
        line = {key: value for key, value in case.dropped[name].items() if key != "dropped"}
        case.lists["risks"].setdefault(name, line)
    if said == REMOVE or (said == RIGHT and name in case.dropped):
        case.removed.add(name)
    else:
        case.removed.discard(name)
    if is_in() != before:
        case.changes.append(entry)
