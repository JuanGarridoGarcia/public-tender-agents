"""What the public repository must never contain."""

import gzip
import hashlib

import pytest

from tender_agents.personal_ids import find_personal_ids
from tests.repository.files import ROOT, repository_files

# How each kind of file starts, whatever its name says.
FORBIDDEN = {
    b"%PDF-": "PDF",
    b"PK\x03\x04": "ZIP",
    b"\x1f\x8b": "gzip",
    b"BZh": "bzip2",
    b"\xfd7zXZ": "xz",
    b"\x28\xb5\x2f\xfd": "zstd",
    b"7z\xbc\xaf": "7z",
    b"PAR1": "parquet",
}

# The exact files that may be published although their kind is forbidden, with the reason.
ACCEPTED = {
    "ac0a68ae74a4c4c1623011a6c2677b28e0b53b560a6a98ca951cedc4fbc6a85a": (
        "announcement of the official gazette, which allows copies (D-014)"
    ),
}


def forbidden_kind(content: bytes) -> str | None:
    return next((kind for start, kind in FORBIDDEN.items() if content.startswith(start)), None)


# T1.3
def test_no_document_or_compressed_data_is_published() -> None:
    contents = {name: (ROOT / name).read_bytes() for name in repository_files()}
    found = {
        name: kind
        for name, content in contents.items()
        if (kind := forbidden_kind(content)) and hashlib.sha256(content).hexdigest() not in ACCEPTED
    }
    assert not found, f"{found}: publish the link and the fingerprint instead (D-008)"


# T1.3
def test_no_tax_number_of_a_person_is_published() -> None:
    # The message gives the place and never the number: the logs of CI are public too.
    places = [
        f"{name}:{number}"
        for name in repository_files()
        for number, line in enumerate((ROOT / name).read_text(errors="ignore").split("\n"), 1)
        if find_personal_ids(line)
    ]
    assert not places, f"tax numbers of people in {places}: remove or hide them"


# T1.3
def test_forbidden_files_are_recognised_by_their_content() -> None:
    assert forbidden_kind(b"%PDF-1.7 renamed to notes.txt") == "PDF"
    assert forbidden_kind(gzip.compress(b"rows")) == "gzip"
    assert forbidden_kind(b"tender,budget\n") is None


# T1.3
@pytest.mark.parametrize(
    ("number", "letter"),
    [
        ("12345678", "Z"),
        ("12.345.678-", "Z"),
        ("12345678", "z"),
        ("ES12345678", "Z"),
        ("X1234567", "L"),
        ("K1234567", "L"),
    ],
)
def test_tax_numbers_of_people_are_recognised(number: str, letter: str) -> None:
    # Made-up numbers, in two pieces so that this file does not contain them.
    assert find_personal_ids(f"Awarded to {number}{letter}, Sevilla") == [number + letter]


# T1.3
@pytest.mark.parametrize(
    "text",
    ["12345678" + "A", "B12345674", "038/26-IA", "S-04551-2026", "20261222T101314Z", "a" * 64],
    ids=["wrong letter", "company", "reference", "another reference", "time", "fingerprint"],
)
def test_other_numbers_are_not_mistaken_for_people(text: str) -> None:
    assert find_personal_ids(f"Tender {text} of 2026") == []
