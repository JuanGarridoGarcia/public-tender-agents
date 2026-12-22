"""The two minimums of coverage stop a change, tried with `make coverage` on a small project."""

import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest
from ci import branches

from tests.repository.files import ROOT

# Made-up code. Many plain lines and few branches: the case where a mixed percentage misleads.
PLAIN = "".join(f"    total += {n}\n" for n in range(120))
CHOICES = "".join(f"    if positive:\n        total += {n}\n" for n in range(10))
CODE = f"def count(positive: bool) -> int:\n    total = 0\n{PLAIN}{CHOICES}    return total\n"
UNUSED = "\n\ndef unused() -> int:\n" + PLAIN.replace("+=", "=") + "    return total\n"


@pytest.fixture
def project(tmp_path: Path) -> Path:
    """A repository with the settings of this one and almost no code."""
    for name in ("Makefile", "pyproject.toml", "uv.lock", "ci/__init__.py", "ci/branches.py"):
        (tmp_path / name).parent.mkdir(exist_ok=True)
        shutil.copyfile(ROOT / name, tmp_path / name)
    (tmp_path / "src/tender_agents").mkdir(parents=True)
    (tmp_path / "src/tender_agents/__init__.py").touch()
    for command in (
        ["init", "--quiet"],
        ["add", "--all"],
        ["-c", "user.name=Test", "-c", "user.email=test@example.invalid", "-c",
         "commit.gpgsign=false", "commit", "--quiet", "--message", "start"],
        ["update-ref", "refs/remotes/origin/main", "HEAD"],
    ):  # fmt: skip
        subprocess.run(["git", *command], cwd=tmp_path, env=environment(tmp_path), check=True)
    return tmp_path


def environment(project: Path) -> dict[str, str]:
    outer = ("GIT_", "COV_", "COVERAGE_", "MAKE", "MFLAGS")
    clean = {k: v for k, v in os.environ.items() if not k.startswith(outer)}
    return clean | {
        "UV_NO_SYNC": "1",
        "UV_PROJECT_ENVIRONMENT": sys.prefix,
        "PYTHONPATH": str(project / "src"),
    }


# T1.11
@pytest.mark.parametrize(
    ("code", "calls", "branches_pass", "all_pass"),
    [
        (CODE, "count(True), count(False)", True, True),
        (CODE, "count(True)", False, False),
        (CODE + UNUSED, "count(True), count(False)", True, False),
    ],
    ids=["everything tried", "half of the branches", "new lines not tried"],
)
def test_each_minimum_stops_a_change(
    project: Path, code: str, calls: str, branches_pass: bool, all_pass: bool
) -> None:
    (project / "src/tender_agents/made_up.py").write_text(code)
    subprocess.run(["git", "add", "--all"], cwd=project, env=environment(project), check=True)
    script = project / "calls.py"
    script.write_text(f"from tender_agents.made_up import count\n\n{calls}\n")
    for part in ("unit", "image"):
        subprocess.run(
            [sys.executable, "-m", "coverage", "run", f"--data-file=.coverage.{part}", str(script)],
            cwd=project,
            env=environment(project),
            check=True,
        )
    result = subprocess.run(
        ["make", "coverage"], cwd=project, env=environment(project), capture_output=True, text=True
    )
    print(result.stdout, result.stderr)
    assert (result.returncode == 0) == all_pass
    # Which of the two minimums stopped it.
    assert (branches.main(str(project / "coverage.json"), "85") == 0) == branches_pass
