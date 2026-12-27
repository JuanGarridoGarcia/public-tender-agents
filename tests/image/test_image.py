"""The image, tried as AWS Lambda runs it. `make test-image` builds it first."""

import hashlib
import io
import json
import os
import re
import shlex
import shutil
import subprocess
import tarfile
import time
import tomllib
import urllib.error
import urllib.request
from collections.abc import Callable, Iterator
from pathlib import Path
from typing import IO, cast

import pytest

from tender_agents.lambda_handler import handler
from tender_agents.pdf import read_pages
from tender_agents.settings import read_settings
from tests.documents.pages import make
from tests.repository.files import ROOT, repository_files

IMAGE = os.environ.get("IMAGE", "tender-agents:local")
ANNOUNCEMENT = ROOT / "tests/fixtures/BOE-B-2026-41491.pdf"
# What Lambda allows: nothing written outside /tmp and a user without privileges.
AS_LAMBDA = ["--rm", "--read-only", "--tmpfs", "/tmp", "--user", "993:990", "--memory", "512m"]  # noqa: S108
# The official emulator of Lambda, by version and fingerprint.
EMULATOR = (
    "https://github.com/aws/aws-lambda-runtime-interface-emulator/releases/download/"
    "v1.38/aws-lambda-rie"
)
EMULATOR_SHA256 = "5ccd1df155e92aa3eb055e60fba492afdebf424626a7983b13a39aa5c2b71616"
# A higher limit needs its reason in docs/decisions.md. This one is for CatBoost (D-040).
LARGEST = 400_000_000


def docker(*arguments: str) -> str:
    result = subprocess.run(["docker", *arguments], capture_output=True, text=True)
    assert result.returncode == 0, result.stderr
    return result.stdout


def printed_in_the_image(path: Path) -> str:
    return docker(
        "run", *AS_LAMBDA, "--network", "none", "--volume", f"{path}:/document.pdf:ro",
        "--entrypoint", "python", IMAGE, "-m", "tender_agents.pdf", "/document.pdf",
    )  # fmt: skip


def pages_in_the_image(path: Path) -> list[str]:
    return re.split(r"^--- page \d+\b.*\n", printed_in_the_image(path), flags=re.MULTILINE)[1:]


def assert_facts(pages: list[str]) -> None:
    """Each fact of the announcement is on its page, and only there."""
    pages = [" ".join(page.split()) for page in pages]
    assert len(pages) == 3
    facts = {
        "the reference": ("030/26-AF", 1),
        "the deadline": ("13 de enero de 2027", 2),
        "the day it was sent": ("Fecha de envío del anuncio: 11 de diciembre de 2026", 3),
    }
    for fact, (text, page) in facts.items():
        assert [n for n, words in enumerate(pages, 1) if text in words] == [page], fact


# T1.5
@pytest.mark.parametrize(
    "read",
    [read_pages, pytest.param(pages_in_the_image, marks=pytest.mark.image)],
    ids=["here", "image"],
)
def test_a_real_document_is_read_page_by_page(read: Callable[[Path], list[str]]) -> None:
    assert_facts(read(ANNOUNCEMENT))


# T4.8
@pytest.mark.image
def test_photos_of_paper_are_read_inside_the_image(tmp_path: Path) -> None:
    photos = make("photo", tmp_path)
    assert_facts(pages_in_the_image(photos))
    marks = re.findall(r"^--- page (\d+) (.*)$", printed_in_the_image(photos), flags=re.MULTILINE)
    assert marks == [("1", "RECOGNISED"), ("2", "RECOGNISED"), ("3", "RECOGNISED")]


@pytest.fixture(scope="module")
def emulator() -> Path:
    """The emulator, downloaded once per machine and checked every time."""
    path = Path.home() / ".cache/tender-agents" / EMULATOR_SHA256 / "aws-lambda-rie"
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        with urllib.request.urlopen(EMULATOR, timeout=60) as answer:
            path.write_bytes(answer.read())
        path.chmod(0o755)
    assert hashlib.sha256(path.read_bytes()).hexdigest() == EMULATOR_SHA256
    return path


@pytest.fixture
def lambda_url(emulator: Path) -> Iterator[str]:
    """The address of the image running as Lambda runs it."""
    settings = json.loads(docker("image", "inspect", IMAGE))[0]["Config"]
    command = [*settings["Entrypoint"], *settings["Cmd"]]
    container = docker(
        "run", "--detach", *AS_LAMBDA, "--volume", f"{emulator}:/emulator:ro",
        "--publish", "127.0.0.1::8080", "--entrypoint", "/emulator", IMAGE, *command,
    ).strip()  # fmt: skip
    try:
        port = docker("port", container, "8080").strip().rsplit(":", 1)[1]
        yield f"http://127.0.0.1:{port}/2015-03-31/functions/function/invocations"
    finally:
        docker("rm", "--force", container)


