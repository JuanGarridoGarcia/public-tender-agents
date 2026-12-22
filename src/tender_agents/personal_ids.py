"""Finds Spanish tax numbers of people, which must never be published."""

import re

_LETTERS = "TRWAGMYFPDXBNJZSQVHLCKE"
# What the first letter of a NIE is worth. K, L and M are rare types that do not count.
_FIRST = {"X": "0", "Y": "1", "Z": "2", "K": "", "L": "", "M": "", "": ""}
_CANDIDATE = re.compile(
    r"(?<![0-9A-Za-z])(?:ES[- ]?)?"
    r"(?:([KLMXYZ])[-. ]?(\d{7})|(\d{1,2}\.\d{3}\.\d{3}|\d{7,8}))"
    r"[-. ]?([A-Z])(?![0-9A-Za-z])",
    flags=re.IGNORECASE,
)


def find_personal_ids(text: str) -> list[str]:
    """The DNI, NIE and other tax numbers of people in a text, as they are written.

    Only numbers whose last letter is correct are returned. Numbers of companies are not.
    """
    found = []
    for match in _CANDIDATE.finditer(text):
        first, short, long, letter = match.groups()
        number = _FIRST[(first or "").upper()] + (short or long).replace(".", "")
        if _LETTERS[int(number) % 23] == letter.upper():
            found.append(match[0])
    return found
