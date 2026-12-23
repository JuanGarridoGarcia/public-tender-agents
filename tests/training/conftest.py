"""The real awards of the tests of the price model (`tests/fixtures/awards/make.py`)."""

import csv
import hashlib
import re
import urllib.request
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Any

import numpy as np
import pytest

from tender_agents.forecast import NUMBERS
from tests.repository.files import ROOT
from training import model, titles
from training.model import Model
from training.rivals import Guess, Table

AWARDS = Path(__file__).parents[1] / "fixtures" / "awards"
TEXTS = {
    "lot", "cpv", "cpv2", "cpv3", "cpv5", "buyer", "region", "contract_type", "buyer_type",
    "procedure", "funding", "urgency", "buyer_and_sector", "title", "lot_title",
}  # fmt: skip
ANSWERS = ("bids", "single", "discount", "day")


def table(name: str) -> Table:
    with (AWARDS / f"{name}.csv").open() as file:
        lines = list(csv.DictReader(file))
    found: Table = {}
    for column in lines[0]:
        values = [line[column] for line in lines]
        if column in TEXTS:
            # As `read` gives them: the titles, each one with its own length.
            titles = column in ("title", "lot_title")
            found[column] = np.array(values, dtype=object if titles else str)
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
        patch.setitem(model.SINGLE, "iterations", trees)
        patch.setitem(model.SINGLE, "depth", 5)
        for settings in (model.MIDDLE, model.END):
            patch.setitem(settings, "min_data_in_leaf", awards)
            patch.setitem(settings, "num_iterations", trees)
        for name in model.NAMES:
            patch.setitem(model.NAMES, name, 5)
        patch.setattr(titles, "LEAST", 5)
        yield


@pytest.fixture(scope="session")
def trained(learn: Table) -> Model:
    with small_trees():
        return Model.learn(learn)


@pytest.fixture(scope="session")
def engine() -> Path:
    """The engine of CatBoost that the image carries, downloaded once per machine."""
    line = re.search(r"--checksum=sha256:(\w+)\s+\\\s+(\S+\.so)", (ROOT / "Dockerfile").read_text())
    assert line
    fingerprint, address = line.groups()
    path = Path.home() / ".cache/tender-agents" / fingerprint / "libcatboostmodel.so"
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        with urllib.request.urlopen(address, timeout=60) as answer:
            path.write_bytes(answer.read())
    assert hashlib.sha256(path.read_bytes()).hexdigest() == fingerprint
    return path


def examples(rows: Table) -> list[dict[str, Any]]:
    """As they come from the table `examples`: an empty value is None, and yes or no is a bool."""
    found = []
    for i in range(len(rows["tender"])):
        example: dict[str, Any] = {}
        for name in (*model.NAMES, *NUMBERS, "title", "lot_title"):
            value = rows[name][i : i + 1].tolist()[0]
            empty = value in ("none", "") or value != value
            example[name] = None if empty else value
        for name in ("has_lots", "over_threshold"):
            if example[name] in (0, 1):
                example[name] = bool(example[name])
        found.append(example)
    return found
