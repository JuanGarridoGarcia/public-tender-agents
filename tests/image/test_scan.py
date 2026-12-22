"""A serious vulnerability with a fix stops a pull request, tried with a real one."""

import os
import subprocess
from collections.abc import Iterator
from pathlib import Path

import pytest

from tests.repository.files import ROOT

# PyYAML 5.3 can be made to run any program. It was published in 2020 and fixed in 5.4.
FAULTS = ("CVE-2020-1747", "CVE-2020-14343")
LOCK = """version = 1
requires-python = ">=3.12"

[[package]]
name = "pyyaml"
version = "5.3"
source = { registry = "https://pypi.org/simple" }

[[package]]
name = "made-up"
version = "0"
source = { virtual = "." }

[package.dev-dependencies]
dev = [{ name = "pyyaml" }]
"""


def exceptions(expires: str) -> str:
    entries = "".join(
        f"  - id: {fault}\n    statement: made up by a test\n    expired_at: {expires}\n"
        for fault in FAULTS
    )
    return f"vulnerabilities:\n{entries}"


@pytest.fixture(scope="module")
def empty_image(tmp_path_factory: pytest.TempPathFactory) -> Iterator[str]:
    """An image with nothing to find, so that only the packages count here."""
    folder = tmp_path_factory.mktemp("empty")
    (folder / "Dockerfile").write_text("FROM scratch\nCOPY Dockerfile /\n")
    image = "tender-agents:empty"
    build = ["docker", "build", "--quiet", "--tag", image, str(folder)]
    subprocess.run(build, check=True, capture_output=True)
    yield image
    subprocess.run(["docker", "image", "rm", "--force", image], check=True, capture_output=True)


# T1.12
@pytest.mark.image
@pytest.mark.parametrize(
    ("ignored", "stopped"),
    [
        ("vulnerabilities: []\n", True),
        (exceptions("2999-01-01"), False),
        (exceptions("2021-01-01"), True),
    ],
    ids=["no exception", "exception", "expired exception"],
)
def test_a_serious_fault_with_a_fix_stops_the_change(
    empty_image: str, tmp_path: Path, ignored: str, stopped: bool
) -> None:
    (tmp_path / "uv.lock").write_text(LOCK)
    (tmp_path / ".trivyignore.yaml").write_text(ignored)
    result = subprocess.run(
        ["sh", str(ROOT / "ci/scan.sh"), empty_image],
        cwd=tmp_path,
        env=dict(os.environ),
        capture_output=True,
        text=True,
    )
    print(result.stdout, result.stderr)
    assert (result.returncode != 0) == stopped
    # A scan that breaks for another reason must not look like a fault that was found.
    assert (FAULTS[0] in result.stdout) == stopped
