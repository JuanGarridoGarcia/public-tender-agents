"""Reads the text of a PDF page by page.

The reader is provisional: step 2.4 chooses the final one and decides about scanned pages.

Usage: python -m tender_agents.pdf document.pdf
"""

import sys
from pathlib import Path

import pypdfium2


def read_pages(path: Path) -> list[str]:
    """The text of each page, in order. Page 1 is the first of the list."""
    with pypdfium2.PdfDocument(path) as document:
        return [page.get_textpage().get_text_range() for page in document]


if __name__ == "__main__":
    for number, text in enumerate(read_pages(Path(sys.argv[1])), 1):
        print(f"--- page {number}\n{text}")
