"""What the checks of each commit refuse, tried with real commits in a copy of the repository."""

import os
import re
import secrets
import shutil
import subprocess
import sys
from collections.abc import Callable
from fnmatch import fnmatch
from pathlib import Path

import pytest

from tests.repository.files import ROOT, repository_files

# Python files that mypy does not check, each with its reason.
WITHOUT_TYPES = {
    "audit/*.py": "one-off analysis of phase F0, already published",
    "evaluation/sample_size.py": "one-off simulation of phase F0, already published",
}

Commit = Callable[[str, str], bool]


@pytest.fixture(scope="module")
def environment() -> dict[str, str]:
    """The environment of the commands: no trace of an outer git, and this virtual environment."""
    clean = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    settings = {
        "user.name": "Test",
        "user.email": "test@example.invalid",
        "commit.gpgsign": "false",
    }
    clean["GIT_CONFIG_COUNT"] = str(len(settings))
    for i, (key, value) in enumerate(settings.items()):
        clean |= {f"GIT_CONFIG_KEY_{i}": key, f"GIT_CONFIG_VALUE_{i}": value}
    # The copy uses the tools already installed instead of installing them again.
    return clean | {"UV_NO_SYNC": "1", "UV_PROJECT_ENVIRONMENT": sys.prefix}


@pytest.fixture(scope="module")
def copy(tmp_path_factory: pytest.TempPathFactory, environment: dict[str, str]) -> Path:
    """A copy of the repository as it is now, with its checks installed."""
    folder = tmp_path_factory.mktemp("repository")
    for name in repository_files():
        (folder / name).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / name, folder / name)
    for command in (
        ["git", "init", "--quiet", "--initial-branch", "work"],
        ["git", "add", "--all"],
        ["git", "commit", "--quiet", "--message", "start"],
        [sys.executable, "-m", "pre_commit", "install"],
    ):
        subprocess.run(command, cwd=folder, env=environment, check=True, capture_output=True)
    return folder


@pytest.fixture
def commit(copy: Path, environment: dict[str, str]) -> Commit:
    """Tries to commit one file and says whether it was accepted. The copy is left as it was."""

    def attempt(name: str, content: str) -> bool:
        def git(*arguments: str) -> subprocess.CompletedProcess[str]:
            return subprocess.run(
                ["git", *arguments], cwd=copy, env=environment, capture_output=True, text=True
            )

        (copy / name).write_text(content)
        git("add", "--force", name)
        result = git("commit", "--message", "attempt")
        print(result.stdout, result.stderr)  # pytest shows it when the test fails
        if result.returncode == 0:
            git("reset", "--quiet", "--hard", "HEAD~1")
        else:
            git("reset", "--quiet", "--hard")
        return result.returncode == 0

    return attempt


# T1.1
@pytest.mark.parametrize(
    ("name", "content"),
    [
        ("settings.txt", "OPENROUTER_API_KEY={}\n"),
        ("src/tender_agents/loose.py", 'VALUE = "{}"\n'),
        ("src/tender_agents/header.py", 'HEADERS = {{"Authorization": "Bearer {}"}}\n'),
    ],
    ids=["variable", "loose", "header"],
)
def test_a_key_cannot_be_committed(commit: Commit, name: str, content: str) -> None:
    made_up_key = "sk-or-v1-" + secrets.token_hex(32)
    assert commit(name, content.format("nothing")), "the same file without a key must enter"
    assert not commit(name, content.format(made_up_key))


# T1.1
def test_what_only_looks_like_a_key_can_be_committed(commit: Commit) -> None:
    fingerprints = (ROOT / "audit/results/files.csv").read_text()
    assert re.search(r"\b[0-9a-f]{64}\b", fingerprints)
    assert commit("fingerprints.csv", fingerprints)
    assert commit("example.md", "export OPENROUTER_API_KEY=sk-or-v1-your-key-here\n")


# T1.2
def test_careless_code_cannot_be_committed(commit: Commit) -> None:
    name = "src/tender_agents/attempt.py"
    assert commit(name, "DAYS: int = 1\n"), "correct code must enter"
    assert not commit(name, "DAYS: int   =   1\n"), "badly formatted code entered"
    assert not commit(name, 'DAYS: int = "one"\n'), "code with a type error entered"


# T1.2
def test_no_python_file_escapes_the_checks(copy: Path, environment: dict[str, str]) -> None:
    def run(*command: str) -> str:
        return subprocess.run(
            [sys.executable, "-m", *command],
            cwd=copy,
            env=environment,
            capture_output=True,
            text=True,
        ).stdout

    code = [name for name in repository_files() if name.endswith((".py", ".ipynb"))]
    seen = {
        str(Path(line).relative_to(copy))
        for line in run("ruff", "check", "--show-files").split("\n")
        if line
    }
    assert set(code) <= seen, f"ruff does not read {sorted(set(code) - seen)}"

    # A type error is added to every file: mypy has to find it in all of them.
    modules = [name for name in code if name.endswith(".py")]
    originals = {name: (copy / name).read_text() for name in modules}
    try:
        for name, text in originals.items():
            (copy / name).write_text(text + '\nplanted_error: int = "text"\n')
        found = {line.split(":")[0] for line in run("mypy").splitlines() if ": error:" in line}
    finally:
        for name, text in originals.items():
            (copy / name).write_text(text)
    escaped = [
        name
        for name in modules
        if name not in found and not any(fnmatch(name, pattern) for pattern in WITHOUT_TYPES)
    ]
    assert not escaped, (
        f"mypy does not check {escaped}: add them to `files` in pyproject.toml, or to "
        "WITHOUT_TYPES with a reason"
    )
