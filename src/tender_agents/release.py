"""The version of the price model that the system uses, and no other (D-044).

The files of the model are too large for the repository. `price_model.json` says which ones are
the right ones, with the fingerprint of each one, what the model learnt from and its exam.
"""

import hashlib
import json
from pathlib import Path
from typing import Any

from tender_agents.engine import LIBRARY
from tender_agents.forecast import PriceModel

RECORD = Path(__file__).with_name("price_model.json")
LATEST = RECORD.with_name("price_model_latest.json")  # the one that learnt until today (D-046)
RECORDS = (RECORD, LATEST)
FILES = ("discount.json.gz", "single.cbm")  # all the ones that `PriceModel` reads


def fingerprint(path: Path) -> str:
    with path.open("rb") as file:
        return hashlib.file_digest(file, "sha256").hexdigest()


def released(folder: Path, library: Path = LIBRARY, record: Path = RECORD) -> PriceModel:
    """The price model of a folder, if its files are the ones of the record."""
    files: dict[str, Any] = json.loads(record.read_text())["files"]
    if set(files) != set(FILES):
        raise RuntimeError(f"{record.name} does not have the files of the price model")
    for name in FILES:
        path = folder / name
        if not path.is_file():
            raise RuntimeError(f"the price model has no file {name}")
        if fingerprint(path) != files[name]["sha256"]:
            raise RuntimeError(f"{name} is not the one of the version in {record.name}")
    return PriceModel(folder, library)
