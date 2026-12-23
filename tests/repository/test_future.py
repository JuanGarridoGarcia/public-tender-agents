"""A forecast that was kept is never changed (D-047)."""

import json
import subprocess
from pathlib import Path

import pytest

from tender_agents.release import fingerprint
from tests.repository.files import ROOT

KEPT = "training/future"


def git(repo: Path, *command: str) -> str:
    return subprocess.run(
        ["git", "-c", "user.name=test", "-c", "user.email=test@example.com", *command],
        cwd=repo,
        check=True,
        capture_output=True,
        text=True,
    ).stdout


def changed(repo: Path, main: str = "origin/main") -> list[str]:
    """The months already in main that somebody has touched, now or in an earlier merge.

    New months can enter. What a branch did with its own ones before it was merged does not count.
    """
    how = ("--no-renames", "--diff-filter=a", "--name-only")
    now = git(repo, "diff", *how, main, "--", KEPT)
    before = git(repo, "log", "--first-parent", "-m", "--format=", *how, main, "--", KEPT)
    return sorted({*now.split(), *before.split()})


# T3.33
def test_what_was_kept_has_not_changed() -> None:
    assert not changed(ROOT), "a month that was kept is the proof of the test: put it back"


# T3.33
def test_each_month_has_its_fingerprint() -> None:
    names = {path.name for path in (ROOT / KEPT).glob("*")}
    months = {name.split(".")[0] for name in names}
    assert names == {f"{month}.{kind}" for month in months for kind in ("csv", "json")}
    for month in months:
        about = json.loads((ROOT / KEPT / f"{month}.json").read_text())
        assert about["month"] == month
        assert about["sha256"] == fingerprint(ROOT / KEPT / f"{month}.csv")


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    """A repository with a month in main, and a branch."""
    folder = tmp_path / KEPT
    folder.mkdir(parents=True)
    git(tmp_path, "init", "-q", "-b", "main")
    (folder / "202611.csv").write_text("tender,single\n1,0.5\n")
    git(tmp_path, "add", ".")
    git(tmp_path, "commit", "-qm", "November")
    git(tmp_path, "checkout", "-qb", "work")
    return tmp_path


# T3.33
@pytest.mark.parametrize("how", ["edited", "deleted", "renamed", "edited and committed"])
def test_a_touched_month_is_noticed(repo: Path, how: str) -> None:
    november = repo / KEPT / "202611.csv"
    assert not changed(repo, "main")
    if how == "deleted":
        november.unlink()
    elif how == "renamed":
        git(repo, "mv", f"{KEPT}/202611.csv", f"{KEPT}/202612.csv")
    else:
        november.write_text("tender,single\n1,0.9\n")
    if how == "edited and committed":
        git(repo, "commit", "-qam", "better")
    assert changed(repo, "main") == [f"{KEPT}/202611.csv"]


# T3.33
def test_a_change_that_was_merged_is_noticed_too(repo: Path) -> None:
    november = repo / KEPT / "202611.csv"
    old = november.read_text()
    for text in ("tender,single\n1,0.9\n", old):  # changed, and put back later
        november.write_text(text)
        git(repo, "commit", "-qam", "a change")
    git(repo, "checkout", "-q", "main")
    git(repo, "merge", "-q", "--ff-only", "work")
    assert changed(repo, "main") == [f"{KEPT}/202611.csv"]


# T3.33
def test_a_new_month_can_enter(repo: Path) -> None:
    december = repo / KEPT / "202612.csv"
    for text in ("draft\n", "tender,single\n2,0.4\n"):  # it can change until it is merged
        december.write_text(text)
        git(repo, "add", ".")
        git(repo, "commit", "-qm", "December")
        assert not changed(repo, "main")
    git(repo, "checkout", "-q", "main")
    git(repo, "merge", "-q", "--no-ff", "-m", "merge", "work")
    assert not changed(repo, "main")
