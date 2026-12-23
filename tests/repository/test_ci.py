"""CI checks the same as `make check`, and none of its steps can fail in silence."""

import re
from typing import Any

import pytest
import yaml

from tests.repository.files import ROOT

WORKFLOWS = sorted((ROOT / ".github/workflows").glob("*.y*ml"))
LONGEST = 10  # minutes for each job


def load(path: Any) -> dict[Any, Any]:
    content: dict[Any, Any] = yaml.safe_load(path.read_text())
    return content


# T1.10
def test_ci_runs_everything_that_make_check_runs() -> None:
    line = re.search(r"^check: ([^#\n]*)", (ROOT / "Makefile").read_text(), flags=re.MULTILINE)
    assert line, "the Makefile has no `check`"
    ci = load(ROOT / ".github/workflows/ci.yml")
    commands = [step.get("run", "") for job in ci["jobs"].values() for step in job["steps"]]
    run = {target for command in commands for target in re.findall(r"\bmake ([\w-]+)", command)}
    assert set(line[1].split()) <= run, f"CI does not run {set(line[1].split()) - run}"
    # YAML reads the word `on` as true. Any filter would leave some pull requests out.
    assert ci[True]["pull_request"] is None, "some pull requests would not be checked"


# T1.10
@pytest.mark.parametrize("path", WORKFLOWS, ids=lambda path: path.stem)
def test_no_job_fails_in_silence_or_runs_for_ever(path: Any) -> None:
    for name, job in load(path)["jobs"].items():
        assert job.get("timeout-minutes", 360) <= LONGEST, f"{name} may run for too long"
        # GitHub takes a job that did not run as a job that passed.
        assert "if" not in job, f"{name} may not run"
        for part in (job, *job["steps"]):
            assert not part.get("continue-on-error"), f"{name} hides its failures"
            assert not re.search(r"\|\|\s*(true|:)", part.get("run", "")), f"{name} hides failures"
