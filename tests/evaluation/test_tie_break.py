"""How the tenders that break the tie of the exam are read (D-101). It pays for nothing."""

import json
from collections.abc import Callable
from pathlib import Path

import pytest

from evaluation import exam, tie_break
from evaluation.exam import ExamError
from tests.client.imitation import Imitation
from tests.evaluation.test_opening import (
    HIDDEN,
    Open,
    _git,
    _seal,
    desk,
    openrouter,
    repository,
    start,
)
from tests.evaluation.test_run import OTHER, TENDER

__all__ = ["desk", "openrouter", "repository", "start"]
EVERY = {
    f"{way}/{tender}.{time}.json"
    for way, times in (("twice", (1, 2)), ("team", (1,)), ("reinforced", (1,)))
    for tender in (TENDER, OTHER)
    for time in times
}


@pytest.fixture
def again(
    start: Open,
    repository: Path,
    desk: Path,
    openrouter: Imitation,
    monkeypatch: pytest.MonkeyPatch,
) -> Open:
    """The exam is over, and two tenders are left to break its tie."""
    folder = repository / "evaluation"
    tenders = folder / "tenders.csv"
    tenders.write_text(tenders.read_text().replace(",test,", ",automatic,"))
    (folder / "practice.txt").write_text("1\n")
    (folder / "rehearsal").mkdir()
    (folder / "rehearsal/2.json").write_text("{}")
    seals = "".join(_seal(desk / f"exam/keys/{one}.json") for one in sorted((TENDER, OTHER)))
    (folder / "tie_break_keys.txt").write_text(seals)
    _git(repository, "add", ".")
    _git(repository, "commit", "-qm", "the exam")
    exam.OPENED.write_text(json.dumps({"commit": exam.git("rev-parse", "HEAD")}))
    monkeypatch.setattr(tie_break, "TENDERS", 2)
    for name in ("OPENED", "SEALS", "PRACTICE", "REHEARSAL"):
        moved = folder / getattr(tie_break, name).relative_to(tie_break.HERE)
        monkeypatch.setattr(tie_break, name, moved)

    def go(*more: str, work: str = "work", limit: float = 5) -> int:
        order = [str(desk / "exam/keys"), str(desk / "pdf"), str(desk / "stores")]
        order += ["--work", str(desk / work), "--limit", str(limit)]
        return tie_break.main([*order, "--address", openrouter.address, "--workers", "2", *more])

    return go


def _done(desk: Path) -> set[str]:
    runs = desk / "work/runs"
    return {path.relative_to(runs).as_posix() for path in runs.glob("*/*.json")}


# T5.25
def test_the_tie_break_is_read_whole_and_only_once(
    again: Open, desk: Path, openrouter: Imitation, capsys: pytest.CaptureFixture[str]
) -> None:
    of_the_exam = exam.OPENED.read_bytes()
    assert again() == 0
    assert "8 reports, 8 left" in capsys.readouterr().out
    assert (openrouter.questions, tie_break.OPENED.exists()) == ([], False)
    openrouter.plan = [{}, {}, 402]
    assert again("--open") == 1
    opened = tie_break.OPENED.read_bytes()
    assert again("--open") == 0
    assert _done(desk) == EVERY
    for name in EVERY:
        report = json.loads((desk / "work/runs" / name).read_text())
        assert (report["problem"], bool(report["report"]["requirements"])) == ("", True)
    assert HIDDEN not in json.dumps(openrouter.questions)
    paid = len(openrouter.questions)
    assert again("--open") == 0
    with pytest.raises(ExamError, match="already opened"):
        again("--open", work="another")
    assert len(openrouter.questions) == paid
    assert (tie_break.OPENED.read_bytes(), exam.OPENED.read_bytes()) == (opened, of_the_exam)


# T5.25
def test_what_is_not_an_agent_can_change_after_the_exam(again: Open, repository: Path) -> None:
    for name in ("docs/other.md", "evaluation/exam.py"):
        (repository / name).write_text("better")
    _git(repository, "commit", "-qam", "after the exam")
    assert again() == 0


def _a_better_agent(desk: Path, repository: Path) -> None:
    (repository / "src/agent.py").write_text("better")
    _git(repository, "commit", "-qam", "after the exam")


def _a_new_agent(desk: Path, repository: Path) -> None:
    (repository / "src/new.py").write_text("better")
    _git(repository, "add", ".")
    _git(repository, "commit", "-qm", "after the exam")


def _other_libraries(desk: Path, repository: Path) -> None:
    (repository / "uv.lock").write_text("newer")
    _git(repository, "commit", "-qam", "after the exam")


def _a_change_that_is_not_kept(desk: Path, repository: Path) -> None:
    (repository / "src/new.py").write_text("better")


def _a_tender_of_practice(desk: Path, repository: Path) -> None:
    (repository / "evaluation/practice.txt").write_text(f"1\n{TENDER}\n")


def _a_tender_of_the_rehearsal(desk: Path, repository: Path) -> None:
    (repository / f"evaluation/rehearsal/{TENDER}.json").write_text("{}")


def _a_tender_of_the_exam(desk: Path, repository: Path) -> None:
    path = repository / "evaluation/tenders.csv"
    path.write_text(path.read_text().replace(f"{TENDER},automatic", f"{TENDER},test"))


def _another_key(desk: Path, repository: Path) -> None:
    path = desk / f"exam/keys/{TENDER}.json"
    path.write_text(path.read_text() + " ")


def _half_of_the_keys(desk: Path, repository: Path) -> None:
    (desk / f"exam/keys/{TENDER}.json").unlink()
    seal = _seal(desk / f"exam/keys/{OTHER}.json")
    (repository / "evaluation/tie_break_keys.txt").write_text(seal)


def _keys_without_seals(desk: Path, repository: Path) -> None:
    (repository / "evaluation/tie_break_keys.txt").unlink()


def _another_document(desk: Path, repository: Path) -> None:
    (desk / f"pdf/{TENDER}/technical.pdf").write_bytes(b"%PDF another")


def _without_a_document(desk: Path, repository: Path) -> None:
    (desk / f"pdf/{TENDER}/administrative.pdf").unlink()


def _before_the_exam(desk: Path, repository: Path) -> None:
    exam.OPENED.unlink()


def _the_money_of_another(desk: Path, repository: Path) -> None:
    (desk / "work").mkdir()
    (desk / "work/ledger.jsonl").write_text("")


# T5.25
@pytest.mark.parametrize(
    "spoil",
    [
        _a_better_agent,
        _a_new_agent,
        _other_libraries,
        _a_change_that_is_not_kept,
        _a_tender_of_practice,
        _a_tender_of_the_rehearsal,
        _a_tender_of_the_exam,
        _another_key,
        _half_of_the_keys,
        _keys_without_seals,
        _another_document,
        _without_a_document,
        _before_the_exam,
        _the_money_of_another,
    ],
)
def test_if_something_is_wrong_the_tie_break_is_not_opened(
    spoil: Callable[[Path, Path], None],
    again: Open,
    desk: Path,
    repository: Path,
    openrouter: Imitation,
) -> None:
    spoil(desk, repository)
    with pytest.raises((ExamError, OSError)):
        again("--open")
    assert openrouter.questions == []
    assert not tie_break.OPENED.exists()