def ask(url: str) -> object:
    direct = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    for _ in range(50):
        try:
            with direct.open(url, data=b"{}", timeout=20) as answer:
                return json.load(answer)
        except urllib.error.HTTPError:
            raise  # it answered, with an error
        except (urllib.error.URLError, ConnectionError):
            time.sleep(0.2)  # the emulator is still starting
    raise AssertionError("the image did not answer in 10 seconds")


# T1.6
@pytest.mark.image
def test_the_image_answers_as_in_lambda(lambda_url: str) -> None:
    expected = handler({}, None)
    assert ask(lambda_url) == expected
    # Lambda uses the same container again, so a second request has to work too.
    assert ask(lambda_url) == expected


def is_tar(content: bytes) -> bool:
    return tarfile.is_tarfile(io.BytesIO(content))


def files_with(image: str, text: bytes) -> list[str]:
    """The files that contain a text in any layer of an image, also those deleted later."""
    saved = subprocess.run(["docker", "save", image], check=True, capture_output=True).stdout
    found = []
    with tarfile.open(fileobj=io.BytesIO(saved)) as package:
        for part in filter(tarfile.TarInfo.isfile, package):
            content = cast(IO[bytes], package.extractfile(part)).read()
            if text in content:  # the settings and the history of the image
                found.append(part.name)
            if not is_tar(content):
                continue
            with tarfile.open(fileobj=io.BytesIO(content)) as layer:
                found += [
                    file.name
                    for file in filter(tarfile.TarInfo.isfile, layer)
                    if text in cast(IO[bytes], layer.extractfile(file)).read()
                ]
    return found


# T1.16
@pytest.mark.image
def test_the_configuration_of_the_model_travels_in_the_image() -> None:
    code = "from tender_agents.settings import read_settings; print(read_settings())"
    command = ["run", "--rm", "--network", "none", "--entrypoint", "python", IMAGE, "-c", code]
    assert docker(*command).strip() == str(read_settings())


# T1.7
@pytest.mark.image
def test_no_forgotten_secret_enters_the_image(tmp_path: Path) -> None:
    planted = "planted-by-the-test-" + os.urandom(8).hex()
    for name in repository_files():
        (tmp_path / name).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / name, tmp_path / name)
    for folder in ("", "src", "src/tender_agents"):
        for name in (".env", ".env.local", "key.pem", "credentials.json", "tenders.csv"):
            (tmp_path / folder / name).write_text(planted)
    image = "tender-agents:planted"
    flags = shlex.split(os.environ.get("DOCKER_BUILD_FLAGS", ""))
    docker("build", "--quiet", *flags, "--tag", image, str(tmp_path))
    try:
        assert files_with(image, b"Reads the text of a PDF page by page"), "nothing was searched"
        assert files_with(image, planted.encode()) == []
    finally:
        docker("image", "rm", "--force", image)


# T1.8
@pytest.mark.image
def test_the_image_carries_only_what_it_needs() -> None:
    project = tomllib.loads((ROOT / "pyproject.toml").read_text())
    tools, asked = (
        {re.split(r"[<>=~!\[; ]", one)[0].lower() for group in groups for one in group}
        for groups in (project["dependency-groups"].values(), [project["project"]["dependencies"]])
    )
    # A library of the system can bring one that is also a tool, as LangGraph does with PyYAML.
    assert not tools & asked, "the system itself asks for a development tool"
    order = "uv export --frozen --no-default-groups --no-hashes --no-annotate --no-header"
    result = subprocess.run(
        [*order.split(), "--no-emit-project"], cwd=ROOT, capture_output=True, text=True, check=True
    )
    needed = {re.split(r"[=; ]", line)[0] for line in result.stdout.splitlines()}
    listing = "import importlib.metadata as m; print(*(d.name for d in m.distributions()))"
    found = docker("run", "--rm", "--entrypoint", "python", IMAGE, "-c", listing).split()
    installed = {re.sub(r"[-_.]+", "-", name).lower() for name in found}
    assert "tender-agents" in installed
    extra = installed - needed - {"tender-agents"}
    assert not extra, f"nothing of the system needs {extra}: take it out of the image"

    layers = docker("history", "--human=false", "--format", "{{.Size}}", IMAGE).split()
    size = sum(map(int, layers))
    assert size <= LARGEST, f"the image takes {size / 1e6:.0f} MB, the limit is {LARGEST / 1e6:.0f}"


# T5.6
@pytest.mark.image
def test_the_tools_work_in_the_image_without_mcp() -> None:
    code = """
import importlib.util
from pathlib import Path
from tender_agents.pdf import read_pages
from tender_agents.record import Record
from tender_agents.tools import search
print(importlib.util.find_spec("mcp"), Record.__name__)
print(search({"administrative": read_pages(Path("/document.pdf"))}, "ofertas"))
"""
    said = docker(
        "run", *AS_LAMBDA, "--network", "none", "--volume", f"{ANNOUNCEMENT}:/document.pdf:ro",
        "--entrypoint", "python", IMAGE, "-c", code,
    )  # fmt: skip
    library, found = said.splitlines()
    assert library == "None Record"
    assert "administrative" in found
