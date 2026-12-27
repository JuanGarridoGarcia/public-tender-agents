"""Runs the single agent, the reinforced one or the team, over the tenders. THIS SPENDS MONEY.

Usage: python -m evaluation.run PDF_FOLDER --work FOLDER --limit DOLLARS [--ways whole ...]
       [--tenders 20846195 ...] [--times 3] [--workers 4] [--companies FILE] [--spend]

Without `--spend` it only shows the most that it could cost. Each run leaves two files in
WORK/runs/<way>: its report, which `evaluation.score` marks, and its steps, in `traces/`.
Nothing is paid twice: a run that is done is not repeated, and one that was cut goes on.

The reinforced agent joins two runs of the way `twice` (D-090), so they have to be done before it,
in the same folder. It only pays for its reviewer.

With `--companies`, it reads the practice tenders of D-078 instead, which have no key, or the five
of the rehearsal (D-100). The file is the one of `evaluation.companies`. Each report also says what
the company that won should do.
"""

import argparse
import json
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, replace
from pathlib import Path
from threading import Event
from typing import Any

from evaluation.companies import Case, read_cases
from evaluation.keys import KEYS
from evaluation.reinforced import PAIRS, read_reinforced
from tender_agents.budget import Budget, LimitReachedError, RoundLimitError
from tender_agents.company import advice, always, compare
from tender_agents.model import Model, ModelError
from tender_agents.pdf import pages_of
from tender_agents.recordings import Recordings
from tender_agents.report import Documents, Report, ReportError
from tender_agents.settings import Settings, read_settings
from tender_agents.single import WAYS, read_tender
from tender_agents.team import read_as_team
from tender_agents.trace import Trace

REPOSITORY = Path(__file__).resolve().parents[1]
TEAM, REINFORCED, READING = "team", "reinforced", "twice"
EFFORTS = ("none", "low", "high")  # there is no "medium": it is taken in silence
MOST_FAILURES = 3  # more than these, and the fault is not of one tender


@dataclass(frozen=True)
class Job:
    way: str
    tender: str
    time: int
    effort: str = ""  # how much the model thinks, only when it is not the usual

    @property
    def name(self) -> str:
        return f"{self.tender}.{self.time}"

    @property
    def system(self) -> str:
        """Its reports have their own folder, so they are marked as another system."""
        return f"{self.way}-{self.effort}" if self.effort else self.way


def new_model(settings: Settings, job: Job, work: Path, limit: float) -> Model:
    name = f"{job.system}, {job.name}"
    budget = Budget(
        work / "ledger.jsonl", name, settings.report_limit, settings.report_calls, limit
    )
    answers = Recordings(work / "answers" / job.system / job.tender)
    return Model(settings, budget, answers, repetition=job.time)


def readings_of(job: Job, runs: Path) -> list[Path]:
    """The two runs of the single agent that the reinforced one joins."""
    return [runs / READING / f"{job.tender}.{time}.json" for time in PAIRS[job.time]]


def run(
    job: Job, documents: Documents, model: Model, folder: Path, case: Case | None = None
) -> str:
    """One run, with its two files. A report that fails is an empty one, and says why."""
    before: list[dict[str, Any]] = []
    if job.way == REINFORCED:
        both = [json.loads(path.read_text()) for path in readings_of(job, folder.parent)]
        before = [one["reading"] | {"report": one["report"]} for one in both]
    trace, problem = Trace(model), ""
    companies: dict[str, Any] = {}
    extra: dict[str, Any] = {}
    start = time.monotonic()
    try:
        if job.way == TEAM:
            done_by_all = read_as_team(trace, documents)
            report = done_by_all.report
            extra = {"dropped": done_by_all.dropped, "missing": done_by_all.missing}
        elif job.way == REINFORCED:
            checked = read_reinforced(trace, documents, [one["report"] for one in before])
            report = checked.report
            extra = {"dropped": checked.dropped, "missing": checked.missing}
        else:
            report = read_tender(job.way, trace, documents)
    except RoundLimitError:
        raise
    except (ReportError, LimitReachedError) as error:
        report, problem = Report(), f"{type(error).__name__}: {error}"
    # Until here, without the companies: the reinforced agent does not need the advice about them.
    elapsed = round(time.monotonic() - start, 3)
    failed = [problem] if problem else []
    reading = {
        "cost": sum(step.get("cost", 0) for step in trace.steps),
        "seconds": round(model.budget.seconds(), 3),
        "elapsed": elapsed if _all_asked(trace) else None,
        "lost": failed + [step["lost"] for step in trace.steps if "lost" in step],
    }
    if case and not problem:
        companies, problem = _advise(trace, report, case)
    if case:  # a company without an advice is told, so it is not left out of the figures
        companies = {nif: {"advice": {}} for nif in case.companies} | companies
    # Asking several agents at once takes less than the sum of what each one takes.
    times = [one["elapsed"] for one in before]  # the two readings can be asked at once
    known = _all_asked(trace) and None not in times
    lost = [part for one in before for part in one["lost"]]
    lost += [step["lost"] for step in trace.steps if "lost" in step]
    if lost and not problem:  # the report is good, and it is told that it did not use them
        problem = f"{'without' if job.way == TEAM else 'some pages were lost'}: {lost}"
    pages = {name: len(texts) for name, texts in documents.items()}
    steps = {
        "problem": problem,
        "refused": report.refused,
        "pages": pages,
        "pages read": trace.pages(),
        "steps": trace.steps,
    }
    done: dict[str, Any] = {
        "report": report.content(),
        "cost": model.budget.spent() + sum(one["cost"] for one in before),
        "seconds": round(model.budget.seconds() + sum(one["seconds"] for one in before), 3),
        "elapsed": round(time.monotonic() - start + max(times, default=0), 3) if known else None,
        "problem": problem,
        "reading": reading,
        **extra,
        **({"companies": companies, "always": always(documents)} if case else {}),
    }
    _write(folder / "traces" / f"{job.name}.json", steps)
    _write(folder / f"{job.name}.json", done)  # the last one: with it, the run is done
    return problem


