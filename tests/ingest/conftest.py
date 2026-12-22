"""Monthly files made with the real excerpt of `tests/fixtures/months`."""

import zipfile
from collections.abc import Callable, Iterable, Iterator
from datetime import UTC, datetime
from pathlib import Path

import pytest

from tender_agents.store import load_month

MONTHS = Path(__file__).parents[1] / "fixtures" / "months"

type MakeMonth = Callable[..., Path]


def write_zip(file: Path, month: str = "*", changes: dict[str, str] | None = None) -> Path:
    """Writes a monthly file as the platform does, with some texts changed if asked.

    It has the records of one month, or all of them with "*".
    """
    file.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(file, "w", zipfile.ZIP_DEFLATED) as z:
        for page in sorted(MONTHS.glob(f"{month}/*.atom")):
            text = page.read_text()
            for old, new in (changes or {}).items():
                text = text.replace(old, new)
            z.writestr(page.name, text)
    return file


@pytest.fixture
def make_month(tmp_path: Path) -> MakeMonth:
    def make(month: str, changes: dict[str, str] | None = None, folder: str = "originals") -> Path:
        return write_zip(tmp_path / folder / f"{month}.zip", month, changes)

    return make


def arrival(page: Path) -> datetime:
    """When a file was made. It is the only clock that counts (D-025)."""
    text = page.read_text()
    written = text[text.index("<updated>") + 9 : text.index("</updated>")]
    return datetime.fromisoformat(written).astimezone(UTC)


def load_pages(pages: Iterable[Path], store: Path, months: list[str] | None = None) -> Path:
    """Loads pages in a store, one month after another."""
    pages = list(pages)
    for month in months or sorted({page.parent.name for page in pages}):
        file = store.with_name("originals") / f"{month}.zip"
        file.parent.mkdir(exist_ok=True)
        with zipfile.ZipFile(file, "w") as z:
            for page in pages:
                if page.parent.name == month:
                    z.write(page, page.name)
        load_month(file, store)
    return store


@pytest.fixture(scope="module")
def tiny_months() -> Iterator[None]:
    """These months have one or two tenders, so comparing them says nothing (T2.7 does it)."""
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr("tender_agents.store.check", lambda *_: ([], []))
        yield
