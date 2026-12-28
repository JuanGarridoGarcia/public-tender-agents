"""Gives the mark of a report: compares its lines with the answer key of the tender.

The program only decides what is clear. Everything else is a doubt. It is settled once, with the
document, by a person or by another AI (D-057, D-064), and the answer is kept for every system.
While there are doubts, the mark is a range. The rules are in docs/labelling_guide.md.
"""

import ast
import hashlib
import json
import operator
import re
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from typing import Any

from evaluation.compare import AMOUNT, SAME_SENTENCE, figures_of, likeness, same_sentence
from evaluation.keys import KINDS, Line, Pages
from tender_agents.quotes import is_on_page, pieces

RIGHT, WRONG, MISSING, IN_DOUBT = "right", "wrong", "missing", "in doubt"
# MISSED is true and should be in the key. It does not change the mark until the key is corrected.
SAME, IGNORED, MISSED, FALSE = "same", "ignored", "missed", "false"
ANSWERS = {"line": {SAME, IGNORED, MISSED, FALSE}, "datum": {RIGHT, WRONG, MISSING}}

# What a value says besides its figures. These words do not change it.
FILLERS = set(pieces("de del la el los las un una uno en con para por y al a que nivel"))
# These do. "5 years" and "at most 5 years" are not the same.
TURNS = set(pieces("no ni sin o u hasta menos mas maximo salvo excepto superior inferior"))
UNITS = {"%", "€", "$", "‰"}  # one that is missing is not another one
_COUNT = pieces("un dos tres cuatro cinco seis siete ocho nueve diez once doce")
NUMBERS = {word: str(number) for number, word in enumerate(_COUNT, 1)} | {"una": "1", "uno": "1"}
ENVELOPE = re.compile(r"\b(\d+|I{1,3}|IV|V|[A-D])\b")
ROMAN = {"I": "1", "II": "2", "III": "3", "IV": "4", "V": "5"}
NOWHERE = "the document does not say"

# Answers a doubt, or None if nobody has settled it. A line that is the same as another one of the
# key, and not as the one that the program thought, is SAME_AS and what that one says.
type Settle = Callable[["Doubt"], str | None]
SAME_AS = "same as "


@dataclass(frozen=True)
class Doubt:
    """A question for whoever settles it. It does not say which system wrote the line."""

    tender: str
    part: str
    question: str  # "line" or "datum"
    line: Line  # what the report says
    known: Line | None = None  # the line of the key that looks like it
    datum: str = ""

    @property
    def id(self) -> str:
        """Two reports that say the same get the same answer."""
        said = {name: pieces(str(value)) for name, value in self.line["data"].items()}
        places = sorted([p["document"], p["page"], pieces(p["quote"])] for p in self.line["where"])
        content = [self.tender, self.part, self.question, self.datum, self.line["kind"]]
        content += [pieces(self.line["what"]), said, places, self.line.get("lot")]
        content += [self.known and [self.known["what"], self.known["data"], self.known.get("lot")]]
        return hashlib.sha256(json.dumps(content, sort_keys=True).encode()).hexdigest()[:16]


@dataclass
class Mark:
    """One line of the key."""

    line: Line
    seen: bool = False
    data: dict[str, str] = field(default_factory=dict)
    said: list[Line] = field(default_factory=list)  # the lines of the report about it

    @property
    def value(self) -> float:
        """Half for seeing it, and half for its data (D-049)."""
        if not self.seen:
            return 0.0
        right = [state == RIGHT for state in self.data.values()]
        return 0.5 + 0.5 * (sum(right) / len(right) if right else 1)


@dataclass
class Graded:
    """One list of one tender: what was found of the key, and what was said."""

    marks: list[Mark] = field(default_factory=list)
    true: int = 0
    false: int = 0
    doubts: list[Doubt] = field(default_factory=list)


def _numbers(value: str) -> tuple[list[str], set[str]]:
    """The figures, in order, and the words of a value: "un (1) perfil" is 1, and "perfil"."""
    text = re.sub(r"por\s*(ciento|cien|100)\b", "%", value.casefold())
    # What is asked for is always the least: "at least 2" is 2. But "less than 2" is not.
    text = re.sub(r"\b(al menos|(como )?m[ií]nimo)\b", " ", text)
    text = re.sub(r"\b(euros?|eur)\b", "€", text)
    found = pieces(text)
    figures = [piece for piece in found if piece[0].isdigit()]
    if not figures:  # with a figure at hand, "un" is only an article
        figures = [NUMBERS[piece] for piece in found if piece in NUMBERS]
    words = {p for p in found if not p[0].isdigit() and p not in FILLERS and p not in NUMBERS}
    return list(dict.fromkeys(figures)), words


