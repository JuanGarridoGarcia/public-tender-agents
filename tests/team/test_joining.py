"""Joining what several readers say: nothing is lost, and nothing is said twice."""

import json
from copy import deepcopy
from typing import Any

import pytest

from evaluation.keys import KEYS, KINDS
from tender_agents.joining import add_lines

type Line = dict[str, Any]

LISTS = [
    pytest.param(json.loads(path.read_text(encoding="utf-8"))[part], id=f"{path.stem} {part}")
    for path in sorted(KEYS.glob("*.json"))
    for part in KINDS
]
QUOTE = "Las empresas presentarán el aval y la póliza por importe de 30.000 euros"
SHORT = "presentarán el aval y la póliza"


def line(what: str = "Civil liability insurance", **changes: Any) -> Line:
    place = {"document": "administrative", "page": 4, "quote": QUOTE}
    place |= {name: changes.pop(name) for name in place if name in changes}
    return {"kind": "guarantee", "what": what, "data": {}, "where": [place]} | changes


# T5.12
@pytest.mark.parametrize("real", LISTS)
def test_what_two_readers_say_is_there_once_and_nothing_is_lost(real: list[Line]) -> None:
    """With the lines of the answer keys, which are of real tenders."""
    known = deepcopy(real)
    assert add_lines(known, deepcopy(real)) == 0
    assert known == real
    for number, one in enumerate(real):
        others = deepcopy(real[:number] + real[number + 1 :])
        assert add_lines(others, [deepcopy(one)]) == 1, f"lost: {one['what']}"
        assert others[-1] == one


# T5.12
@pytest.mark.parametrize(
    ("known", "said", "both"),
    [
        # The same, with other words, a longer sentence or less to say.
        (line(), line("Insurance of civil liability"), False),
        (line("Installation of equipment"), line("Equipment installed"), False),
        (line(), line(quote=SHORT), False),
        (line(quote=SHORT), line(), False),
        (
            line(data={"amount": "30.000 €"}),
            line("Aval", data={"sum": "30.000,00 €"}),
            False,
        ),
        (line(data={"amount": "30.000 €", "years": "3"}), line(data={"years": "3"}), False),
        (line(data={"envelope": "Sobre 1"}), line(data={"envelope": "1"}), False),
        (line(data={"envelope": "1"}), line(), False),
        # Something is different, so the person has to see the two.
        (line(data={"amount": "30.000 €"}), line(data={"amount": "3.000 €"}), True),
        (line(data={"years": "3"}), line(data={"amount": "30.000 €", "years": "3"}), True),
        (line(), line(data={"amount": "30.000 €"}), True),
        (line(lot="1"), line(lot="2"), True),
        (line(), line(lot="2"), True),
        (line(), line(kind="certificate"), True),
        (line(), line(page=5), True),
        (line(), line(document="technical"), True),
        (line(), line(quote="El seguro cubrirá los daños a terceros"), True),
        (line(), line(quote=""), True),
        (line(), line() | {"where": []}, True),
        (line(data={"envelope": "1"}), line(data={"envelope": "2"}), True),
        (line(), line(data={"envelope": "1"}), True),
        # Two documents that the same sentence asks for. The names share half of their words.
        (line("Proof of economic solvency"), line("Proof of technical solvency"), True),
        (line("Bank guarantee"), line("Insurance policy"), True),
        (line(""), line(""), True),
    ],
)
def test_a_line_is_left_out_only_if_it_adds_nothing(known: Line, said: Line, both: bool) -> None:
    lines = [deepcopy(known)]
    assert add_lines(lines, [deepcopy(said)]) == both
    assert lines == ([known, said] if both else [known])


# T5.12
def test_what_the_same_reader_says_twice_stays() -> None:
    lines: list[Line] = []
    assert add_lines(lines, [line(), line()]) == 2
