"""Reads the tenders that break the tie of the exam, only once (D-101).

Usage: python -m evaluation.tie_break KEYS PDFS STORES --work FOLDER --limit DOLLARS [--open]

KEYS is the folder with the answer keys, which is out of the repository. As in the exam, without
--open it spends nothing, this program only looks at the fingerprint of each key, and
evaluation/results/tie_break_opened.json does not let it start again.

The three systems have to be the ones that were examined. If a program that makes the reports has
changed since the exam was opened, nothing is read.
"""

import json
import sys
from pathlib import Path

from evaluation import exam
from evaluation.companies import PRACTICE
from evaluation.exam import ExamError, Part
from evaluation.keys import REHEARSAL, fingerprint
from evaluation.run import READING, REINFORCED, TEAM

HERE = Path(__file__).parent
OPENED = HERE / "results" / "tie_break_opened.json"
SEALS = HERE / "tie_break_keys.txt"
TENDERS = 114  # all the closed ones: with some of them it would be opened, and never again
# One reading of each system. The reinforced agent joins two of the single one.
TIMES = {READING: 2, TEAM: 1, REINFORCED: 1}


def check_systems() -> None:
    """The team stays frozen until the tie is broken (D-101, rule 6)."""
    commit = json.loads(exam.OPENED.read_text(encoding="utf-8"))["commit"]
    # The program that opens the exam says nothing in a report.
    made = [name for name in exam.PROGRAMS if name != "evaluation/exam.py"]
    if changed := exam.git("diff", "--name-only", commit, "--", *made):
        raise ExamError(f"the systems are not the ones of the exam: {changed}")


def check_keys(folder: Path) -> list[str]:
    """The tenders that nobody has read, if their keys are the ones that were sealed."""
    paths = sorted(folder.glob("*.json"))
    if [fingerprint(path) for path in paths] != SEALS.read_text(encoding="utf-8").split():
        raise ExamError("the keys are not the ones that were sealed")
    tenders = [path.stem for path in paths]
    if len(tenders) != TENDERS:
        raise ExamError(f"there are {len(tenders)} keys and not {TENDERS}")
    seen = {*PRACTICE.read_text(encoding="utf-8").split(), *(p.stem for p in REHEARSAL.glob("*"))}
    closed = {row["tender"] for row in exam.rows_of("automatic")} - seen
    if others := sorted(set(tenders) - closed):
        raise ExamError(f"these tenders are not closed ones: {others}")
    return tenders


def main(arguments: list[str]) -> int:
    options = exam.read_options(arguments, __doc__)
    mark = exam.check_mark(options.work, OPENED)
    exam.check_kept(mark)
    check_systems()
    tenders = check_keys(options.exam)
    exam.check_documents(
        options.documents, [row for row in exam.rows_of("automatic") if row["tender"] in tenders]
    )
    part = Part("runs", options.documents, {tender: [] for tender in tenders}, TIMES)
    return exam.read_them((part,), options, mark, OPENED)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
