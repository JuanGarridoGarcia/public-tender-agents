"""Cuts the excerpt of real monthly files that the tests use.

Usage: python tests/fixtures/months/make.py FOLDER_WITH_202609_AND_202610

The records are copied letter by letter, except for the contact persons, which are taken out.
"""

import re
import sys
import zipfile
from pathlib import Path

NAME = "licitacionesPerfilesContratanteCompleto3"
# Month, Atom file and the tenders taken from it. The reason of each one is in ../README.md.
TAKEN = [
    ("202609", f"{NAME}_20260901_201332.atom", ["20139733", "19994393"]),
    ("202609", f"{NAME}_20260923_211008_20.atom", ["20139733"]),
    ("202609", f"{NAME}.atom", ["20593407"]),
    ("202610", f"{NAME}_20261001_201704_4.atom", ["20593407"]),
]
ENTRY = re.compile(r"[ \t]*<entry>.*?</entry>\n?", re.DOTALL)
CONTACT = re.compile(r"[ \t]*<cac:Contact>.*?</cac:Contact>\n?", re.DOTALL)
GONE = re.compile(r"[ \t]*<at:deleted-entry\b.*?</at:deleted-entry>\n?", re.DOTALL)


def cut(page: str, tenders: list[str]) -> str:
    start = page[: page.index("<entry>")].rstrip(" \t")
    # One of the tenders taken off the platform is enough.
    gone = GONE.findall(start)
    start = GONE.sub("", start) + "".join(gone[:1])
    kept = [e for e in ENTRY.findall(page) if any(f"/{t}</id>" in e for t in tenders)]
    return start + CONTACT.sub("", "".join(kept)) + "</feed>\n"


def main(source: Path) -> None:
    here = Path(__file__).parent
    for month, name, tenders in TAKEN:
        with zipfile.ZipFile(source / f"{month}.zip") as z:
            page = z.read(name).decode()
        (here / month).mkdir(exist_ok=True)
        (here / month / name).write_text(cut(page, tenders))


if __name__ == "__main__":
    main(Path(sys.argv[1]))
