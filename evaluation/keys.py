"""The answer keys of the tenders: reads them, and finds the mistakes that a program can find.

The rules are in docs/labelling_guide.md. A key is a file, evaluation/keys/<tender>.json, with four
lists: requirements, risks, price and documents. Each line says what the document asks for, the data
that change who meets it, and where it is: document, page and a sentence copied from it.

A program cannot say if a line is missing. It can say that a sentence is not on its page, or that a
datum is not in the sentences.

The PDF files are not in the repository, so GitHub cannot check the sentences. This program does it,
and writes in checked.json the fingerprint of each key without problems. If a key changes later, its
fingerprint does not match and a test fails until the program is run again.

Usage: python -m evaluation.keys FOLDER [tender ...], with the PDF files in FOLDER/<tender>/
"""

import hashlib
import json
import sys
from pathlib import Path
from typing import Any

from tender_agents.pdf import read_pages
from tender_agents.quotes import is_on_page, pieces

KEYS = Path(__file__).parent / "keys"
CHECKED = Path(__file__).parent / "checked.json"
# The development tenders were downloaded for the audit, with the short Spanish names.
DOCUMENTS = {
    "administrative": ("administrative.pdf", "pcap.pdf"),
    "technical": ("technical.pdf", "ppt.pdf"),
}
KINDS = {
    "requirements": {
        "economic solvency",
        "technical solvency",
        "team",
        "certificate",
        "authorisation",
        "registration",
        "guarantee",
    },
    "risks": {"penalty", "termination", "duty", "deadline", "contradiction"},
    "price": {"price"},
    "documents": {"document"},
}
# Besides these, a line can have a lot, a condition and a note.
FIELDS = {"kind", "what", "data", "where"}
EXTRA = {"lot", "condition", "note", "calculated"}
# A contradiction also says how much it matters. Only the serious ones have a mark (D-058).
LEVELS = {"serious", "minor"}
PLACE = {"document", "page", "quote"}
WITH_DATA = {"economic solvency", "guarantee", "penalty", "deadline", "price", "document"}
# The data of these lists are copied from the document, word by word. The others are in English.
COPIED = {"requirements", "risks"}

type Line = dict[str, Any]
type Pages = dict[str, list[str]]  # the text of each page of each document


def read_key(path: Path) -> dict[str, Any]:
    key: dict[str, Any] = json.loads(path.read_text(encoding="utf-8"))
    return key


def fingerprint(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def pages_of(folder: Path) -> Pages:
    pages = {}
    for name, files in DOCUMENTS.items():
        found = [folder / file for file in files if (folder / file).exists()]
        if len(found) != 1:
            raise FileNotFoundError(f"{folder}: it needs one of {files}, and it has {len(found)}")
        pages[name] = read_pages(found[0])
    return pages


def problems(key: dict[str, Any], pages: Pages) -> list[str]:
    """What is wrong in a key, in words. An empty list is a key without visible mistakes."""
    if key.keys() != {"tender", *KINDS}:
        return [f"it has to have exactly: tender, {', '.join(KINDS)}"]
    found = []
    for part in KINDS:
        for number, line in enumerate(key[part], 1):
            wrong = level_problems(line) + line_problems(_without_level(line), part, pages)
            found += [f"{part} {number}: {one}" for one in wrong]
        names = [(line.get("what"), line.get("lot")) for line in key[part]]
        found += [f"{part}: {name[0]!r} is twice" for name in set(names) if names.count(name) > 1]
    return found


def _without_level(line: Line) -> Line:
    return {field: value for field, value in line.items() if field != "level"}


def level_problems(line: Line) -> list[str]:
    """Only the keys have a level. A reader or an agent does not give it."""
    if line.get("kind") == "contradiction":
        good = line.get("level") in LEVELS
        return [] if good else [f"a contradiction needs its level: {sorted(LEVELS)}"]
    return ["only a contradiction has a level"] if "level" in line else []


def line_problems(line: Line, part: str, pages: Pages) -> list[str]:
    """What is wrong in one line."""
    if not FIELDS <= line.keys() <= FIELDS | EXTRA:
        return [f"it needs {sorted(FIELDS)} and can have {sorted(EXTRA)}"]
    if any(place.keys() != PLACE or type(place["page"]) is not int for place in line["where"]):
        return [f"each place needs {sorted(PLACE)}, and the page is a number"]
    found = []
    if not all(str(value).strip() for value in [line["what"], *line["data"].values()]):
        found.append("it has something empty")
    if not line["data"] and line["kind"] in WITH_DATA:
        found.append("it needs its data")
    if line["kind"] not in KINDS[part]:
        found.append(f"{line['kind']!r} is not a kind of this list")
    if not line["where"]:
        found.append("it does not say where it is")
    for place in line["where"]:
        text = pages.get(place["document"], [])
        name = f"{place['document']} document, page {place['page']}"
        if not 1 <= place["page"] <= len(text):
            found.append(f"there is no {name}")
        elif not is_on_page(place["quote"], text[place["page"] - 1]):
            found.append(f"the sentence is not in the {name}: {place['quote']!r}")
    # A datum that was calculated is not in the document. The line says so, and how.
    quoted = {piece for place in line["where"] for piece in pieces(place["quote"])}
    for datum, value in line["data"].items():
        if datum in line.get("calculated", {}):
            continue
        for piece in pieces(str(value)):
            if (part in COPIED or piece[0].isdigit()) and piece not in quoted:
                found.append(f"the {piece} of {datum!r} is not in the sentences")
    return found


def main(folder: Path, tenders: list[str]) -> int:
    wrong = 0
    checked = json.loads(CHECKED.read_text()) if CHECKED.exists() else {}
    for path in sorted(KEYS.glob("*.json")):
        if tenders and path.stem not in tenders:
            continue
        key = read_key(path)
        found = problems(key, pages_of(folder / path.stem))
        if key.get("tender") != path.stem:
            found.append("the tender is not the one of the name of the file")
        wrong += len(found)
        checked.pop(path.stem, None)
        if not found:
            checked[path.stem] = fingerprint(path)
        lines = ", ".join(f"{len(key.get(part, []))} {part}" for part in KINDS)
        print(f"{path.stem}: {lines}, {len(found)} problems")
        for one in found:
            print(f"  {one}")
    CHECKED.write_text(json.dumps(checked, indent=1, sort_keys=True) + "\n")
    return wrong


if __name__ == "__main__":
    sys.exit(bool(main(Path(sys.argv[1]), sys.argv[2:])))
