"""The model that learns until today (D-046), which has no marks and opens no exam."""

import ast
import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pytest

from tender_agents.release import RECORD, released
from tests.ingest.conftest import MONTHS, load_pages
from tests.training.conftest import small_trees
from training import exam, latest
from training.model import Model
from training.rivals import AFTER, EXAM, Table

KEPT = latest.LATEST


@pytest.fixture(scope="module")
def months(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """A few real records. The months without any of them are empty folders."""
    folders = ("past", "prices", "exploration")
    pages = sorted(page for name in folders for page in MONTHS.glob(f"{name}/*/*"))
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr("tender_agents.store.check", lambda *_: ([], []))
        path = load_pages(pages, tmp_path_factory.mktemp("latest") / "store")
    for month in latest._months(datetime(2026, 12, 1, tzinfo=UTC)):
        (path / month).mkdir(exist_ok=True)
    return path


@pytest.fixture
def store(months: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    monkeypatch.setattr(latest, "LATEST", tmp_path / "latest.json")
    path = tmp_path / "store"
    path.mkdir()
    for month in months.iterdir():
        (path / month.name).symlink_to(month)
    return path


@pytest.fixture
def seen(monkeypatch: pytest.MonkeyPatch) -> dict[str, Any]:
    """What the model is given to learn. It learns nothing."""
    found: dict[str, Any] = {}

    class Pupil:
        @classmethod
        def learn(cls, table: Table, until: datetime) -> "Pupil":
            found.update(table=table, until=until)
            return cls()

        def save(self, folder: Path) -> None:
            folder.mkdir()
            for name in ("discount.json.gz", "single.cbm"):
                (folder / name).write_text(name)

    monkeypatch.setattr(latest, "Model", Pupil)
    return found


# T3.27
@pytest.mark.parametrize(("until", "enters"), [("2026-01-26", False), ("2026-01-27", True)])
def test_it_learns_from_all_that_was_known_and_nothing_else(
    until: str,
    enters: bool,
    store: Path,
    seen: dict[str, Any],
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # The real records after the exam have no winner yet, so the day comes some months earlier.
    monkeypatch.setattr(latest, "AFTER", EXAM)
    latest.main(str(store), str(tmp_path / "model"), "3", until)
    learnt = seen["table"]["tender"].tolist()
    # The winner of 18812355, published on 19 January, was known on the 26th at 18:05.
    assert (18812355 in learnt) == enters
    # Known in August 2025. The exam did not let the model learn from it.
    assert 17275270 in learnt
    # The oldest one is from January 2021.
    assert 6960404 in learnt
    assert seen["until"] == datetime.fromisoformat(until).replace(tzinfo=UTC)
    record = json.loads(latest.LATEST.read_text())
    assert (record["learnt until"], record["learnt from"]) == (until, len(learnt))


# T3.27
@pytest.mark.parametrize(
    ("until", "without", "reason"),
    [
        ("2026-10-19", None, None),  # the last record is from the evening of the 16th
        ("2026-10-20", None, "ends on 2026-10-16"),
        ("2026-12-01", None, "ends on 2026-10-16"),
        ("2027-01-01", None, "does not have 202612"),
        ("2026-10-19", "202608", "does not have 202608"),
        ("2026-10-19", "201902", "does not have 201902"),  # the history of the buyers
        ("2026-05-31", None, "before the end of the exam"),
        ("2025-06-01", None, "before the end of the exam"),
        ("2026-10-19T10:00", None, "isoformat"),
    ],
)
def test_it_does_not_learn_from_half_a_store(
    until: str,
    without: str | None,
    reason: str | None,
    store: Path,
    seen: dict[str, Any],
    tmp_path: Path,
) -> None:
    if without:
        (store / without).unlink()
    ask = str(store), str(tmp_path / "model"), "3", until
    if reason is None:
        latest.main(*ask)
        assert latest.LATEST.exists()
        return
    with pytest.raises(ValueError, match=reason):
        latest.main(*ask)
    assert not seen, "it learnt before refusing"
    assert not latest.LATEST.exists()
    assert not (tmp_path / "model").exists()


# T3.28
def test_its_record_has_its_files_and_no_marks(store: Path, tmp_path: Path, engine: Path) -> None:
    used, folder = RECORD.read_bytes(), tmp_path / "model"
    with small_trees(awards=1, trees=5):
        latest.main(str(store), str(folder), "9", "2026-10-19")
    assert released(folder, engine, latest.LATEST)
    record = json.loads(latest.LATEST.read_text())
    assert record["version"] == 9
    assert record["marks"] is None
    assert RECORD.read_bytes() == used, "the record of the exam is another one"


# T3.28
def test_the_real_record_does_not_take_the_marks_of_the_exam() -> None:
    record, examined = (json.loads(path.read_text()) for path in (KEPT, RECORD))
    assert record["marks"] is None
    assert record["version"] > examined["version"]
    assert datetime.fromisoformat(record["learnt until"]).replace(tzinfo=UTC) >= AFTER
    assert record["learnt from"] > examined["learnt from"]
    for name, file in record["files"].items():
        assert file["sha256"] != examined["files"][name]["sha256"], name
    assert "Ministerio de Hacienda" in record["source"]


# T3.29
def test_nobody_else_opens_the_months_of_the_exam() -> None:
    allowed = {Path(str(program.__file__)).name for program in (exam, latest)}
    openers = set()
    for program in Path(str(latest.__file__)).parent.rglob("*.py"):
        for node in ast.walk(ast.parse(program.read_text())):
            if not isinstance(node, ast.Call):
                continue
            called = getattr(node.func, "id", getattr(node.func, "attr", None))
            # The last day is the fifth thing that `read` is given. It can hide in a * or a **.
            hidden = any(isinstance(one, ast.Starred) for one in node.args)
            names = {word.arg for word in node.keywords}
            more = len(node.args) > 4 or hidden or None in names
            if "last" in names or (called == "read" and more):
                openers.add(program.name)
    assert openers == allowed, "only the exam and the final model can read those months (D-034)"


# T3.29
def test_the_final_model_measures_nothing() -> None:
    """Its months include the ones of the exam, so any error it gave would be a third reading."""
    tree = ast.parse(Path(str(latest.__file__)).read_text())
    names = {getattr(node, key, None) for node in ast.walk(tree) for key in ("id", "attr", "name")}
    assert not names & {"measure", "compare", "errors", "advantage", "groups", "guess", "print"}
    assert Model.__name__ in names
