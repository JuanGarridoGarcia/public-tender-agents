"""The list of tenders with which the agents are examined."""

import csv
import hashlib
import re
from collections import Counter
from datetime import date

import pytest

from tender_agents.documents import SITE
from tests.repository.files import ROOT, repository_files

LIST = "evaluation/tenders.csv"
EXAM = {"test", "framework test"}
BUILDS = ("src/", "evaluation/keys/", "evaluation/practice.txt")  # where the agents are made
SIZES = {"test": 20, "automatic": 200, "framework test": 2, "framework automatic": 8}


# T2.18
def test_the_exam_is_clean() -> None:
    with (ROOT / LIST).open(newline="") as text:
        rows = list(csv.DictReader(text))
    tenders = {(row["tender"], row["group"]) for row in rows}
    assert Counter(group for _, group in tenders) == SIZES
    assert len({tender for tender, _ in tenders}) == len(tenders), "a tender is in two groups"
    assert len({(row["tender"], row["kind"]) for row in rows}) == len(rows) == 2 * len(tenders)
    assert len({row["hash"] for row in rows}) == len(rows), "two tenders have the same document"
    assert all(row["address"].startswith(SITE) for row in rows)
    days = [date.fromisoformat(row["published"]) for row in rows if row["group"] in EXAM]
    assert date(2026, 6, 1) <= min(days) <= max(days) < date(2026, 10, 1)


# Each group of opened keys: its folder, the group of its tenders and the file with its seals.
OPENED = {
    "evaluation/opened/exam": ("test", "evaluation/exam_keys.txt"),
    "evaluation/opened/tie_break": ("automatic", "evaluation/tie_break_keys.txt"),
}


# T2.18
@pytest.mark.parametrize("folder", OPENED)
def test_the_opened_keys_are_the_sealed_ones(folder: str) -> None:
    group, seals = OPENED[folder]
    files = sorted((ROOT / folder).iterdir())
    found = [hashlib.sha256(path.read_bytes()).hexdigest() for path in files]
    assert found == (ROOT / seals).read_text().split(), f"{folder}: a key changed after its seal"
    with (ROOT / LIST).open(newline="") as text:
        tenders = {row["tender"] for row in csv.DictReader(text) if row["group"] == group}
    names = {path.name.removesuffix(".json") for path in files}
    assert names <= tenders, f"{folder}: these are not of the group {group}: {names - tenders}"
    assert group != "test" or names == tenders


# T2.18
def test_no_tender_that_judged_is_used_to_build() -> None:
    """The numbers of the exam only in the list and in its keys. The agents, no opened tender."""
    with (ROOT / LIST).open(newline="") as text:
        exam = {row["tender"] for row in csv.DictReader(text) if row["group"] in EXAM}
    opened = {path.stem for folder in OPENED for path in (ROOT / folder).iterdir()}
    found = {}
    for name in repository_files():
        if name == LIST or name.endswith(".pdf") or name.startswith(tuple(OPENED)):
            continue
        banned = exam | opened if name.startswith(BUILDS) else exam
        said = name + (ROOT / name).read_text(errors="ignore")
        if seen := banned & set(re.findall(r"\d+", said)):
            found[name] = seen
    assert not found, f"the tenders that judge cannot be used to adjust anything: {found}"
