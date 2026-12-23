"""What the model says of future tenders is kept before anybody knows the answer (D-047)."""

import ast
import csv
import json
import shutil
from collections.abc import Iterator
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import numpy as np
import pytest

from tender_agents.past import Database, open_past
from tender_agents.prices import prepare
from tender_agents.release import fingerprint, released
from tests.ingest.conftest import MONTHS, load_pages
from tests.training.conftest import small_trees
from training import future, latest
from training.rivals import RIVALS, TUNE, Guess, Table, waiting

LEARNT = datetime(2025, 1, 1, tzinfo=UTC)  # the winner of 16051904 was known on the 25th
FIELDS = ("single", "low", "middle", "high")


@pytest.fixture(scope="module")
def months(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """A few real records. The months without any of them are empty folders."""
    folders = ("past", "prices", "exploration")
    pages = sorted(page for name in folders for page in MONTHS.glob(f"{name}/*/*"))
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr("tender_agents.store.check", lambda *_: ([], []))
        path = load_pages(pages, tmp_path_factory.mktemp("future") / "store")
    for month in latest._months(datetime(2026, 12, 1, tzinfo=UTC)):
        (path / month).mkdir(exist_ok=True)
    return path


def until(month: str, months: Path, folder: Path) -> Path:
    """The same store, as it was when a month ended."""
    folder.mkdir()
    for one in months.iterdir():
        if one.name <= month:
            (folder / one.name).symlink_to(one)
    return folder


@pytest.fixture(scope="module")
def march(months: Path, tmp_path_factory: pytest.TempPathFactory) -> Path:
    return until("202503", months, tmp_path_factory.mktemp("march") / "store")


@pytest.fixture(scope="module")
def learnt(march: Path, tmp_path_factory: pytest.TempPathFactory) -> Path:
    """The folder of a small model that learnt until January 2025, next to its record."""
    folder = tmp_path_factory.mktemp("learnt")
    with pytest.MonkeyPatch.context() as patch, small_trees(awards=1, trees=5):
        # The real records after the exam are not of IT, so the present comes earlier.
        patch.setattr(latest, "AFTER", TUNE)
        patch.setattr(latest, "LATEST", folder / "latest.json")
        latest.main(str(march), str(folder / "model"), "5", f"{LEARNT:%Y-%m-%d}")
    return folder


@pytest.fixture
def kept(learnt: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """Where the answers are kept."""
    monkeypatch.setattr(future, "LATEST", learnt / "latest.json")
    monkeypatch.setattr(future, "FOLDER", tmp_path / "future")
    return tmp_path / "future"


@pytest.fixture
def past(march: Path) -> Iterator[Database]:
    with open_past(march) as db:
        prepare(db)
        yield db


def rows(path: Path) -> list[dict[str, str]]:
    with path.open() as file:
        return list(csv.DictReader(file))


# T3.30
@pytest.mark.parametrize(
    ("month", "ends", "asked", "decided"),
    [
        ("202502", "202503", [16616258], 0),  # its winner was known on 4 April
        ("202502", "202504", [], 1),
        ("202107", "202110", [8027306], 0),
        ("202107", "202111", [], 1),  # nobody bid: it will never have a winner
        ("202202", "202203", [9297953], 0),  # its three lots were not known yet (D-026)
        ("202202", "202204", [], 3),
        ("202501", "202502", [16559659], 0),
        ("202606", "202606", [], 0),  # 19957503 has no winner, but it is not of IT
    ],
)
def test_it_only_asks_about_what_nobody_has_won(
    month: str, ends: str, asked: list[int], decided: int, months: Path, tmp_path: Path
) -> None:
    since = datetime.strptime(month, "%Y%m").replace(tzinfo=UTC)
    after = since.replace(month=since.month + 1)
    with open_past(until(ends, months, tmp_path / "store")) as db:
        prepare(db)
        found, won = waiting(db, since, after)
    assert found["tender"].tolist() == asked
    assert won == decided


# T3.30
@pytest.mark.parametrize(
    ("awards", "lots"),
    [
        ("SELECT * FROM awards WHERE lots != ['2']", ["2"]),
        ("SELECT * FROM awards WHERE lots = ['2']", ["1", "3"]),
        # An award that does not say its lots is of the whole tender.
        ("SELECT * REPLACE ([]::VARCHAR[] AS lots) FROM awards WHERE lots = ['2']", []),
    ],
)
def test_a_lot_waits_although_another_one_has_a_winner(
    awards: str, lots: list[str], months: Path, tmp_path: Path
) -> None:
    since, after = datetime(2022, 2, 1, tzinfo=UTC), datetime(2022, 3, 1, tzinfo=UTC)
    with open_past(until("202204", months, tmp_path / "store")) as db:
        prepare(db)
        # The three lots of 9297953 were decided the same day. Here some of them were not.
        db.execute(f"CREATE TEMP TABLE others AS {awards}")
        db.execute("CREATE OR REPLACE TEMP VIEW awards AS SELECT * FROM others")
        found, won = waiting(db, since, after)
    assert found["lot"].tolist() == lots
    assert won == 3 - len(lots)


# T3.30
def test_no_answer_is_kept(march: Path, learnt: Path, kept: Path, engine: Path) -> None:
    future.main(str(march), str(learnt / "model"), "202502", engine)
    [row] = rows(kept / "202502.csv")
    said = [f"{who}: {field}" for who in ("model", *RIVALS) for field in FIELDS]
    assert list(row) == ["tender", "lot", "published", *said]
    assert (row["tender"], row["lot"], row["published"]) == ("16616258", "", "2025-02-05")


# T3.31
def test_what_is_kept_is_what_they_said(
    march: Path,
    learnt: Path,
    kept: Path,
    engine: Path,
    past: Database,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    taught: list[Table] = []

    def spy(name: str) -> Any:
        def rival(learn: Table, ask: Table) -> Guess:
            taught.append(learn)
            return RIVALS[name](learn, ask)

        return rival

    monkeypatch.setattr(future, "RIVALS", {name: spy(name) for name in RIVALS})
    future.main(str(march), str(learnt / "model"), "202502", engine)
    [row] = rows(kept / "202502.csv")

    asked = past.execute("SELECT * FROM examples WHERE tender = 16616258")
    names = [column[0] for column in asked.description]
    [example] = asked.fetchall()
    price = released(learnt / "model", engine, learnt / "latest.json")
    ours = price.forecast(dict(zip(names, example, strict=True)))
    since, after = datetime(2025, 2, 1, tzinfo=UTC), datetime(2025, 3, 1, tzinfo=UTC)
    said = {"model": ours} | {
        name: rival(latest.known(past, LEARNT), waiting(past, since, after)[0])
        for name, rival in RIVALS.items()
    }
    for name, guess in said.items():
        for field in FIELDS:
            [expected] = np.atleast_1d(getattr(guess, field))
            assert float(row[f"{name}: {field}"]) == pytest.approx(expected, abs=1e-4), name

    record = json.loads((learnt / "latest.json").read_text())
    assert len(taught) == len(RIVALS)
    for table in taught:
        assert len(table["tender"]) == record["learnt from"]
        assert table["known_from"].max() < np.datetime64(LEARNT.replace(tzinfo=None))
    about = json.loads((kept / "202502.json").read_text())
    assert about["version"] == 5
    assert about["sha256"] == fingerprint(kept / "202502.csv")
    assert about["model"] == {name: file["sha256"] for name, file in record["files"].items()}
    assert (about["asked"], about["left out, already decided"]) == (1, 0)
    assert about["the data ends"].startswith("2025-03-29")
    assert abs(datetime.now(UTC) - datetime.fromisoformat(about["kept"])).total_seconds() < 600


# T3.31
def test_it_measures_nothing() -> None:
    tree = ast.parse(Path(str(future.__file__)).read_text())
    names = {getattr(node, key, None) for node in ast.walk(tree) for key in ("id", "attr", "name")}
    assert not names & {"measure", "compare", "errors", "advantage", "margin", "answered", "print"}


# T3.32
@pytest.mark.parametrize(
    ("month", "without", "reason"),
    [
        ("202411", None, "is not the future"),
        ("202412", None, "no IT tender"),  # the first one that it can be asked about
        ("202504", None, "does not have 202504"),
        ("202503", None, "no IT tender"),
        ("202502", "202502", "does not have 202502"),
        ("202502", "202008", "does not have 202008"),
        ("202513", None, "202513|unconverted"),
        ("20252", None, "is not a month"),
        ("2025-02", None, "does not match"),
    ],
)
def test_it_refuses_a_wrong_month(
    month: str,
    without: str | None,
    reason: str,
    march: Path,
    learnt: Path,
    kept: Path,
    engine: Path,
    tmp_path: Path,
) -> None:
    store = until("202503", march, tmp_path / "store")
    if without:
        (store / without).unlink()
    with pytest.raises(ValueError, match=reason):
        future.main(str(store), str(learnt / "model"), month, engine)
    assert not kept.exists() or not list(kept.iterdir())


# T3.32
def test_it_refuses_another_model(
    march: Path, learnt: Path, kept: Path, engine: Path, tmp_path: Path
) -> None:
    other = shutil.copytree(learnt / "model", tmp_path / "other")
    (other / "discount.json.gz").write_bytes(b"another")
    with pytest.raises(RuntimeError, match=r"discount\.json\.gz"):
        future.main(str(march), str(other), "202502", engine)
    assert not kept.exists()


# T3.32
def test_a_month_is_kept_whole_and_only_once(
    march: Path, learnt: Path, kept: Path, engine: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    ask = str(march), str(learnt / "model"), "202502", engine
    with monkeypatch.context() as patch:
        patch.setattr(future, "fingerprint", lambda _: pytest.fail("the light went out"))
        with pytest.raises(pytest.fail.Exception):
            future.main(*ask)
    assert not list(kept.glob("*.csv")), "half a month looks like a whole one"
    future.main(*ask)
    before = {path.name: path.read_bytes() for path in kept.iterdir()}
    assert set(before) == {"202502.csv", "202502.json"}
    with pytest.raises(ValueError, match="never changes"):
        future.main(*ask)
    assert {path.name: path.read_bytes() for path in kept.iterdir()} == before
