"""Says if a sentence is really on the page of the document that it cites.

Every fact of a report carries a document, a page and the sentence it comes from. This is the check
that nobody made the sentence up. The same check is used for the answer keys and for the agents.

Spaces, line breaks, punctuation, capital letters and accents do not matter, because a copy changes
them without changing what it says. Letters and figures do: one different digit is another fact.
"""

import re
import unicodedata

SHORTEST = 3  # words or figures. "5 %" is on almost any page and proves nothing

# A figure keeps its points and commas: 1.500 and 1,500 are not the same.
_PIECE = re.compile(r"\d+(?:[.,:/]\d+)*|[^\W\d_]+|[%€$‰]")
_NO_CENTS = re.compile(r"(?<=\d)[.,]00$")  # 90.560,00 € is 90.560 €
_DENIALS = {"no", "ni", "sin"}


def pieces(text: str) -> list[str]:
    """The words, the figures and the signs that change what a figure says."""
    # "nº 5" would become "no 5".
    plain = unicodedata.normalize("NFKD", re.sub("[ºª]", " ", text))
    plain = "".join(letter for letter in plain if not unicodedata.combining(letter))
    return [_NO_CENTS.sub("", one) for one in _PIECE.findall(plain.casefold())]


MOST_SKIPPED = 5  # words of another column in the middle of a sentence


def is_on_page(quote: str, page: str) -> bool:
    """Whether the sentence is on the page, whole and in the same order."""
    wanted = pieces(quote)
    if len(wanted) < SHORTEST:
        return False
    # Files split words at the end of a line and join others, so the spaces are not compared. But
    # the sentence has to start and end where a piece of the page does: "5 years" is not on a page
    # with "15 years". And it cannot leave out the "no" just before it.
    printed = pieces(page)
    starts, ends, position, before = set(), set(), 0, ""
    for piece in printed:
        if before not in _DENIALS:
            starts.add(position)
        position += len(piece)
        ends.add(position)
        before = piece
    text, sentence = "".join(printed), "".join(wanted)
    found = text.find(sentence)
    while found >= 0:
        if found in starts and found + len(sentence) in ends:
            return True
        found = text.find(sentence, found + 1)
    return False


# A "no" that ends something, as in a form: "¿Más de 50 trabajadores? SI NO Si la empresa tiene".
# What comes after it is another sentence. The "no" of "no se exige seguro", of "poder no
# adjudicador" and of "No Procede" is not one of these: without it, they say something else (E-074).
_ANSWERED = re.compile(
    r"\bno\b(?=\s*[.:;)\]☐☒□✓√])"
    r"|(?:(?<=[.:?)\]☐☒□✓√/])|(?<=\bs[ií]))\s*\bno\b"
    r"(?=\s+(?!(?:procede|aplica|existen?|hay|incluid[oa]s?)\b)(?-i:[A-ZÁÉÍÓÚÑ][a-záéíóúñ]|\d{1,2}[.)]))",
    re.IGNORECASE,
)


def is_quoted(quote: str, page: str) -> bool:
    """Whether the sentence is on the page, also just after the "no" of a box (E-069).

    Only where the sentence starts is another matter: what it says is compared with every "no".
    """
    return is_on_page(quote, page) or any(
        is_on_page(quote, page[box.end() :]) for box in _ANSWERED.finditer(page)
    )


def is_across_columns(quote: str, page: str) -> bool:
    """Whether the sentence is on the page with a few words of another column in the middle.

    The text of a table can come with its columns mixed. What is skipped can never be a figure or a
    "no", because that would change what the sentence says. It is weaker than `is_on_page`: it shows
    that somebody read the page, and it is not enough to accept the sentence of an agent.
    """
    wanted, printed = pieces(quote), pieces(page)
    if len(wanted) < SHORTEST:
        return False
    for start, piece in enumerate(printed):
        if piece != wanted[0] or (start and printed[start - 1] in _DENIALS):
            continue
        found, skipped = 1, 0
        for other in printed[start + 1 :]:
            if found == len(wanted):
                break
            if other == wanted[found]:
                found += 1
                continue
            skipped += 1
            if skipped > MOST_SKIPPED or other in _DENIALS or any(one.isdigit() for one in other):
                break
        if found == len(wanted):
            return True
    return False
