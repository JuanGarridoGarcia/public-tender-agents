"""The real awards of the tests of the price model (`tests/fixtures/awards/make.py`)."""

import csv
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Any

import numpy as np
import pytest

from tender_agents.forecast import NUMBERS
from training import model
from training.model import Model
from training.rivals import Guess, Table

AWARDS = Path(__file__).parents[1] / "fixtures" / "awards"
TEXTS = {
    "lot", "cpv", "cpv2", "cpv3", "cpv5", "buyer", "region", "contract_type", "buyer_type",
    "procedure", "funding", "urgency", "buyer_and_sector",
}  # fmt: skip
ANSWERS = ("bids", "single", "discount", "day")


def table(name: str) -> Table:
    with (AWARDS / f"{name}.csv").open() as file:
        lines = list(csv.DictReader(file))
    found: Table = {}
    for column in lines[0]:
        values = [line[column] for line in lines]
        if column in TEXTS:
            found[column] = np.array(values)
        else:
            kind = "datetime64[us]" if column in ("known_from", "day") else "float64"
            found[column] = np.array(values, dtype=kind)
    return found


@pytest.fixture(scope="session")
def learn() -> Table:
    return table("learn")


@pytest.fixture(scope="session")
def ask() -> Table:
    return table("ask")


def some(rows: Table, which: Any) -> Table:
    return {name: column[which] for name, column in rows.items()}


def said(guess: Guess) -> np.ndarray[Any, np.dtype[np.float64]]:
    return np.column_stack([guess.single, guess.low, guess.middle, guess.high])


@contextmanager
def small_trees(awards: int = 20, trees: int = 60) -> Iterator[None]:
    """The settings of the model ask for hundreds of awards in each branch. Here there are few."""
    with pytest.MonkeyPatch.context() as patch:
        for settings in (model.SINGLE, model.MIDDLE, model.END):
            patch.setitem(settings, "min_data_in_leaf", awards)
            patch.setitem(settings, "num_iterations", trees)
        for name in model.NAMES:
            patch.setitem(model.NAMES, name, 5)
        yield


@pytest.fixture(scope="session")
def trained(learn: Table) -> Model:
    with small_trees():
        return Model.learn(learn)


def examples(rows: Table) -> list[dict[str, Any]]:
    """As they come from the table `examples`: an empty value is None, and yes or no is a bool."""
    found = []
    for i in range(len(rows["tender"])):
        example: dict[str, Any] = {}
        for name in (*model.NAMES, *NUMBERS):
            value = rows[name][i].item()
            empty = value == "none" or value != value
            example[name] = None if empty else value
        for name in ("has_lots", "over_threshold"):
            if example[name] in (0, 1):
                example[name] = bool(example[name])
        found.append(example)
    return found
