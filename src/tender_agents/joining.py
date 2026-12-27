"""Joins what several readers of the same tender say, without repeating it.

A line is left out only if it adds nothing to one that is already there. If it is not clear, both
stay: a repeated line costs a moment to the person, and a lost one can cost the contract.
"""

from typing import Any

from tender_agents.quotes import pieces

type Line = dict[str, Any]

ENVELOPE = "envelope"  # says where a document goes, and not which one it is
ROOT = 5  # letters: "installs" and "installation" are the same word


def add_lines(known: list[Line], said: list[Line]) -> int:
    """Puts what a reader says after what the others said, and says how many lines were new.

    What the same reader says twice stays: it had a reason to write two lines.
    """
    new = [line for line in said if not any(_adds_nothing(line, other) for other in known)]
    known += new
    return len(new)


def _adds_nothing(line: Line, known: Line) -> bool:
    if line["kind"] != known["kind"] or line.get("lot") != known.get("lot"):
        return False
    values, others = _values(line), _values(known)
    if not values <= others or not _share_a_sentence(line, known):
        return False
    if values:
        return True
    # One sentence can ask for several documents: only the name and the envelope tell them apart.
    where, there = (pieces(one["data"].get(ENVELOPE, "")) for one in (line, known))
    return _have_the_same_name(line, known) and (not where or _is_inside(where, there))


def _values(line: Line) -> set[tuple[str, ...]]:
    return {tuple(pieces(value)) for name, value in line["data"].items() if name != ENVELOPE}


def _share_a_sentence(line: Line, known: Line) -> bool:
    """One of the sentences is in the other one, on the same page."""
    return any(
        (one["document"], one["page"]) == (other["document"], other["page"])
        and _is_inside(pieces(one["quote"]), pieces(other["quote"]))
        for one in line["where"]
        for other in known["where"]
    )


def _is_inside(some: list[str], others: list[str]) -> bool:
    """Either of them in the other one: "1" and "Sobre 1" are the same envelope."""
    short, long = sorted((some, others), key=len)
    starts = range(len(long) - len(short) + 1)
    return bool(short) and any(long[start : start + len(short)] == short for start in starts)


def _have_the_same_name(line: Line, known: Line) -> bool:
    """More than half of the words. "Proof of the economic solvency" and "Proof of the technical
    solvency" share exactly half, and they are two documents."""
    names, others = (
        {word[:ROOT] for word in pieces(one["what"]) if len(word) > 3 or word[0].isdigit()}
        for one in (line, known)
    )
    return len(names & others) * 2 > len(names | others)
