"""Two lists of the same tender are compared without taking one thing for another."""

import copy
import random
from collections.abc import Callable
from typing import Any

import pytest

from evaluation.compare import Comparison, Line, compare
from evaluation.keys import KEYS, KINDS, read_key

# Every list of the 20 real keys. Each line remembers its number, which `compare` does not look at.
LISTS = [
    [line | {"number": number} for number, line in enumerate(read_key(path)[part])]
    for path in sorted(KEYS.glob("*.json"))
    for part in KINDS
]


def _half_of_each_sentence(line: Line, chance: random.Random) -> None:
    for place in line["where"]:
        words = place["quote"].split()
        if len(words) > 8:
            first = chance.randrange(len(words) // 2)
            place["quote"] = " ".join(words[first : first + len(words) // 2])


def _only_one_place(line: Line, chance: random.Random) -> None:
    line["where"] = [chance.choice(line["where"])]


def _amounts_with_cents(line: Line, _: random.Random) -> None:
    for name, value in line["data"].items():
        if value.endswith(" euros") and "," not in value:
            line["data"][name] = value.replace(" euros", ",00 €")


def _read_again(lines: list[Line], change: Callable[..., None]) -> Comparison:
    """The list against a changed copy of itself, in another order."""
    chance = random.Random(0)  # noqa: S311
    other = copy.deepcopy(lines)
    chance.shuffle(other)
    for line in other:
        change(line, chance)
    return compare(lines, other)


# T4.9
@pytest.mark.parametrize("change", [_half_of_each_sentence, _only_one_place, _amounts_with_cents])
def test_the_same_thing_told_in_another_way_is_the_same(change: Callable[..., None]) -> None:
    for lines in LISTS:
        found = _read_again(lines, change)
        assert len(found.agreed) == len(lines), (found.different, found.only_first)
        assert all(one["number"] == other["number"] for one, other in found.agreed)


# T4.9
def test_with_names_that_say_nothing_there_are_no_mistakes() -> None:
    def rename(line: Line, _: random.Random) -> None:
        line["what"] = "Thing"

    found = [_read_again(lines, rename) for lines in LISTS]
    assert all(one["number"] == other["number"] for each in found for one, other in each.agreed)


# T4.9
def test_another_figure_is_always_a_doubt() -> None:
    tried = 0
    for lines in LISTS:
        for number, line in enumerate(lines):
            for name, value in line["data"].items():
                place = next((i for i, letter in enumerate(value) if letter.isdigit()), None)
                if place is None:
                    continue
                other: list[dict[str, Any]] = copy.deepcopy(lines)
                digit = str((int(value[place]) + 1) % 10)
                other[number]["data"][name] = value[:place] + digit + value[place + 1 :]
                found = compare(lines, other)
                assert number not in {one["number"] for one, _ in found.agreed}, line
                tried += 1
    assert tried > 200


# T4.9
def test_the_same_sentence_on_another_page_is_a_doubt() -> None:
    def next_page(line: Line, _: random.Random) -> None:
        for place in line["where"]:
            place["page"] += 1000

    assert not any(_read_again(lines, next_page).agreed for lines in LISTS)


# T4.9
def test_what_only_one_of_them_has_is_not_lost() -> None:
    for lines in LISTS:
        for number, line in enumerate(lines):
            others = lines[:number] + lines[number + 1 :]
            assert compare(lines, others).only_first == [line]
            assert compare(others, lines).only_second == [line]


# T4.9
def test_the_same_requirement_of_two_lots_is_not_mixed() -> None:
    line = {**LISTS[0][0], "lot": "1"}
    assert compare([line], [line | {"lot": "2"}]) == Comparison(
        only_first=[line], only_second=[line | {"lot": "2"}]
    )
    assert compare([line], [LISTS[0][0]]).different  # one of them does not say the lot