def _all_asked(trace: Trace) -> bool:
    """If part of the answers had been paid before, it is not known how long the report takes."""
    return all(step.get("paid now", True) for step in trace.steps)


def _advise(trace: Trace, report: Report, case: Case) -> tuple[dict[str, Any], str]:
    """What each company that won should do, and what went wrong. The report is still good."""
    companies: dict[str, Any] = {}
    for nif, contracts in case.companies.items():
        try:
            checks, similar = compare(trace, report, case.tender, contracts)
        except RoundLimitError:
            raise
        except LimitReachedError as error:
            return companies, f"a company was not compared: {error}"
        advised = advice(report, checks, similar)
        companies[nif] = {"advice": advised, "similar": similar, "checks": checks}
    return companies, ""


def _write(path: Path, content: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    half = path.with_suffix(".half")
    half.write_text(json.dumps(content, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    half.replace(path)


@dataclass(frozen=True)
class Round:
    """Several runs with the same money."""

    settings: Settings
    work: Path
    limit: float
    workers: int

    def do(
        self,
        jobs: list[Job],
        documents: dict[str, Documents],
        cases: dict[str, Case],
        runs: str = "runs",
    ) -> bool:
        """Makes the runs, and says if it got to the end."""
        stop, failures = Event(), []

        def attend(job: Job) -> None:
            if stop.is_set():
                return
            own = replace(self.settings, reasoning=job.effort or self.settings.reasoning)
            model = new_model(own, job, self.work, self.limit)
            folder = self.work / runs / job.system
            try:
                problem = run(job, documents[job.tender], model, folder, cases.get(job.tender))
            except (RoundLimitError, ModelError) as error:
                stop.set()
                problem = f"stopped: {error}"
            if problem:
                failures.append(job)
                if len(failures) > MOST_FAILURES:
                    stop.set()
            print(f"{job.system} {job.name}: {model.budget.spent():.4f} $ {problem}", flush=True)

        with ThreadPoolExecutor(self.workers) as pool:
            list(pool.map(attend, jobs))
        spent = Budget(self.work / "ledger.jsonl", "", 0, 0, 0).round_spent()
        print(f"{spent:.4f} $ in total")
        return not stop.is_set()


def main(arguments: list[str]) -> int:
    known = sorted(path.stem for path in KEYS.glob("*.json"))
    parser = argparse.ArgumentParser()
    parser.add_argument("documents", type=Path)
    parser.add_argument("--work", type=Path, required=True)
    parser.add_argument("--limit", type=float, required=True, help="dollars, for all the runs")
    parser.add_argument("--ways", nargs="+", choices=[*WAYS, REINFORCED, TEAM], default=list(WAYS))
    parser.add_argument("--tenders", nargs="+")
    parser.add_argument("--companies", type=Path, help="reads the practice tenders, with a company")
    parser.add_argument("--times", type=int, default=3)
    parser.add_argument("--efforts", nargs="+", choices=EFFORTS, default=[""], help="to try them")
    parser.add_argument("--room", type=int, help="tokens of an answer, with what it thinks")
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--spend", action="store_true")
    parser.add_argument("--address", help="another address, to rehearse with an imitation")
    options = parser.parse_args(arguments)
    if options.work.resolve().is_relative_to(REPOSITORY):
        parser.error("--work has to be out of the repository: it will have texts of the tenders")
    cases = read_cases(options.companies) if options.companies else {}
    known = sorted(cases or known)
    if strange := set(options.tenders or ()) - set(known):
        parser.error(f"invalid choice: {sorted(strange)}")
    settings = read_settings()
    if options.address:
        settings = replace(settings, address=options.address)
    if options.room:
        settings = replace(settings, max_output_tokens=options.room)
    jobs = [
        Job(way, tender, time, effort)
        for time in range(1, options.times + 1)
        for tender in options.tenders or known
        for way in options.ways
        for effort in options.efforts
    ]
    runs = options.work / "runs"
    if REINFORCED in options.ways and options.times > len(PAIRS):
        parser.error(f"three readings only give {len(PAIRS)} pairs")
    if REINFORCED in options.ways:
        needed = [one for job in jobs if job.way == REINFORCED for one in readings_of(job, runs)]
        if missing := [path.name for path in needed if not path.exists()]:
            parser.error(f"the reinforced agent joins runs of {READING!r}, not done: {missing}")
    left = [job for job in jobs if not (runs / job.system / f"{job.name}.json").exists()]
    most = min(len(left) * settings.report_limit, options.limit)
    print(f"{len(jobs)} runs, {len(left)} left, {most:.2f} $ at most")
    if not options.spend or not left:
        return 0
    documents = {one: pages_of(options.documents / one) for one in {job.tender for job in left}}
    read = Round(settings, options.work, options.limit, options.workers)
    return 0 if read.do(left, documents, cases) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
