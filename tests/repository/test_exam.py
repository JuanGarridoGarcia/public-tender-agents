"""The list of tenders with which the agents are examined."""

import csv
import re
from collections import Counter
from datetime import date

from tender_agents.documents import SITE
from tests.repository.files import ROOT, repository_files

LIST = "evaluation/tenders.csv"
EXAM = {"test", "framework test"}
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


# T2.18
def test_no_tender_of_the_exam_is_used_anywhere_else() -> None:
    with (ROOT / LIST).open(newline="") as text:
        exam = {row["tender"] for row in csv.DictReader(text) if row["group"] in EXAM}
    found = {
        name: seen
        for name in repository_files()
        if name != LIST and not name.endswith(".pdf")
        if (seen := exam & set(re.findall(r"\d+", (ROOT / name).read_text(errors="ignore"))))
    }
    assert not found, f"the tenders of the exam cannot be used to adjust anything: {found}"
