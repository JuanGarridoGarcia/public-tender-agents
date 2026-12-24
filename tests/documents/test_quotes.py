"""A sentence is accepted only if it is really on the page that it cites."""

import re
import unicodedata

import pytest

from tender_agents.pdf import read_pages
from tender_agents.quotes import is_on_page
from tests.documents.pages import ANNOUNCEMENT

PAGES = read_pages(ANNOUNCEMENT)
VALUE = "8. Valor estimado: 847.583,00 euros."
VARIANTS = "Información sobre las variantes: No se aceptarán variantes."


def _sentences(page: str) -> list[str]:
    """The whole page in pieces of eight words. None of them leaves out a "no"."""
    words = page.split()
    starts = range(0, len(words) - 8, 8)
    return [" ".join(words[start - (words[start - 1] == "No") : start + 8]) for start in starts]


def _without_accents(text: str) -> str:
    return re.sub(r"[\u0300-\u036f]", "", unicodedata.normalize("NFD", text))


# T4.1
@pytest.mark.parametrize("page", PAGES, ids=["page 1", "page 2", "page 3"])
def test_what_is_printed_is_accepted_and_any_other_figure_is_not(page: str) -> None:
    changed = 0
    for sentence in _sentences(page):
        assert is_on_page(sentence, page), sentence
        for place in re.finditer(r"\d", sentence):
            digit = str((int(place.group()) + 1) % 10)
            other = sentence[: place.start()] + digit + sentence[place.end() :]
            assert not is_on_page(other, page), other
            changed += 1
    assert changed > 50


# T4.1
@pytest.mark.parametrize(
    "copy",
    [
        VALUE,
        "valor  estimado:\n847.583,00 euros",
        "VALOR ESTIMADO: 847.583,00 EUROS",
        "**Valor estimado:** «847.583,00» euros",
        "Valor estimado: 847.583 euros",
        "Valor esti-\nmado: 847.583,00 euros",
        _without_accents(VARIANTS),
        unicodedata.normalize("NFD", VARIANTS),
        "adquisición: 24 meses",  # two lines of the page
    ],
)
def test_a_faithful_copy_is_accepted(copy: str) -> None:
    assert is_on_page(copy, PAGES[0])


# T4.1
@pytest.mark.parametrize(
    "copy",
    [
        "Valor estimado: 847,583 euros",
        "Valor estimado: 47.583,00 euros",
        "47.583,00 euros. Información sobre las variantes",  # it starts inside a figure
        "Información sobre las variantes: No se aceptarán varia",  # it ends inside a word
        "se aceptarán variantes. Duración del contrato",  # the page says "no" just before
        "Valor estimado. Información sobre las variantes",  # it jumps over the figure
        "Tipo de procedimiento: Abierto",  # it is on page 2
        "24 meses",
        "Situación económica",  # two words are not enough, with accents or without them
        "",
    ],
)
def test_a_sentence_that_the_page_does_not_say_is_refused(copy: str) -> None:
    assert not is_on_page(copy, PAGES[0])


# T4.1
def test_the_no_only_spoils_the_place_where_it_is() -> None:
    page = "Expediente nº 5 de la entidad. No es obligatorio inscribirse. "
    assert is_on_page("5 de la entidad", page)
    assert not is_on_page("es obligatorio inscribirse", page)
    assert is_on_page(
        "es obligatorio inscribirse", page + "En el lote 2 es obligatorio inscribirse."
    )


# T4.1
def test_the_sign_and_the_zeros_of_a_figure_count() -> None:
    assert is_on_page("Económico (Ponderación: 60%)", PAGES[1])
    assert not is_on_page("Económico (Ponderación: 60 €)", PAGES[1])
    assert is_on_page("un máximo de 2.000", "Hasta un máximo de 2.000,00 euros")
    assert not is_on_page("un máximo de 2", "Hasta un máximo de 2.000 euros")
