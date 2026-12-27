"""How the exam of the agents is opened (D-102). It pays for nothing."""

import base64
import csv
import json
import os
import shutil
import subprocess
import sys
from collections.abc import Callable
from dataclasses import replace
from hashlib import sha1, sha256
from pathlib import Path
from typing import Any

import pytest

from evaluation import exam, run
from evaluation.companies import made_by
from evaluation.exam import ExamError
from tests.client.imitation import Imitation
from tests.evaluation.test_run import (
    CASE,
    COMPANY,
    COMPARED,
    GOOD,
    OTHER,
    PRACTICE_ONE,
    TENDER,
    _pages_of,
    desk,
    openrouter,
)
from tests.repository.files import ROOT
from tests.team.agents import INSTRUCTIONS, SAID, TEXT

__all__ = ["desk", "openrouter"]
HIDDEN = "nobody can see this answer"
LEFT_OUT = {
    "tender": PRACTICE_ONE,
    "company": COMPANY,
    "missing": "experience",
    "why": HIDDEN,
    "source": "a record",
}
EVERY = {
    ("runs", way, tender, time)
    for way in ("twice", "team", "reinforced")
    for tender in (TENDER, OTHER)
    for time in (1, 2, 3)
} | {
    ("excluded", way, PRACTICE_ONE, time)
    for way, time in (("twice", 1), ("twice", 2), ("team", 1), ("reinforced", 1))
}
Open = Callable[..., int]


def _git(folder: Path, *order: str) -> None:
    who = {
        f"GIT_{one}_{part}": "a@b.c"
        for one in ("AUTHOR", "COMMITTER")
        for part in ("NAME", "EMAIL")
    }
    subprocess.run(
        ["git", *order], cwd=folder, check=True, capture_output=True, env=os.environ | who
    )


