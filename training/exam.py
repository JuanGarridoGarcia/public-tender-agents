"""The exam of the price model, which is opened only once for each recipe (D-034).

It has been opened twice. The settings of the first recipe were older than the words of the title,
so they were searched again and the exam was repeated, with rules written before (D-045).

Usage: python -m training.exam STORE/state MODEL            a rehearsal, with the year before
       python -m training.exam STORE/state MODEL --open     the exam

The model learns again from everything that was known the day the exam starts, and answers about
the tenders published in the twelve months after it. Nothing is chosen here.

The rehearsal does the same one year earlier, with the months that were used to adjust the model,
so it has to find what `training/results/model.json` says. It only prints it.

training/results/exam_2.json   what the exam found. If the file exists, the exam cannot be opened
training/results/exam.json     what the first one had found
"""

import json
import sys
from pathlib import Path
from typing import Any

import numpy as np

from tender_agents.past import open_past
from tender_agents.prices import NOW, prepare
from training.model import Model, advantage, measure
from training.rivals import AFTER, EXAM, LEARN, RIVALS, TUNE, Guess, Table, published, read

RESULTS = Path(__file__).parent / "results" / "exam_2.json"


def verdict(margins: dict[str, dict[str, Any]]) -> dict[str, bool]:
    """If the model stays for each answer: it beats both rivals in IT, with all the interval."""
    return {
        answer: all(margins[rival][answer][0] > 0 for rival in RIVALS)
        for answer in ("discount", "single")
    }


def without_doubtful(ask: Table, guesses: dict[str, Guess]) -> dict[str, Any]:
    """The discount without the zeros that have five bids or more, which can be false (D-033)."""
    doubtful = (ask["discount"] == 0) & (ask["bids"] >= 5)
    sure = ask | {"discount": np.where(doubtful, np.nan, ask["discount"])}
    margins = advantage(sure, guesses)
    return {
        "left out": int(doubtful.sum()),
        "advantage": {
            who: {rival: found["discount"] for rival, found in rivals.items()}
            for who, rivals in margins.items()
        },
        "error": {
            who: {
                name: float(np.nanmean(100 * np.abs(sure["discount"] - guess.middle)[chosen]))
                for name, guess in guesses.items()
            }
            for who, chosen in {
                "all": np.ones(len(sure["it"]), bool),
                "IT": sure["it"] == 1,
            }.items()
        },
    }


def main(store: str, model: str, really: str = "") -> None:
    if really not in ("", "--open"):
        raise ValueError(f"unknown option: {really}")
    if really and RESULTS.exists():
        raise ValueError(f"the exam was already opened: {RESULTS}")
    start, end = (EXAM, AFTER) if really else (TUNE, EXAM)
    with open_past(Path(store)) as db:
        prepare(db)
        learn = read(db, LEARN, start, start)
        ask = read(db, start, end, NOW, last=end)
        asked = published(db, start, end)
    trained = Model.learn(learn, start)
    # The model is kept before anything is known about how well it does.
    trained.save(Path(model))
    guesses, found = measure(trained, learn, ask)
    found["asked"] = asked  # also the ones that nobody has won yet
    found["stays"] = verdict(found["advantage"]["IT"])
    found["without doubtful zeros"] = without_doubtful(ask, guesses)
    text = json.dumps(found, indent=1, default=float) + "\n"
    if really:
        RESULTS.write_text(text)
    else:
        print(text)


if __name__ == "__main__":
    main(*sys.argv[1:])
