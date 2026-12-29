"""Each sentence of a report ends on the page where it really is, and no other thing changes."""

import copy
from typing import Any

import pytest

from evaluation.keys import KEYS, KINDS, read_key
from tender_agents.apart import DOCUMENTS
from tender_agents.citations import on_their_pages
from tender_agents.quotes import is_on_page
from tender_agents.report import Documents, Report

REAL = {path.stem: read_key(path) for path in sorted(KEYS.glob("*.json"))}
LAST = 200
ON_TWO = "El contratista entregará el informe final"
PAGES = {
    "administrative": [
        "Página 1. Presupuesto base de licitación: 135.840 euros",
        "Página 1. La garantía definitiva será del 5 %. ☒ SI ☐ NO Se exigirá certificado",
        f"Página 2. {ON_TWO}. No se admiten variantes en la oferta",
        f"Página 3. {ON_TWO}. El pago será único y al terminar",
    ],
    "technical": ["El servicio se prestará en horario de oficina"],
}


def _documents(key: dict[str, Any]) -> Documents:
    """The documents are not published (D-008). These have only the sentences that the key cites."""
    pages = {name: [""] * LAST for name in DOCUMENTS}
    for part in KINDS:
        for line in key[part]:
            for place in line["where"]:
                pages[place["document"]][place["page"] - 1] += f"\n{place['quote']}."
    return pages


def _said(quote: str, page: int, document: str = "administrative") -> Report:
    place = {"document": document, "page": page, "quote": quote}
    return Report({"risks": [{"kind": "penalty", "what": "It", "data": {}, "where": [place]}]})


# T4.29
@pytest.mark.parametrize("wrong", ["next", "before", "zero", "after the last", "negative"])
def test_each_sentence_of_the_real_keys_goes_back_to_its_page(wrong: str) -> None:
    back = 0
    for tender, key in REAL.items():
        documents, lists = _documents(key), {part: key[part] for part in KINDS}
        said = copy.deepcopy(lists)
        for place in (place for part in KINDS for line in said[part] for place in line["where"]):
            place["page"] = {
                "next": place["page"] + 1,
                "before": place["page"] - 1,
                "zero": 0,
                "after the last": LAST + 1,
                "negative": -1,
            }[wrong]
        before = copy.deepcopy(said)
        report, moved = on_their_pages(Report(said, ["team"], ["a line"]), documents)
        assert said == before, tender  # what the agent wrote is still there to look at
        assert (report.absent, report.refused) == (["team"], ["a line"])
        changes = iter(moved)
        for part in KINDS:
            for line, wanted, first in zip(
                report.lists[part], lists[part], said[part], strict=True
            ):
                assert line | {"where": []} == wanted | {"where": []}
                for place, good, bad in zip(
                    line["where"], wanted["where"], first["where"], strict=True
                ):
                    pages = documents[good["document"]]
                    on = [n for n, text in enumerate(pages, 1) if is_on_page(good["quote"], text)]
                    if bad["page"] in on or len(on) > 1:
                        assert place == bad
                    else:
                        assert place == good, (tender, line["what"])
                        change = {"document": good["document"], "from": bad["page"]}
                        assert next(changes) == change | {"to": good["page"]}
                        back += 1
        assert next(changes, None) is None
    assert back > 500


# T4.29
@pytest.mark.parametrize(
    ("quote", "said", "page"),
    [
        pytest.param("la garantía definitiva será del 5 %", 1, 2, id="the printed number (E-043)"),
        pytest.param("El pago será único y al terminar", 0, 4, id="zero, and it is on the last"),
        pytest.param("No se admiten variantes en la oferta", -1, 3, id="less than zero"),
        pytest.param("Se exigirá certificado", 1, 2, id="after a box (E-069)"),
    ],
)
def test_a_wrong_number_is_changed_for_the_one_of_the_page(
    quote: str, said: int, page: int
) -> None:
    report, moved = on_their_pages(_said(quote, said), PAGES)
    assert report.lists["risks"][0]["where"][0]["page"] == page
    assert moved == [{"document": "administrative", "from": said, "to": page}]


# T4.29
@pytest.mark.parametrize(
    ("quote", "page", "document"),
    [
        pytest.param("La garantía definitiva será del 5 %", 2, "administrative", id="right"),
        pytest.param("Se exigirá certificado", 2, "administrative", id="right, after a box"),
        pytest.param("Presupuesto base de licitación", 1, "administrative", id="on the first"),
        pytest.param("El pago será único y al terminar", 4, "administrative", id="on the last"),
        pytest.param(ON_TWO, 4, "administrative", id="right, and also on the page before"),
        pytest.param(ON_TWO, 1, "administrative", id="on two pages"),
        pytest.param("La empresa pagará los viajes", 1, "administrative", id="made up"),
        pytest.param("La garantía definitiva será del 6 %", 1, "administrative", id="other figure"),
        pytest.param("Se admiten variantes en la oferta", 1, "administrative", id="without the no"),
        pytest.param(
            "El servicio se prestará en horario", 1, "administrative", id="other document"
        ),
        pytest.param("El servicio se prestará en horario", 1, "annex", id="no such document"),
        pytest.param("será único", 1, "administrative", id="too short"),
        pytest.param("", 1, "administrative", id="empty"),
    ],
)
def test_what_is_right_or_cannot_be_known_is_not_touched(
    quote: str, page: int, document: str
) -> None:
    said = _said(quote, page, document)
    assert on_their_pages(said, PAGES) == (said, [])