def _seal(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest() + "\n"


@pytest.fixture
def repository(desk: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """A small repository, with the seals of an exam of two tenders and one excluded company."""
    folder = desk / "repository"
    for name in (*exam.PROGRAMS, "docs/other.md", "evaluation/results/other.json"):
        path = folder / (name if "." in name else f"{name}/agent.py")
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(name)
    shutil.copytree(desk / "keys", desk / "exam/keys")
    for path in (desk / "exam/keys").iterdir():
        path.write_text(path.read_text() + "\n\n")
    shutil.copytree(desk / "pdf" / TENDER, desk / "exam/excluidas/pliegos" / PRACTICE_ONE)
    left_out = desk / "exam/excluidas/excluidas_test.json"
    left_out.write_text(json.dumps([LEFT_OUT]))
    with (folder / "evaluation/tenders.csv").open("w", newline="") as text:
        rows = csv.writer(text)
        rows.writerow(["tender", "group", "kind", "hash"])
        for tender in (OTHER, TENDER):
            for kind in ("administrative", "technical"):
                content = (desk / "pdf" / tender / f"{kind}.pdf").read_bytes()
                seal = base64.b64encode(sha1(content, usedforsecurity=False).digest()).decode()
                rows.writerow([tender, "test", kind, seal])
        rows.writerow(["1", "automatic", "technical", "-"])
    seals = "".join(_seal(desk / f"exam/keys/{one}.json") for one in sorted((TENDER, OTHER)))
    (folder / "evaluation/exam_keys.txt").write_text(seals)
    (folder / "evaluation/exam_excluded.txt").write_text(_seal(left_out))
    _git(folder, "init", "-q")
    _git(folder, "add", ".")
    _git(folder, "commit", "-qm", "one")
    monkeypatch.setattr(exam, "REPOSITORY", folder)
    for name in ("OPENED", "TENDERS", "SEALS", "EXCLUDED_SEAL"):
        moved = folder / "evaluation" / getattr(exam, name).relative_to(exam.HERE)
        monkeypatch.setattr(exam, name, moved)
    return folder


@pytest.fixture
def start(
    repository: Path, desk: Path, openrouter: Imitation, monkeypatch: pytest.MonkeyPatch
) -> Open:
    monkeypatch.setattr(exam, "pages_of", _pages_of)
    real = run.new_model
    monkeypatch.setattr(run, "new_model", lambda *of: replace(real(*of), wait=lambda _: None))
    says = {text: {TEXT: json.dumps(SAID[name])} for name, text in INSTRUCTIONS.items()}
    attend = openrouter.attend

    def answer(question: dict[str, Any], key: str) -> tuple[Any, dict[str, Any]]:
        action, usual = attend(question, key)
        if action != {}:
            return action, usual
        asked = question["messages"][0]["content"]
        if "similar" in asked and asked not in says:
            return COMPARED, usual
        return says.get(asked, GOOD), usual

    monkeypatch.setattr(openrouter, "attend", answer)

    def write_cases(_: Path, wanted: dict[str, list[str]], path: Path) -> list[str]:
        about = {name: value for name, value in CASE.items() if name != "contracts"}
        won = {TENDER: [COMPANY], OTHER: []} | {one: who for one, who in wanted.items() if who}
        cases = [
            about | {"tender": one, "companies": dict.fromkeys(won[one], CASE["contracts"])}
            for one in wanted
        ]
        path.write_text(json.dumps({"made by": made_by(), "cases": cases}))
        return []

    monkeypatch.setattr(exam, "write_cases", write_cases)

    def go(*more: str, work: str = "work", limit: float = 5) -> int:
        order = [str(desk / "exam"), str(desk / "pdf"), str(desk / "stores")]
        order += ["--work", str(desk / work), "--limit", str(limit)]
        return exam.main([*order, "--address", openrouter.address, "--workers", "2", *more])

    return go


def _done(desk: Path) -> set[tuple[str, str, str, int]]:
    return {
        (part, path.parent.name, path.stem.split(".")[0], int(path.stem.split(".")[1]))
        for part in ("runs", "excluded")
        for path in (desk / "work" / part).glob("*/*.json")
    }


# T5.24
def test_the_exam_is_read_whole_and_only_once(
    start: Open,
    desk: Path,
    repository: Path,
    openrouter: Imitation,
    capsys: pytest.CaptureFixture[str],
) -> None:
    assert start() == 0
    assert "22 reports, 22 left" in capsys.readouterr().out
    assert (openrouter.questions, exam.OPENED.exists()) == ([], False)
    assert start("--open") == 0
    assert _done(desk) == EVERY
    for part, way, tender, time in EVERY:
        done = json.loads((desk / f"work/{part}/{way}/{tender}.{time}.json").read_text())
        assert done["problem"] == ""
        assert done["report"]["requirements"]
        assert set(done["companies"]) == ({COMPANY} if tender != OTHER else set())
    asked = json.dumps(openrouter.questions)
    assert HIDDEN not in asked
    paid = len(openrouter.questions)
    # The same order has nothing else to read, and in another folder it cannot start again.
    assert start("--open") == 0
    with pytest.raises(ExamError, match="already opened"):
        start("--open", work="another")
    shutil.copytree(desk / "work", desk / "copy")
    (desk / "copy/exam_opened.json").write_text("{}")
    with pytest.raises(ExamError, match="already opened"):
        start("--open", work="copy")
    # Not even with the file of the repository deleted, while its folder is there.
    exam.OPENED.unlink()
    assert start("--open") == 0
    assert exam.OPENED.exists()
    assert len(openrouter.questions) == paid


# T5.24
def test_an_exam_that_was_cut_goes_on_with_what_is_missing(
    start: Open, desk: Path, repository: Path, openrouter: Imitation
) -> None:
    openrouter.plan = [{}, {}, {}, {}, 402]
    assert start("--open") == 1
    before = _done(desk)
    assert before < EVERY
    texts = {
        one: (desk / "work" / one[0] / one[1] / f"{one[2]}.{one[3]}.json").read_bytes()
        for one in before
    }
    opened = exam.OPENED.read_bytes()
    # With another program it cannot go on, and a document of the project is not the program.
    (repository / "docs/other.md").write_text("changed")
    agent = repository / "src/agent.py"
    agent.write_text("a better agent")
    asked = len(openrouter.questions)
    with pytest.raises(ExamError, match="another program"):
        start("--open")
    assert len(openrouter.questions) == asked
    agent.write_text("src")
    assert start("--open") == 0
    assert _done(desk) == EVERY
    assert exam.OPENED.read_bytes() == opened
    for one, text in texts.items():
        assert (desk / "work" / one[0] / one[1] / f"{one[2]}.{one[3]}.json").read_bytes() == text


def _another_key(desk: Path, repository: Path) -> None:
    path = desk / f"exam/keys/{TENDER}.json"
    path.write_text(path.read_text().replace("847.583", "847.584"))


def _without_a_key(desk: Path, repository: Path) -> None:
    (desk / f"exam/keys/{TENDER}.json").unlink()


def _a_key_with_another_number(desk: Path, repository: Path) -> None:
    path = desk / f"exam/keys/{max(TENDER, OTHER)}.json"
    path.rename(path.with_stem("29999999"))


def _another_company(desk: Path, repository: Path) -> None:
    path = desk / "exam/excluidas/excluidas_test.json"
    path.write_text(path.read_text().replace(COMPANY, "B00000009"))


def _another_document(desk: Path, repository: Path) -> None:
    (desk / f"pdf/{TENDER}/technical.pdf").write_bytes(b"%PDF another")


def _without_a_document(desk: Path, repository: Path) -> None:
    (desk / f"exam/excluidas/pliegos/{PRACTICE_ONE}/administrative.pdf").unlink()


def _a_change_that_is_not_kept(desk: Path, repository: Path) -> None:
    (repository / "src/agent.py").write_text("a last change")


def _a_new_file(desk: Path, repository: Path) -> None:
    (repository / "src/new.py").write_text("a last change")


def _the_money_of_another(desk: Path, repository: Path) -> None:
    (desk / "work").mkdir()
    (desk / "work/ledger.jsonl").write_text("")


# T5.24
@pytest.mark.parametrize(
    "spoil",
    [
        _another_key,
        _without_a_key,
        _a_key_with_another_number,
        _another_company,
        _another_document,
        _without_a_document,
        _a_change_that_is_not_kept,
        _a_new_file,
        _the_money_of_another,
    ],
)
def test_if_something_is_wrong_it_is_not_opened(
    spoil: Callable[[Path, Path], None],
    start: Open,
    desk: Path,
    repository: Path,
    openrouter: Imitation,
) -> None:
    spoil(desk, repository)
    with pytest.raises((ExamError, AssertionError, OSError)):
        start("--open")
    assert openrouter.questions == []
    assert not exam.OPENED.exists()


# T5.24
def test_every_program_that_makes_the_reports_is_in_the_fingerprint() -> None:
    code = "import sys, evaluation.exam; print(*sys.modules)"
    done = subprocess.run([sys.executable, "-c", code], cwd=ROOT, check=True, capture_output=True)
    names = done.stdout.decode().split()
    used = {name.replace(".", "/") + ".py" for name in names if name.startswith("evaluation.")}
    assert used == {name for name in exam.PROGRAMS if name.startswith("evaluation/")}


# T5.24
def test_the_readings_stay_out_of_the_repository(start: Open, repository: Path) -> None:
    with pytest.raises(SystemExit):
        start("--open", work="repository/data")
    assert not exam.OPENED.exists()
