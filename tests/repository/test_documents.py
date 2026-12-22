"""The documents point to things that exist: links, indexes and numbers such as D-013."""

import re
from collections import Counter
from pathlib import Path

from tests.repository.files import ROOT, repository_files

FENCE = re.compile(r"^```.*?^```", flags=re.MULTILINE | re.DOTALL)
# Pages of other sites are left out: one of them being down must not stop the work.
LINK = re.compile(r"\]\((?![a-z]+:)([^)\s]+)\)")
MENTION = re.compile(r"\b(?:[DE]-\d{3}|T\d+\.\d+)\b")
RECORDS = {"docs/decisions.md": "D", "docs/errors.md": "E"}


def headings(page: Path) -> set[str]:
    """The addresses of the headings of a page, as GitHub writes them."""
    seen: Counter[str] = Counter()
    addresses = set()
    for title in re.findall(r"^#+ (.+?)\s*$", FENCE.sub("", page.read_text()), re.MULTILINE):
        address = re.sub(r"[^\w\- ]", "", title.lower()).replace(" ", "-")
        addresses.add(f"{address}-{seen[address]}" if seen[address] else address)
        seen[address] += 1
    return addresses


# T1.13
def test_every_link_between_documents_arrives() -> None:
    broken = []
    for name in repository_files():
        if not name.endswith(".md"):
            continue
        for link in LINK.findall(FENCE.sub("", (ROOT / name).read_text())):
            path, _, heading = link.partition("#")
            page = (ROOT / name).parent / path if path else ROOT / name
            arrives = page.exists() and (not heading or heading in headings(page))
            if not arrives:
                broken.append(f"{name}: {link}")
    assert not broken, f"these links go nowhere: {broken}"


# T1.13
def test_every_record_is_in_its_index_and_the_other_way_round() -> None:
    for name, letter in RECORDS.items():
        text = (ROOT / name).read_text()
        index = re.findall(rf"^\| \[?({letter}-\d+)", text, re.MULTILINE)
        records = re.findall(rf"^## ({letter}-\d+)\. ", text, re.MULTILINE)
        assert records, f"{name} has no records like `## {letter}-001. Title`"
        assert len(set(records)) == len(records), f"a number is used twice in {name}"
        assert sorted(index) == sorted(records), (
            f"{name}: only in the index {sorted(set(index) - set(records))}, "
            f"only as a record {sorted(set(records) - set(index))}"
        )


# T1.13
def test_every_number_that_is_mentioned_exists() -> None:
    known = set(re.findall(r"^\| (T\d+\.\d+) \|", (ROOT / "docs/tests.md").read_text(), re.M))
    for name, letter in RECORDS.items():
        known |= set(re.findall(rf"^## ({letter}-\d+)\. ", (ROOT / name).read_text(), re.M))
    unknown = []
    for name in repository_files():
        try:
            text = (ROOT / name).read_text()
        except UnicodeDecodeError:
            continue  # not a text
        unknown += [f"{name}: {number}" for number in set(MENTION.findall(text)) - known]
    assert not unknown, f"these numbers do not exist: {sorted(unknown)}"
