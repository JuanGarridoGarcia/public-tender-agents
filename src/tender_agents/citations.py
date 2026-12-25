"""Puts each sentence of a report on the page where it really is.

The number printed on a sheet is often not the number of the page in the file, and the agent
sometimes writes the printed one (E-043). Finding a sentence is work for a program: it is exact, and
it costs nothing. Only the number of the page changes, and every change is told.
"""

from dataclasses import replace
from typing import Any

from tender_agents.quotes import is_on_page
from tender_agents.report import Documents, Report

type Moved = list[dict[str, Any]]


def on_their_pages(report: Report, documents: Documents) -> tuple[Report, Moved]:
    """The report with its pages checked, and what was moved.

    A sentence that is on several pages, or on none, stays as the agent wrote it: choosing one of
    them would be a guess, and a sentence that nobody wrote has to be seen as wrong.
    """
    moved: Moved = []

    def check(place: dict[str, Any]) -> dict[str, Any]:
        number, pages = place["page"], documents.get(place["document"], [])
        if 1 <= number <= len(pages) and is_on_page(place["quote"], pages[number - 1]):
            return place
        found = [other for other, page in enumerate(pages, 1) if is_on_page(place["quote"], page)]
        if len(found) != 1:
            return place
        moved.append({"document": place["document"], "from": number, "to": found[0]})
        return place | {"page": found[0]}

    lists = {
        name: [line | {"where": [check(place) for place in line["where"]]} for line in lines]
        for name, lines in report.lists.items()
    }
    return replace(report, lists=lists), moved
