"""Draws the tenders whose documents are downloaded to examine the agents (D-028).

Two groups: `test`, for the exam, and `automatic`, whose fields are checked by a program (D-010).
Each kind of buyer has the share that it has among all the computing tenders, and no buyer is
repeated, not even with the tenders that were already saved. Of many draws it keeps the one that is
closest to the real shares of procedure and size.

Usage: python -m evaluation.choose STORE/state FOLDER_OF_DOCUMENTS evaluation/tenders.csv
"""

import csv
import random
import sys
from collections import Counter
from collections.abc import Hashable, Iterable
from dataclasses import dataclass
from pathlib import Path

from tender_agents.documents import SITE, read_register
from tender_agents.past import open_past

SEED = 20261222
DRAWS = 2000
TEST, AUTOMATIC = 20, 200
START = "2024-12-01"  # older documents are refused to programs (E-001)
# Late enough to be after everything that the price model learns from, and already awarded.
EXAM = ("2026-06-01", "2026-10-01")
PAPERS = ("administrative", "technical")
KINDS = {"3": "local", "6": "state bodies", "1": "state", "2": "regional", "7": "public bodies"}

TENDERS = """
SELECT tender, known_from, known_from >= $from AND known_from < $until
        AND tender IN (SELECT tender FROM awards WHERE code IN ('8', '9')) AS exam,
    coalesce(buyer_nif, buyer_name) AS buyer, buyer_type, procedure, budget
FROM published
WHERE known_from >= $start AND substr(cpv[1], 1, 2) IN ('48', '72')
    AND procedure IN ('1', '9') AND system = $system"""
DOCUMENTS = """
SELECT tender, known_from, documents FROM tenders
WHERE known_from >= $start AND substr(cpv[1], 1, 2) IN ('48', '72') AND state = 'PUB'"""


@dataclass(frozen=True)
class Tender:
    tender: int
    published: str
    exam: bool
    buyer: str
    kind: str
    look: tuple[str, int]  # the procedure and the size
    documents: tuple[tuple[str, str, str], ...]  # kind, address and hash


def share_out(places: int, sizes: Counter[Hashable]) -> dict[Hashable, int]:
    """Whole places in proportion to the sizes. The largest remainders get the last ones."""
    exact = {name: places * size / sizes.total() for name, size in sizes.items()}
    given = {name: int(share) for name, share in exact.items()}
    rest = sorted(exact, key=lambda name: (given[name] - exact[name], str(name)))
    for name in rest[: places - sum(given.values())]:
        given[name] += 1
    return given


def draw(
    candidates: list[Tender], everyone: list[Tender], places: int, used: set[str]
) -> list[Tender]:
    """The best of many draws, with the shares of `everyone` and without the buyers in `used`."""
    quota = share_out(places, Counter(tender.kind for tender in everyone))
    looks = Counter(tender.look for tender in everyone)
    ideal = {look: places * size / looks.total() for look, size in looks.items()}
    dice = random.Random(SEED)  # noqa: S311 not a secret: anyone can repeat it
    best: list[Tender] = []
    least = float("inf")
    for _ in range(DRAWS):
        order = dice.sample(candidates, len(candidates))
        left, buyers, chosen = Counter(quota), set(used), list[Tender]()
        for tender in order:
            if left[tender.kind] > 0 and tender.buyer not in buyers:
                left[tender.kind] -= 1
                buyers.add(tender.buyer)
                chosen.append(tender)
                if len(chosen) == places:
                    break
        found = Counter(tender.look for tender in chosen)
        distance = sum(abs(found[look] - share) for look, share in ideal.items())
        if len(chosen) == places and distance < least:
            best, least = chosen, distance
    if not best:
        raise ValueError(f"no draw could fill the {places} places")
    return best


def candidates(store: Path, system: str = "0") -> list[Tender]:
    """The computing tenders with both documents in PDF and in the address that works.

    `system` is 0 for a normal contract and 1 to set up a framework agreement.
    """
    db = open_past(store)
    db.execute("SET memory_limit = '8GB'")
    papers = {
        (tender, moment): {
            paper["kind"]: (paper["address"], paper["hash"])
            for paper in documents
            if paper["address"].startswith(SITE) and paper["name"].lower().endswith(".pdf")
        }
        for tender, moment, documents in db.execute(DOCUMENTS, {"start": START}).fetchall()
    }
    conditions = {"start": START, "from": EXAM[0], "until": EXAM[1], "system": system}
    found = []
    for tender, moment, exam, buyer, kind, procedure, budget in db.execute(
        TENDERS, conditions
    ).fetchall():
        papers_now = papers[tender, moment]
        both = {name: papers_now[name] for name in PAPERS if name in papers_now}
        if len({digest for _, digest in both.values()}) == 2 and budget:
            size = (budget >= 30_000) + (budget >= 140_000)
            found.append(
                Tender(
                    tender,
                    moment.date().isoformat(),
                    exam,
                    buyer,
                    KINDS.get(kind, "others"),
                    (procedure, size),
                    tuple((name, *both[name]) for name in both),
                )
            )
    return sorted(found, key=lambda tender: tender.tender)


def choose(everyone: list[Tender], saved: set[int]) -> dict[str, list[Tender]]:
    used = {tender.buyer for tender in everyone if tender.tender in saved}
    test = draw([tender for tender in everyone if tender.exam], everyone, TEST, used)
    used |= {tender.buyer for tender in test}
    return {"test": test, "automatic": draw(everyone, everyone, AUTOMATIC, used)}


def write(file: Path, groups: dict[str, list[Tender]], *, more: bool = False) -> None:
    with file.open("a" if more else "w", newline="") as text:
        writer = csv.writer(text, lineterminator="\n")
        if not more:
            writer.writerow(["tender", "group", "published", "kind", "address", "hash"])
        for group, tenders in groups.items():
            for tender in tenders:
                for kind, address, digest in tender.documents:
                    writer.writerow([tender.tender, group, tender.published, kind, address, digest])


def shares(tenders: Iterable[Tender], field: str) -> str:
    counts = Counter(getattr(tender, field) for tender in tenders)
    return ", ".join(
        f"{name} {100 * n / counts.total():.0f} %" for name, n in sorted(counts.items())
    )


if __name__ == "__main__":
    store, folder, out = map(Path, sys.argv[1:])
    all_of_them = candidates(store)
    groups = choose(all_of_them, {line.tender for line in read_register(folder)})
    write(out, groups)
    for name, tenders in {"all": all_of_them, **groups}.items():
        print(f"{name}: {len(tenders)} tenders")
        print("  ", shares(tenders, "kind"))
        print("  ", shares(tenders, "look"))
