"""Reads every saved document with two programs and compares them, page by page (step 2.4).

The second reader is `pdftotext`, of Poppler. The documents are not published, so this is not a
test of CI: it is run after each download, and its totals, without the tenders of the exam, are
kept in `audit/results/documents.json`.

Usage: python -m audit.documents FOLDER [--workers 4]
"""

import argparse
import json
import re
import subprocess
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from tender_agents.pdf import DocumentError, read_document

WORD = re.compile(r"\w+")
FIGURE = re.compile(r"\d+")


def second_reader(path: Path) -> list[str]:
    text = subprocess.run(  # noqa: S603
        ["pdftotext", "-enc", "UTF-8", str(path), "-"],  # noqa: S607
        capture_output=True,
        check=True,
    ).stdout.decode()
    return text.split("\f")[:-1]


def count(path: Path) -> dict[str, object]:
    name = f"{path.parent.name}/{path.stem}"
    try:
        pages = read_document(path)
    except DocumentError as error:
        return {"document": name, "error": str(error)}
    others = second_reader(path)
    lost: dict[int, int] = {}
    figures = words = 0
    for page, other in zip(pages, others, strict=True):
        ours = Counter(WORD.findall(page.text.lower()))
        theirs = Counter(WORD.findall(other.lower()))
        words += theirs.total()
        if missing := (theirs - ours).total():
            lost[page.number] = missing
        figures += (Counter(FIGURE.findall(other)) - Counter(FIGURE.findall(page.text))).total()
    return {
        "document": name,
        "pages": len(pages),
        "unread": [page.number for page in pages if page.unread or page.recognised],
        "with_pictures": [page.number for page in pages if page.pictures],
        "words": words,
        "words_only_in_second": sum(lost.values()),
        "figures_only_in_second": figures,
        "worst_page": max(lost, key=lambda number: lost[number], default=None),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("folder", type=Path)
    parser.add_argument("--workers", type=int, default=4)
    options = parser.parse_args()
    files = sorted(options.folder.glob("*/*.pdf"))
    with ProcessPoolExecutor(options.workers) as pool:
        print(json.dumps(list(pool.map(count, files)), indent=1))