def same_value(known: str, said: str) -> bool:
    """The same figures, and the same words or fewer. What is not clear is not the same."""
    (figures, words), (others, more) = _numbers(known), _numbers(said)
    if figures != others or not (figures or words) or not (others or more):
        return False
    if len(UNITS & (words | more)) > 1:
        return False
    words, more = words - UNITS, more - UNITS
    if (words ^ more) & TURNS:
        return False
    if not figures and not (words and more):
        return False
    return words <= more or more <= words


def _within(part: list[str], whole: list[str]) -> bool:
    size = len(part)
    return any(whole[at : at + size] == part for at in range(len(whole) - size + 1))


def copies_more(known: str, said: str, line: Line, pages: Pages | None) -> bool:
    """The value of the key with more words around it, all of them copied from the document.

    "Igual o superior a 90.560 €" is 90.560 € if the page says so. The words are not of the agent.
    """
    value = pieces(said)
    return (
        _within(pieces(known), value)
        and _numbers(known)[0] == _numbers(said)[0]
        and any(
            _within(value, pieces(place["quote"]))
            for place in line["where"]
            if pages is None or on_its_page(place, pages)
        )
    )


def one_person(known: str, said: str, line: Line, pages: Pages | None) -> bool:
    """The key says one, "un perfil", and the report copied who: "consultor" in "un perfil de
    consultor", or "ingeniero de redes" if the key says "un ingeniero".
    """
    who, one = pieces(said), {"un", "una", "1"}
    noun = [word for word in pieces(known) if word not in one and word not in {"al", "menos"}]
    if not who or not noun:
        return False
    for place in line["where"]:
        if pages is not None and not on_its_page(place, pages):
            continue
        quote = [word for word in pieces(place["quote"]) if word != "1"]
        for at in range(1, len(quote) - len(who) + 1):
            before = quote[:at]
            named = who[: len(noun)] == noun
            profile = before[-len(noun) - 2 :] in ([word, *noun, "de"] for word in ("un", "una"))
            if quote[at : at + len(who)] == who and (named or profile):
                return True
    return False


def how_far(known: str, said: str) -> float | None:
    """0.5 is half as much again as the document says. None if there is not one figure in each."""
    figures = [_numbers(value)[0] for value in (known, said)]
    if any(len(one) != 1 for one in figures):
        return None
    try:
        ours, theirs = (float(one[0].replace(".", "").replace(",", ".")) for one in figures)
    except ValueError:  # the name of a standard, such as 17024:2012, is not an amount
        return None
    return round(theirs / ours - 1, 3) if ours else None


def _cites(known: str, said: str) -> bool:
    """Both only cite the same article, and have no limit of their own."""
    ours, theirs = pieces(known), pieces(said)
    articles = {piece for piece in ours if piece[0].isdigit()}
    return (
        "%" not in ours
        and bool({"articulo", "articulos", "article", "articles"} & set(theirs))
        and articles <= set(theirs)
        and not {"%", "puntos", "unidades", "points"} & set(theirs)
    )


def envelope(text: str) -> str:
    """The name of the envelope: 1, A or single. Empty if it is not clear."""
    if text.strip() == NOWHERE:
        return NOWHERE
    if {"unico", "single"} & set(pieces(text)):
        return "single"
    names = {ROMAN.get(name, name) for name in ENVELOPE.findall(re.sub("[ºª°]", " ", text))}
    return names.pop() if len(names) == 1 else ""


OPERATIONS: dict[type, Callable[..., float]] = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.USub: operator.neg,
}


def _calculate(node: ast.AST, names: dict[str, float]) -> float:
    match node:
        case ast.Expression():
            return _calculate(node.body, names)
        case ast.Constant(value=int() | float() as number):
            return float(number)
        case ast.Name():
            return names[node.id]
        case ast.BinOp():
            sides = _calculate(node.left, names), _calculate(node.right, names)
            return OPERATIONS[type(node.op)](*sides)
        case ast.UnaryOp():
            return OPERATIONS[type(node.op)](_calculate(node.operand, names))
    raise KeyError(type(node).__name__)


def points_of(formula: str, points: float) -> list[float] | None:
    """The points of three bids, 5, 10 and 20 % below the budget, or None."""
    budget = 100_000.0
    bids = [budget * (1 - cut) for cut in (0.05, 0.10, 0.20)]
    names = {"points": points, "budget": budget, "lowest": min(bids), "highest": max(bids)}
    names["average"] = sum(bids) / len(bids)
    try:
        tree = ast.parse(formula.strip(), mode="eval")
        return [_calculate(tree, names | {"bid": bid}) for bid in bids]
    except (SyntaxError, KeyError, ArithmeticError, RecursionError, MemoryError, ValueError):
        return None


