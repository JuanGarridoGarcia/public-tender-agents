"""The single agent with the money of the team, which is the second rival of the team (D-090).

It joins two readings of the single agent and checks its own warnings, with the instructions of the
reviewer of the team. The two readings are not asked again: they are runs of the single agent.
"""

from dataclasses import asdict
from typing import Any

from evaluation.grade import same_thing
from evaluation.keys import KINDS
from tender_agents.report import Documents, Report, ReportError
from tender_agents.team import Desk, Done, review
from tender_agents.trace import Trace

# Which two readings each repetition joins. Three readings give three pairs.
PAIRS = {1: (1, 2), 2: (1, 3), 3: (2, 3)}


def join(readings: list[dict[str, Any]]) -> Report:
    """What any of them says. The lines that say the same stay once, as the first one wrote it."""
    readings = [one for one in readings if "requirements" in one]
    if not readings:
        raise ReportError("neither of the two readings could be used")
    report = Report({part: [] for part in KINDS})
    for part, lines in report.lists.items():
        for reading in readings:
            known = list(lines)
            for line in reading[part]:
                # Each line of the others answers for one line of this reading.
                same = next((one for one in known if same_thing(one, line)), None)
                if same is None:
                    lines.append(line)
                else:
                    known.remove(same)
    report.absent = sorted(set.intersection(*(set(one["absent"]) for one in readings)))
    return report


def read_reinforced(trace: Trace, documents: Documents, readings: list[dict[str, Any]]) -> Done:
    """One report from the reports of two readings. Only the reviewer is asked."""
    report = asdict(join(readings))
    trace.note("join", lines={part: len(lines) for part, lines in report["lists"].items()})
    done = review(report, Desk(trace, documents))
    checked = Report(**done.get("report", report))
    return Done(checked, done["dropped"], sorted(done.get("lost", {})))
