"""The figures of the documents are the ones of the saved results (E-025)."""

import json
import re

from tests.repository.files import ROOT
from training.model import RESULTS

ROWS = {
    "Nothing known": "nothing",
    "Rule of three": "rule of three",
    "Linear regression": "linear regression",
    "**The model**": "model",
}


# T3.16
def test_the_figures_of_the_documents_are_the_measured_ones() -> None:
    found = json.loads(RESULTS.read_text())
    text = (ROOT / "docs/evaluation.md").read_text()
    [part] = re.findall(r"^\*\*Where it is now\.\*\*.*?(?=^## )", text, re.M | re.S)
    for title, name in ROWS.items():
        [row] = [line for line in part.splitlines() if line.startswith(f"| {title} |")]
        expected = [
            f"{found[who][name][answer]:.2f}"
            for who in ("IT", "all")
            for answer in ("discount", "single")
        ]
        assert row.replace("*", "").split(" | ")[1:] == [*expected[:-1], f"{expected[-1]} |"], title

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
def test_the_card_of_the_model_has_the_measured_figures() -> None:
    found = json.loads(RESULTS.read_text())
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