def _same_formula(known: Line, line: Line) -> str | None:
    if "formula" not in line["data"]:
        return None if set(line["data"]) - set(known["data"]) else MISSING
    figures = [_numbers(str(one["data"].get("points", "")))[0] for one in (known, line)]
    if any(len(one) != 1 for one in figures):
        return None
    results = [
        points_of(str(one["data"]["formula"]), float(found[0].replace(",", ".")))
        for one, found in zip((known, line), figures, strict=True)
    ]
    if results[0] is None or results[1] is None:
        return None
    near = all(abs(a - b) < 0.01 for a, b in zip(*results, strict=True))
    return RIGHT if near else WRONG


def _datum(known: Line, line: Line, name: str, part: str, pages: Pages | None) -> str | None:
    """Whether the line has this datum of the key. None is a doubt."""
    value, data = str(known["data"][name]), line["data"]

    def right(said: str) -> bool:
        return same_value(value, said) or copies_more(value, said, line, pages)

    if name in data and pieces(str(data[name])) == pieces(value):
        return RIGHT
    if part == "documents":
        if name not in data:
            return MISSING
        ours, theirs = envelope(value), envelope(str(data[name]))
        if ours and ours == theirs:
            return RIGHT
        return WRONG if ours.isdigit() and theirs.isdigit() else None
    if part == "price" and name == "formula":
        return _same_formula(known, line)
    if known["kind"] == "contradiction":  # its two values have no order, and any name is good
        if any(right(str(said)) for said in data.values()):
            return RIGHT
        others = [str(other) for key, other in known["data"].items() if key != name]
        unclear = [v for v in data.values() if not any(same_value(o, str(v)) for o in others)]
        return None if unclear else MISSING
    # "85 %" is not "article 85", so an article is only compared with another one.
    article = part == "price" and pieces(value)[0].startswith("article")
    if name in data:
        if article:
            return RIGHT if _cites(value, str(data[name])) else None
        said = str(data[name])
        return RIGHT if right(said) or one_person(value, said, line, pages) else None
    # The name of a datum is free: "number" and "contracts" can be the same.
    free = {other: str(said) for other, said in data.items() if other not in known["data"]}
    # What is another datum of the key is not this one: the turnover is not the insurance.
    taken = [str(known["data"][other]) for other in known["data"] if other != name]
    free = {
        other: said
        for other, said in free.items()
        if right(said)
        or not any(len(f) >= AMOUNT for f in _numbers(said)[0])
        or not any(same_value(one, said) for one in taken)
    }
    if article and free:
        return RIGHT if any(_cites(value, said) for said in free.values()) else None
    if not free:
        # "ISO 9001, or equivalent" already says the standard.
        named = _numbers(value)[0] and set(pieces(value)) <= set(pieces(line["what"]))
        return RIGHT if named else MISSING
    unnamed = [other for other in known["data"] if other not in data]
    clear = len(unnamed) == 1 or any(len(figure) >= AMOUNT for figure in _numbers(value)[0])
    return RIGHT if clear and any(right(said) for said in free.values()) else None


def _is_same(line: Line, known: Line, rivals: list[Line]) -> bool:
    """Whether the two lines are clearly the same one."""
    if line["kind"] != known["kind"] or line.get("lot") != known.get("lot"):
        return False
    figures = set(figures_of(line)) & set(figures_of(known))
    if any(len(figure) >= AMOUNT for figure in figures):
        return True
    ours, theirs = _names(known), _names(line)
    numbers = [{name for name in names if name[0].isdigit()} for names in (ours, theirs)]
    if all(numbers) and not numbers[0] & numbers[1]:
        return False  # ISO 9001 is not ISO 14001, even in the same sentence
    if same_sentence(line, known) < SAME_SENTENCE:
        return False
    # Three certificates can be asked for in one sentence.
    near = [
        one
        for one in rivals
        if (one["kind"], one.get("lot")) == (known["kind"], known.get("lot"))
        and same_sentence(line, one)
    ]

    def alike(names: set[str]) -> tuple[int, float]:
        return len(names & theirs), len(names & theirs) / max(1, len(names | theirs))

    return not near or alike(ours) > max(alike(_names(one)) for one in near)


