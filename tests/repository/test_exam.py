"""The list of tenders with which the agents are examined."""

import csv
import re
from datetime import date

from tender_agents.documents import SITE
from tests.repository.files import ROOT, repository_files

LIST = "evaluation/tenders.csv"


# T2.18
def test_the_exam_is_clean() -> None:
    with (ROOT / LIST).open(newline="") as text:
        rows = list(csv.DictReader(text))
    groups = {name: {row["tender"] for row in rows if row["group"] == name}
              for name in ("test", "automatic")}  # fmt: skip
    assert {name: len(tenders) for name, tenders in groups.items()} == {
        "test": 20,
        "automatic": 200,
    }
    assert not groups["test"] & groups["automatic"]
    assert len({(row["tender"], row["kind"]) for row in rows}) == len(rows) == 440
    assert len({row["hash"] for row in rows}) == 440, "two tenders have the same document"
    assert all(row["address"].startswith(SITE) for row in rows)
    days = [date.fromisoformat(row["published"]) for row in rows if row["group"] == "test"]
    assert date(2026, 6, 1) <= min(days) <= max(days) < date(2026, 10, 1)


# T2.18
def test_no_tender_of_the_exam_is_used_anywhere_else() -> None:
    with (ROOT / LIST).open(newline="") as text:
        exam = {row["tender"] for row in csv.DictReader(text) if row["group"] == "test"}
    found = {
        name: seen
        for name in repository_files()
        if name != LIST and not name.endswith(".pdf")
        if (seen := exam & set(re.findall(r"\d+", (ROOT / name).read_text(errors="ignore"))))
    }
    assert not found, f"the tenders of the exam cannot be used to adjust anything: {found}"
