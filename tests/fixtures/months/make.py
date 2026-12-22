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
    # One tender with each strange value, and two that only look strange (T2.8).
    ("202603", f"{NAME}_20260302_190552.atom", ["18848840"]),
    ("202603", f"{NAME}_20260318_190616_4.atom", ["18670405"]),
    ("202607", f"{NAME}_20260703_204842_4.atom", ["19058758"]),
    ("202610", f"{NAME}_20261008_204637_13.atom", ["20050284"]),
    ("202610", f"{NAME}_20261016_201839_4.atom", ["19763494"]),
    ("202610", f"{NAME}_20261026_201951_1.atom", ["20779925"]),
    ("202611", f"{NAME}_20261104_201815_2.atom", ["20836596"]),
    ("202611", f"{NAME}_20261104_201815_6.atom", ["20827688"]),
    ("202611", f"{NAME}_20261109_201600_2.atom", ["18570993"]),
    ("202611", f"{NAME}_20261110_201855_1.atom", ["20877030"]),
    ("202611", f"{NAME}_20261110_201855_2.atom", ["20877184"]),
    ("202611", f"{NAME}_20261110_201855_4.atom", ["20877496"]),
    ("202611", f"{NAME}_20261112_201831_5.atom", ["20897341"]),
    ("202611", f"{NAME}_20261117_203011_3.atom", ["20934721"]),
    ("202611", f"{NAME}_20261127_201859_3.atom", ["20611690"]),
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