def same_thing(one: Line, other: Line) -> bool:
    """Whether two lines of the reports say the same, so that one answer is good for both.

    It is strict, because nobody looks again: the same sentence, the same figures and values, and
    names that share half of their words.
    """
    names, others = _names(one), _names(other)
    values, more = (
        {name: value for name, value in line["data"].items() if value} for line in (one, other)
    )
    return (
        _is_same(one, other, [])
        and same_sentence(one, other) >= SAME_SENTENCE
        and figures_of(one) == figures_of(other)
        and len(names & others) >= len(names | others) / 2
        and all(_same_words(str(values[name]), str(more[name])) for name in values.keys() & more)
        and bool(values) == bool(more)
    )


def _same_words(one: str, other: str) -> bool:
    """Envelope "A" is envelope "A", and `same_value` takes it for a word that says nothing."""
    return pieces(one) == pieces(other) or same_value(one, other)


def _names(line: Line) -> set[str]:
    """The words that say what the line is about: "installs" and "installation" are the same."""
    found = [piece.replace(".", "") for piece in pieces(line["what"])]
    return {
        piece if piece[0].isdigit() else piece[:5]
        for piece in found
        if len(piece) > 3 or piece[0].isdigit() or piece.upper() in ROMAN
    }


def _supported(line: Line, name: str, pages: Pages | None) -> bool:
    """The datum is in a sentence of the line, and the sentence is on its page."""
    quoted = {
        piece
        for place in line["where"]
        if pages is None or on_its_page(place, pages)
        for piece in pieces(place["quote"])
    }
    wanted = set(pieces(str(line["data"][name])))
    return bool(wanted) and wanted <= quoted


def on_its_page(place: Mapping[str, Any], pages: Pages) -> bool:
    text = pages.get(place["document"], [])
    return 1 <= place["page"] <= len(text) and is_on_page(place["quote"], text[place["page"] - 1])


def grade(
    tender: str,
    part: str,
    key: list[Line],
    report: list[Line],
    settle: Settle,
    pages: Pages | None = None,
) -> Graded:
    """Marks one list of a report. What is not clear and nobody has settled is left as a doubt."""
    if part not in KINDS:
        raise ValueError(f"{part!r} is not a list of the key")
    result = Graded([Mark(line) for line in key])
    owners: dict[int, list[Line]] = {}
    likely = sorted(
        (
            (likeness(line, known), -i, -j)
            for i, line in enumerate(report)
            for j, known in enumerate(key)
        ),
        reverse=True,
    )
    best: dict[int, int] = {}
    for how_much, i, j in likely:
        if how_much and -i not in best and -j not in best.values():
            best[-i] = -j
    # A line that says again what another one said goes with the same line of the key.
    for how_much, i, j in likely:
        if how_much:
            best.setdefault(-i, -j)
    for i, line in enumerate(report):
        mine = best.get(i)
        known = None if mine is None else key[mine]
        rivals = [other for number, other in enumerate(key) if number != mine]
        if known is not None and _is_same(line, known, rivals):
            answer: str | None = SAME
        else:
            doubt = Doubt(tender, part, "line", line, known)
            answer = settle(doubt)
            if answer is None:
                result.doubts.append(doubt)
            elif answer.startswith(SAME_AS):
                mine = _number_of(answer.removeprefix(SAME_AS), key)
                answer = SAME
        if answer == SAME and mine is not None:
            owners.setdefault(mine, []).append(line)
        elif answer == FALSE:
            result.false += 1
    for j, lines in owners.items():
        states = [_data_of(tender, part, key[j], line, settle, pages, result) for line in lines]
        mark = result.marks[j]
        mark.seen = True
        mark.said = lines
        for name in key[j]["data"]:
            said = {state[name] for state in states}
            mark.data[name] = next(s for s in (RIGHT, IN_DOUBT, WRONG, MISSING) if s in said)
        # The same requirement said twice counts once, and one mistake is enough to make it false.
        if any(WRONG in state.values() for state in states):
            result.false += 1
        else:
            result.true += 1
    return result


def _number_of(what: str, key: list[Line]) -> int:
    for number, known in enumerate(key):
        if known["what"] == what:
            return number
    raise ValueError(f"the key has no line {what!r}: it changed after the doubt was settled")


def _data_of(
    tender: str,
    part: str,
    known: Line,
    line: Line,
    settle: Settle,
    pages: Pages | None,
    result: Graded,
) -> dict[str, str]:
    states = {}
    for name in {**known["data"], **line["data"]}:
        if name in known["data"]:
            state = _datum(known, line, name, part, pages)
        elif part in {"price", "documents"} or _supported(line, name, pages):
            continue
        else:
            state = None  # the key does not have it, and its sentence does not say it
        if state is None:
            doubt = Doubt(tender, part, "datum", line, known, name)
            state = settle(doubt)
            if state is None:
                result.doubts.append(doubt)
        states[name] = state or IN_DOUBT
    return states
