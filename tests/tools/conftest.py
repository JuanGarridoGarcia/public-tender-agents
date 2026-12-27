"""The public record as the tools read it, with real tenders and two small price models."""

import json
from pathlib import Path

import pytest

from tender_agents.record import Record
from tender_agents.release import FILES, fingerprint
from tests.ingest.conftest import MONTHS, load_pages
from tests.training.conftest import engine, learn, small_trees, table
from training.model import Model

__all__ = ["engine", "learn"]

STATE = sorted(p for name in ("prices", "exploration", "past") for p in MONTHS.glob(f"{name}/*/*"))
# The two stores of the platform. The companies of these awards are only in the second one.
REGIONS = sorted(MONTHS.glob("company/*/*"))
# Version 1 stopped learning on the day that 8027306 was published, and version 2 on the one of
# 16051904. The figures are the ones of the small models and mean nothing.
UNTIL = {1: "2021-07-28", 2: "2024-11-13"}


def load(stores: Path, state: list[Path], regions: list[Path]) -> Path:
    with pytest.MonkeyPatch.context() as patch:
        # These months have one or two tenders, so comparing them says nothing (T2.7 does it).
        patch.setattr("tender_agents.store.check", lambda *_: ([], []))
        load_pages(state, stores / "state")
        load_pages(regions, stores / "regions")
    return stores


@pytest.fixture(scope="session")
def models(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """The two versions, each one with its record. They are not the same model."""
    folder = tmp_path_factory.mktemp("models")
    for version, until in UNTIL.items():
        own = folder / f"version_{version}"
        with small_trees(trees=20 * version):
            Model.learn(table("learn")).save(own)
        files = {name: {"sha256": fingerprint(own / name)} for name in FILES}
        marks = {"IT": {"inside the range": 0.7635}} if version == 1 else None
        about = {"version": version, "learnt until": until, "marks": marks, "files": files}
        (folder / f"{version}.json").write_text(json.dumps(about))
    return folder


def new_record(stores: Path, models: Path, engine: Path) -> Record:
    # The newest one goes first, so the order of the list is not what decides.
    return Record(stores, models, engine, [models / f"{version}.json" for version in (2, 1)])


@pytest.fixture(scope="session")
def stores(tmp_path_factory: pytest.TempPathFactory) -> Path:
    return load(tmp_path_factory.mktemp("record"), STATE, REGIONS)


@pytest.fixture(scope="session")
def record(stores: Path, models: Path, engine: Path) -> Record:
    return new_record(stores, models, engine)
