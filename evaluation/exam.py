"""Opens the exam of the agents, only once (D-102).

Usage: python -m evaluation.exam EXAM PDFS STORES --work FOLDER --limit DOLLARS [--open]

Without --open it spends nothing. It checks everything that could spoil the exam once it is open,
and says how many reports are left and the most they can cost.

EXAM is the folder with the answer keys and the excluded companies, which is out of the repository
(D-054). Of the keys, this program only looks at their fingerprints: no agent gets them.

evaluation/results/exam_opened.json says when it was opened and with which program. With that file
the exam cannot start again. It can only go on, in the same folder and with the same program, and
only with the reports that are missing.
"""

import argparse
import base64
import csv
import json
import shutil
import subprocess
import sys
from dataclasses import dataclass, replace
from datetime import UTC, datetime
from hashlib import sha1, sha256
from pathlib import Path
from typing import Any

from evaluation.companies import Case, Excluded, made_by, read_cases, read_excluded, write_cases
from evaluation.keys import fingerprint
from evaluation.run import READING, REINFORCED, REPOSITORY, TEAM, Job, Round
from tender_agents.apart import pages_of
from tender_agents.settings import read_settings

HERE = Path(__file__).parent
OPENED = HERE / "results" / "exam_opened.json"
TENDERS = HERE / "tenders.csv"
SEALS = HERE / "exam_keys.txt"
EXCLUDED_SEAL = HERE / "exam_excluded.txt"
# What decides what a report says. The programs that give the marks are not here.
PROGRAMS = (
    "src",
    "evaluation/companies.py",
    "evaluation/compare.py",
    "evaluation/exam.py",
    "evaluation/grade.py",
    "evaluation/keys.py",
    "evaluation/reinforced.py",
    "evaluation/run.py",
    "uv.lock",
)
# The readings of each system. The reinforced agent joins two of the single one.
TIMES = {READING: 3, TEAM: 3, REINFORCED: 3}
EXCLUDED_TIMES = {READING: 2, TEAM: 1, REINFORCED: 1}


class ExamError(RuntimeError):
    """The exam cannot be opened, and nothing has been spent."""


@dataclass(frozen=True)
class Part:
    """The tenders of the exam, or the ones of the companies that were left out."""

    runs: str
    documents: Path
    companies: dict[str, list[str]]  # of each tender. Without them, the ones that won it
    times: dict[str, int]

    def jobs(self, ways: tuple[str, ...]) -> list[Job]:
        return [
            Job(way, tender, time)
            for time in range(1, max(self.times.values()) + 1)
            for tender in sorted(self.companies)
            for way in ways
            if time <= self.times[way]
        ]

    def done(self, work: Path, job: Job) -> bool:
        return (work / self.runs / job.system / f"{job.name}.json").exists()


def rows_of(group: str) -> list[dict[str, str]]:
    with TENDERS.open(newline="", encoding="utf-8") as text:
        return [row for row in csv.DictReader(text) if row["group"] == group]


def check_keys(folder: Path) -> list[str]:
    """The tenders of the exam, if their keys are the ones that were sealed (D-054)."""
    paths = sorted(folder.glob("*.json"))
    tenders = sorted({row["tender"] for row in rows_of("test")})
    if [path.stem for path in paths] != tenders:
        raise ExamError(f"{folder} does not have one key for each tender of the exam")
    if [fingerprint(path) for path in paths] != SEALS.read_text(encoding="utf-8").split():
        raise ExamError("a key is not the one that was sealed")
    return tenders


def check_excluded(path: Path) -> list[Excluded]:
    if fingerprint(path) != EXCLUDED_SEAL.read_text(encoding="utf-8").strip():
        raise ExamError("the list of excluded companies is not the one that was sealed")
    return read_excluded(path)


def check_documents(folder: Path, rows: list[dict[str, str]]) -> None:
    """The ones that the platform published, which are the ones that the keys quote."""
    for row in rows:
        content = (folder / row["tender"] / f"{row['kind']}.pdf").read_bytes()
        found = base64.b64encode(sha1(content, usedforsecurity=False).digest()).decode()
        if found != row["hash"]:
            raise ExamError(f"{row['tender']}: the {row['kind']} document is another one")


def program() -> str:
    """The fingerprint of the systems that are examined."""
    names = git("ls-files", *PROGRAMS).split()
    return sha256(b"".join((REPOSITORY / name).read_bytes() for name in names)).hexdigest()


def git(*order: str) -> str:
    order = ("git", *order)
    done = subprocess.run(order, cwd=REPOSITORY, check=True, capture_output=True)  # noqa: S603
    return done.stdout.decode().strip()


