"""Monthly files made with the real excerpt of `tests/fixtures/months`."""

import zipfile
from collections.abc import Callable
from pathlib import Path

import pytest

MONTHS = Path(__file__).parents[1] / "fixtures" / "months"

type MakeMonth = Callable[..., Path]


@pytest.fixture
def make_month(tmp_path: Path) -> MakeMonth:
    """Writes the ZIP of a month as the platform does, with some texts changed if asked."""

    def make(month: str, changes: dict[str, str] | None = None, folder: str = "originals") -> Path:
        file = tmp_path / folder / f"{month}.zip"
        file.parent.mkdir(exist_ok=True)
        with zipfile.ZipFile(file, "w", zipfile.ZIP_DEFLATED) as z:
            for page in sorted((MONTHS / month).glob("*.atom")):
                text = page.read_text()
                for old, new in (changes or {}).items():
                    text = text.replace(old, new)
                z.writestr(page.name, text)
        return file

    return make
