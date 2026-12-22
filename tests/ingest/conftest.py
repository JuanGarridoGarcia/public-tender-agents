"""Monthly files made with the real excerpt of `tests/fixtures/months`."""

import zipfile
from collections.abc import Callable
from pathlib import Path

import pytest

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