def check_mark(work: Path, opened: Path) -> dict[str, Any] | None:
    """The mark of an exam that can go on. None if it was never opened."""
    own = work / opened.name
    if not opened.exists() and not own.exists():
        if (work / "ledger.jsonl").exists():
            raise ExamError(f"{work} has the money of something else: the exam needs its own")
        return None
    if not own.exists() or (opened.exists() and opened.read_bytes() != own.read_bytes()):
        raise ExamError(f"the exam was already opened, and not in {work}: see {opened}")
    mark: dict[str, Any] = json.loads(own.read_text(encoding="utf-8"))
    if mark["program"] != program():
        raise ExamError("the exam was opened with another program: it cannot go on with this one")
    shutil.copyfile(own, opened)
    return mark


def write_mark(work: Path, opened: Path) -> None:
    mark = {
        "opened": datetime.now(UTC).isoformat(timespec="milliseconds"),
        "commit": git("rev-parse", "HEAD"),
        "program": program(),
        "model": read_settings().model,
    }
    # First in its folder: if it is cut between the two, the exam can still go on.
    (work / opened.name).write_text(json.dumps(mark, indent=1) + "\n", encoding="utf-8")
    shutil.copyfile(work / opened.name, opened)


def cases_of(part: Part, stores: Path, work: Path) -> dict[str, Case]:
    path = work / f"{part.runs}.cases.json"
    if not path.exists() or json.loads(path.read_text(encoding="utf-8"))["made by"] != made_by():
        without = write_cases(stores, part.companies, path)
        print(f"{part.runs}: {len(part.companies)} tenders, {len(without)} without a company")
    return read_cases(path, part.companies)


def read_options(arguments: list[str], about: str | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=about)
    parser.add_argument("exam", type=Path)
    parser.add_argument("documents", type=Path)
    parser.add_argument("stores", type=Path)
    parser.add_argument("--work", type=Path, required=True)
    parser.add_argument("--limit", type=float, required=True, help="dollars, for all the reports")
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--open", action="store_true")
    parser.add_argument("--address", help="another address, to rehearse with an imitation")
    options = parser.parse_args(arguments)
    if options.work.resolve().is_relative_to(REPOSITORY):
        parser.error("--work has to be out of the repository: it will have texts of the tenders")
    options.work.mkdir(parents=True, exist_ok=True)
    return options


def check_kept(mark: dict[str, Any] | None) -> None:
    if not mark and (loose := git("status", "--porcelain", *PROGRAMS)):
        raise ExamError(f"these programs have changes that are not in the repository: {loose}")


def read_them(
    parts: tuple[Part, ...],
    options: argparse.Namespace,
    mark: dict[str, Any] | None,
    opened: Path,
) -> int:
    """Makes the reports that are missing. The mark is written before the first question."""
    settings = read_settings()
    if options.address:
        settings = replace(settings, address=options.address)
    # The reinforced agent goes after the two readings that it joins.
    steps = [(part, part.jobs(ways)) for ways in ((READING, TEAM), (REINFORCED,)) for part in parts]
    missing = {
        id(jobs): [job for job in jobs if not part.done(options.work, job)] for part, jobs in steps
    }
    many = sum(map(len, missing.values()))
    most = min(many * settings.report_limit, options.limit)
    print(f"{sum(len(jobs) for _, jobs in steps)} reports, {many} left, {most:.2f} $ at most")
    if not many:
        return 0
    cases = {part.runs: cases_of(part, options.stores, options.work) for part in parts}
    documents = {one: pages_of(part.documents / one) for part in parts for one in part.companies}
    if not options.open:
        print("everything is ready. Nothing has been read and nothing has been spent")
        return 0
    if not mark:
        write_mark(options.work, opened)
    asked = Round(settings, options.work, options.limit, options.workers)
    for part, jobs in steps:
        if not asked.do(missing[id(jobs)], documents, cases[part.runs], part.runs):
            print("it stopped. The same order goes on with what is missing")
            return 1
    return 0


def main(arguments: list[str]) -> int:
    options = read_options(arguments, __doc__)
    mark = check_mark(options.work, OPENED)
    check_kept(mark)
    tenders = check_keys(options.exam / "keys")
    check_documents(options.documents, rows_of("test"))
    left_out: dict[str, list[str]] = {}
    for one in check_excluded(options.exam / "excluidas" / "excluidas_test.json"):
        left_out.setdefault(one.tender, []).append(one.company)
    parts = (
        Part("runs", options.documents, {tender: [] for tender in tenders}, TIMES),
        Part("excluded", options.exam / "excluidas" / "pliegos", left_out, EXCLUDED_TIMES),
    )
    return read_them(parts, options, mark, OPENED)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
