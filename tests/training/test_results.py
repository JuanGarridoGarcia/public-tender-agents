"""The figures of the documents are the ones of the saved results (E-025)."""

import json
import re
from pathlib import Path

import pytest

from tests.repository.files import ROOT
from training import exam, model

ROWS = {
    "Nothing known": "nothing",
    "Rule of three": "rule of three",
    "Linear regression": "linear regression",
    "**The model**": "model",
}


# T3.16
@pytest.mark.parametrize(
    ("title", "results"), [("The exam", exam.RESULTS), ("Before the exam", model.RESULTS)]
)
def test_the_figures_of_the_documents_are_the_measured_ones(title: str, results: Path) -> None:
    found = json.loads(results.read_text())
    text = (ROOT / "docs/evaluation.md").read_text()
    [part] = re.findall(
        rf"^\*\*{title}\.\*\*.*?(?=^## |^\*\*The first|^\*\*Before)", text, re.M | re.S
    )
    for who_says, name in ROWS.items():
        [row] = [line for line in part.splitlines() if line.startswith(f"| {who_says} |")]
        expected = [
            f"{found[who][name][answer]:.2f}"
            for who in ("IT", "all")
            for answer in ("discount", "single")
        ]
        assert row.replace("*", "").split(" | ")[1:] == [*expected[:-1], f"{expected[-1]} |"], (
            who_says
        )

    margins = found["advantage"]["IT"]["linear regression"]
    ranges = [f"{100 * found[who]['model']['inside the range']:.0f} %" for who in ("IT", "all")]
    awards = [f"{found[who]['awards']:,}" for who in ("IT", "all")]
    for sentence in (
        "by {:.2f} to {:.2f} points in the discount".format(*margins["discount"]),
        "by {:.2f} to {:.2f} in the single bid".format(*margins["single"]),
        "{} of the times in IT and {} with all the sectors".format(*ranges),
        "{} awards of IT and {} in total".format(*awards),
    ):
        assert sentence in part, sentence


# T3.16
def test_the_first_reading_of_the_exam_is_still_told() -> None:
    first = json.loads(exam.RESULTS.with_name("exam.json").read_text())
    text = (ROOT / "docs/evaluation.md").read_text().split("**The first reading.**")[1]
    marks = [first[who]["model"][name] for who in ("IT", "all") for name in ("discount", "single")]
    assert (
        "| **The model** | " + " | ".join(f"**{mark:.2f}**" for mark in marks) + " |"
        in (text.split("**Before the exam.**")[0])
    )


# T3.16
def test_the_card_of_the_model_has_the_figures_of_the_exam() -> None:
    found = json.loads(exam.RESULTS.read_text())
    text = (ROOT / "docs/model_card.md").read_text()
    for name, words in (("model", "points on average"), ("nothing", "when nothing is known")):
        assert f"by {found['IT'][name]['discount']:.2f} {words}" in text
    rows = [line for line in text.splitlines() if re.search(r"^\|.* % \|.* % \|.* % \|$", line)]
    expected = [
        "| {:,} | {:.1f} | {:.0f} % | {:.0f} % | {:.0f} % |".format(
            group["awards"],
            group["discount"],
            *(100 * group[name] for name in ("inside the range", "single said", "single real")),
        )
        for kind in found["groups"].values()
        for group in kind.values()
    ]
    # All the groups are in the table, also the bad ones.
    assert sorted(line[line.index(" | ") + 1 :] for line in rows) == sorted(expected)
