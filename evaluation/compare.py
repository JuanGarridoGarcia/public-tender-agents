"""Compares two lists of answers of the same tender, line by line.

Two readers say the same thing in other words, so a pair is made with what does not change: the
place in the document, the sentence, the kind and the figures. A pair is accepted only if all of
that agrees. Everything else is a doubt, and a person settles it with the document.
"""

from dataclasses import dataclass, field
from typing import Any

from tender_agents.quotes import pieces

type Line = dict[str, Any]

SAME_SENTENCE = 0.5  # of the words of the shorter one
AMOUNT = 4  # characters


@dataclass(frozen=True)
class Comparison:
    agreed: list[tuple[Line, Line]] = field(default_factory=list)
    different: list[tuple[Line, Line]] = field(default_factory=list)  # the same line, it seems
    only_first: list[Line] = field(default_factory=list)
    only_second: list[Line] = field(default_factory=list)


def figures_of(line: Line) -> list[str]:
    return sorted(
        piece
        for value in line["data"].values()
        for piece in pieces(str(value))
        if piece[0].isdigit()
    )


def _words(line: Line) -> set[str]:
    return {piece for piece in pieces(line["what"]) if len(piece) > 3 or piece[0].isdigit()}


def _shared(one: set[str], other: set[str]) -> float:
    """From 0 to 1: how much of the smaller set is in the other one."""
    return len(one & other) / min(len(one), len(other)) if one and other else 0.0


def same_sentence(one: Line, other: Line) -> float:
    return max(
        (
            _shared(set(pieces(a["quote"])), set(pieces(b["quote"])))
            for a in one["where"]
            for b in other["where"]
            if (a["document"], a["page"]) == (b["document"], b["page"])
        ),
        default=0.0,
    )


def likeness(one: Line, other: Line) -> float:
    """How much two lines look like the same one. Zero if they cannot be."""
    if one.get("lot") and other.get("lot") and pieces(one["lot"]) != pieces(other["lot"]):
        return 0.0
    sentence = same_sentence(one, other)
    figures = _shared(set(figures_of(one)), set(figures_of(other)))
    same_kind = one["kind"] == other["kind"]
    if sentence < SAME_SENTENCE and not (same_kind and figures):
        return 0.0
    names, others = _words(one), _words(other)
    name = len(names & others) / max(1, len(names | others))
    return sentence + figures + float(same_kind) + name


def _agree(one: Line, other: Line) -> bool:
    figures, others = figures_of(one), figures_of(other)
    return (
        one["kind"] == other["kind"]
        and one.get("lot") == other.get("lot")
        and same_sentence(one, other) >= SAME_SENTENCE
        and figures == others
        # An amount says by itself that it is the same thing. An envelope or a 5 % does not.
        and (any(len(figure) >= AMOUNT for figure in figures) or bool(_words(one) & _words(other)))
    )


def compare(first: list[Line], second: list[Line]) -> Comparison:
    """Each line is in one pair at most. The clearest pairs are made first."""
    likely = sorted(
        (
            (likeness(one, other), -i, -j)
            for i, one in enumerate(first)
            for j, other in enumerate(second)
        ),
        reverse=True,
    )
    result = Comparison()
    left, right = dict(enumerate(first)), dict(enumerate(second))
    for how_much, i, j in likely:
        if how_much and -i in left and -j in right:
            pair = left.pop(-i), right.pop(-j)
            (result.agreed if _agree(*pair) else result.different).append(pair)
    result.only_first.extend(left.values())
    result.only_second.extend(right.values())
    return result
