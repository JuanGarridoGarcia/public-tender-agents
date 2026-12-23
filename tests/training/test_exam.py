"""The program that opened the exam of the price model (D-034, D-043). No test opens it.

The program runs with a few real records, and its results go to a folder of the test.
"""

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import numpy as np
import pytest

from tender_agents.prices import NOW
from tests.ingest.conftest import MONTHS, load_pages
from tests.training.conftest import small_trees
from training import exam
from training.model import Model
from training.rivals import EXAM, LEARN, RIVALS, TUNE, Guess, Table, errors, read


@pytest.fixture
def store(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> str:
    monkeypatch.setattr("tender_agents.store.check", lambda *_: ([], []))
    monkeypatch.setattr(exam, "RESULTS", tmp_path / "exam.json")
    folders = ("past", "prices", "exploration")
    pages = sorted(page for name in folders for page in MONTHS.glob(f"{name}/*/*"))
    return str(load_pages(pages, tmp_path / "store"))


# T3.21
def test_the_exam_is_opened_only_once(
    store: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    results, folder = exam.RESULTS, str(tmp_path / "model")
    with pytest.raises(ValueError, match="option"):
        exam.main(store, folder, "open")
    with small_trees(awards=1, trees=5):
        exam.main(store, folder)
        rehearsal = json.loads(capsys.readouterr().out)
        assert not results.exists(), "a rehearsal is not the exam"
        # The same months as the rehearsal, so that no test looks at the ones of the exam.
        monkeypatch.setattr(exam, "EXAM", TUNE)
        monkeypatch.setattr(exam, "AFTER", EXAM)
        exam.main(store, folder, "--open")
    first = results.read_bytes()
    assert json.loads(first) == rehearsal
    assert {path.name for path in Path(folder).iterdir()} == {"single.cbm", "discount.json.gz"}

    monkeypatch.setattr(exam, "read", lambda *_, **__: pytest.fail("it read the exam again"))
    with pytest.raises(ValueError, match="already opened"):
        exam.main(store, folder, "--open")
    assert results.read_bytes() == first


# T3.21
def test_the_real_exam_is_closed_for_ever() -> None:
    with pytest.raises(ValueError, match="already opened"):
        exam.main("no store", "no model", "--open")


# T3.22
def test_the_exam_only_learns_from_what_was_known(
    store: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    seen: dict[str, Any] = {}

    class Pupil:
        @classmethod
        def learn(cls, table: Table, until: datetime) -> "Pupil":
            seen.update(learn=table, until=until)
            return cls()

        def save(self, folder: Path) -> None:
            seen["saved"] = folder

    def measure(_: Pupil, learn: Table, ask: Table) -> tuple[dict[str, Guess], dict[str, Any]]:
        assert learn is seen["learn"]
        assert "saved" in seen, "the model has to be kept before its marks are known"
        seen["ask"] = ask
        wins, ties = ({"discount": x, "single": (1, 2)} for x in ((1, 2), (0, 1)))
        return {}, {
            "advantage": {"all": dict.fromkeys(RIVALS, wins), "IT": dict.fromkeys(RIVALS, ties)}
        }

    def note(*asked: Any, **more: Any) -> Table:
        calls.append(asked[1:])
        return read(*asked, **more)

    calls: list[tuple[datetime, ...]] = []
    monkeypatch.setattr(exam, "read", note)
    monkeypatch.setattr(exam, "Model", Pupil)
    monkeypatch.setattr(exam, "measure", measure)
    monkeypatch.setattr(exam, "without_doubtful", lambda *_: {})
    exam.main(store, str(tmp_path / "model"), "--open")
    # The twelve months, with the awards as they are known today.
    assert calls == [(LEARN, EXAM, EXAM), (EXAM, datetime(2026, 6, 1, tzinfo=UTC), NOW)]
    found = json.loads(exam.RESULTS.read_text())
    assert found["asked"] == 2, "the tenders without a winner are counted too"
    assert found["stays"] == {"discount": False, "single": True}, "it is decided in IT"
    assert seen["until"] == EXAM
    # Read by hand in the records. 14395403 was withdrawn in March 2025. The award of 17275270,
    # published in May 2025, was not known on 1 June.
    assert sorted(seen["learn"]["tender"]) == [
        6960404, 6960404, 7542539, 7542539, 8619205, 9297953, 9297953, 9297953, 12870425,
        13689318, 14133026, 14870356, 14870356, 15667375, 16051904, 16264501, 16559659, 16616258,
    ]  # fmt: skip
    # 18849016, of the same day, has no winner. The others are from June 2026 on.
    assert seen["ask"]["tender"].tolist() == [18812355]


# T3.22
def test_a_year_later_it_learns_in_the_same_way(learn: Table, trained: Model) -> None:
    """The high end of the range is corrected with the year before the first day asked."""

    def later(days: Any) -> Any:
        leap = [day.month == 2 and day.day == 29 for day in days.tolist()]
        dates = [
            day.replace(year=day.year + 1, day=28 if odd else day.day)
            for day, odd in zip(days.tolist(), leap, strict=True)
        ]
        return np.array(dates, dtype=days.dtype)

    moved = {name: later(learn[name]) for name in ("known_from", "day")}
    with small_trees():
        assert Model.learn(learn | moved, EXAM).move == trained.move
        assert Model.learn(learn | moved, TUNE).move != trained.move


# T3.23
@pytest.mark.parametrize(
    ("rule", "line", "stays"),
    [
        ((0.1, 0.5), (0.1, 0.5), True),
        ((0.1, 0.5), (0.0, 0.5), False),  # a tie is for the simple rival
        ((0.1, 0.5), (-0.1, 0.9), False),
        ((-0.1, 0.9), (0.1, 0.5), False),
        ((-0.5, -0.1), (-0.5, -0.1), False),
    ],
)
def test_the_model_stays_only_if_it_beats_both(
    rule: tuple[float, float], line: tuple[float, float], stays: bool
) -> None:
    wins = (1.0, 2.0)
    for answer, other in (("discount", "single"), ("single", "discount")):
        margins = {
            "rule of three": {answer: rule, other: wins},
            "linear regression": {answer: line, other: wins},
        }
        assert exam.verdict(margins) == {answer: stays, other: True}


# T3.23
def test_the_doubtful_zeros_are_left_out_only_of_the_discount(ask: Table) -> None:
    known = ~np.isnan(ask["discount"])
    doubtful = [i for i in range(len(known)) if ask["discount"][i] == 0 and ask["bids"][i] >= 5]
    assert doubtful
    assert any(ask["discount"][i] == 0 and ask["bids"][i] == 4 for i in range(len(known)))
    half = np.full(len(known), 0.1)
    guess = Guess(half, half * 0, half, half * 2)
    before = ask["discount"].copy()
    guesses = dict.fromkeys(("rule of three", "linear regression", "model"), guess)
    found = exam.without_doubtful(ask, guesses)
    assert found["left out"] == len(doubtful)
    sure = np.delete(errors(ask, guess)["discount"], doubtful)
    assert found["error"]["all"]["model"] == pytest.approx(np.nanmean(sure))
    computing = np.delete(ask["it"] == 1, doubtful)
    assert found["error"]["IT"]["model"] == pytest.approx(np.nanmean(sure[computing]))
    assert np.array_equal(ask["discount"], before, equal_nan=True), "it changed the answers"
