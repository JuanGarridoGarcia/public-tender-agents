"""Nobody sees the future: what the model and the tools can read about each moment."""

import ast
import shutil
import zipfile
from collections.abc import Iterable, Iterator
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import duckdb
import pytest

from tender_agents.past import LOTS_SINCE, open_past, tender_at
from tender_agents.store import load_month
from tests.ingest.conftest import MONTHS
from tests.repository.files import ROOT

ADOBE = 20417387  # the first version is missing, and one from the past brought the award (E-013)
FACTORY = 9297953  # it has three lots, and the first version did not say it
CAMPAIGN = 7750536  # one file brought it both open and awarded
HELPLINE = 5603539  # published again four months after its award was known
SCHOOL = 9105488  # nobody won it, and it was published again
PAINTS = 10875879  # one of the first with its lots from the start
SERVERS = 6960404  # its two lots appeared one by one, as each was awarded
COURT = 18812355  # it was closed by mistake and opened again
VEHICLES = 18849016  # its lots came later too, but when the platform already gave them
HOUSE = 19957503  # the platform took it off after a day
COOLING = 20697652  # published with a budget of 1,211,359 €, corrected before the next file
DEMOLITION = 19965524  # announced, and not open yet

PAGES = sorted((MONTHS / "past").glob("*/*.atom"))
ANSWERS = ("price", "bids", "lowest_bid", "highest_bid", "winners", "award_date", "code")


def arrival(page: Path) -> datetime:
    """When a file was made. It is the only clock that counts (D-025)."""
    text = page.read_text()
    written = text[text.index("<updated>") + 9 : text.index("</updated>")]
    return datetime.fromisoformat(written).astimezone(UTC)


MOMENTS = sorted({arrival(page) for page in PAGES})


def load(pages: Iterable[Path], store: Path, months: list[str] | None = None) -> Path:
    pages = list(pages)
    for month in months or sorted({page.parent.name for page in pages}):
        file = store.with_name("originals") / f"{month}.zip"
        file.parent.mkdir(exist_ok=True)
        with zipfile.ZipFile(file, "w") as z:
            for page in pages:
                if page.parent.name == month:
                    z.write(page, page.name)
        load_month(file, store)
    return store


@pytest.fixture(autouse=True, scope="module")
def tiny_months() -> Iterator[None]:
    """These months have one or two tenders, so comparing them says nothing (T2.7 does it)."""
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr("tender_agents.store.check", lambda *_: ([], []))
        yield


@pytest.fixture(scope="module")
def store(tmp_path_factory: pytest.TempPathFactory) -> Path:
    return load(PAGES, tmp_path_factory.mktemp("past") / "store")


def ask(store: Path, question: str, *values: object) -> list[tuple[Any, ...]]:
    with open_past(store) as db:
        return db.execute(question, values).fetchall()


def known(store: Path, moment: datetime) -> dict[str, list[tuple[Any, ...]]]:
    """All that can be known at a moment, except the lots that are copied on purpose (T2.12)."""
    now = "known_from <= $1 AND $1 < known_until"
    questions = {
        "tenders": f"SELECT * EXCLUDE known_until FROM tenders WHERE {now}",
        "awards": f"SELECT * EXCLUDE known_until FROM awards WHERE {now}",
        "published": "SELECT * EXCLUDE (lots, lots_from_later), if(lots_from_later, [], lots)"
        " FROM published WHERE known_from <= $1",
    }
    with open_past(store) as db:
        return {
            table: db.execute(f"{question} ORDER BY ALL", [moment]).fetchall()
            for table, question in questions.items()
        }


# T2.10
def test_the_past_is_the_same_with_and_without_the_future(store: Path, tmp_path: Path) -> None:
    """The files arrive one by one, as they did. All the data must say the same about each day."""
    then = tmp_path / "store"
    for moment in MOMENTS:
        just_before = moment - timedelta(microseconds=1)
        if then.exists():
            assert known(store, just_before) == known(then, just_before), f"before {moment}"
        now = [p for p in PAGES if arrival(p) <= moment]
        load(now, then, sorted({p.parent.name for p in now if arrival(p) == moment}))
        assert known(store, moment) == known(then, moment), f"at {moment}"


# T2.10
def test_an_award_cannot_be_seen_before_it_arrives(store: Path) -> None:
    arrived = datetime(2026, 9, 23, 7, 27, 41, 388000, UTC)
    with open_past(store) as db:
        # The record says that it is of 1 September, and it has the award of the 22nd.
        assert tender_at(db, ADOBE, datetime(2026, 9, 2, tzinfo=UTC)) is None
        before = tender_at(db, ADOBE, arrived - timedelta(seconds=1))
        after = tender_at(db, ADOBE, arrived)
    assert before
    assert (before["state"], before["budget"]) == ("EV", 6158.35)
    assert after
    assert after["state"] == "ADJ"
    first = "SELECT min(known_from), any_value(price) FROM awards WHERE tender = ?"
    assert ask(store, first, ADOBE) == [(arrived, 5555.5)]
    # Three files repeat the award, and at any moment it counts once.
    now = known(store, MOMENTS[-1])["awards"]
    assert len([award for award in now if award[0] == ADOBE]) == 1


# T2.10
def test_only_what_could_be_decided_is_published(store: Path) -> None:
    published = {t for (t,) in ask(store, "SELECT tender FROM published")}
    # The two tenders that were opened again are there. The two with an award that was already
    # known are not, and neither is the one that is only announced.
    assert published == {SERVERS, FACTORY, SCHOOL, PAINTS, COURT, VEHICLES, HOUSE, COOLING}
    # Both budgets came in the same file, so only the corrected one was ever known.
    budgets = "SELECT budget FROM {} WHERE tender = ?"
    for table in ("tenders", "published"):
        assert ask(store, budgets.format(table), COOLING) == [(12113.59,)]
    withdrawn = datetime(2026, 7, 1, 18, 34, 40, 52000, UTC)
    with open_past(store) as db:
        assert tender_at(db, HOUSE, withdrawn - timedelta(seconds=1))
        assert tender_at(db, HOUSE, withdrawn) is None
        assert tender_at(db, CAMPAIGN, datetime(2021, 6, 22, tzinfo=UTC))
        announced = tender_at(db, DEMOLITION, withdrawn)
    assert announced
    assert announced["state"] == "PRE"


# T2.11
def test_only_the_allowed_fields_are_shown(store: Path, tmp_path: Path) -> None:
    allowed = {
        *("tender", "known_from", "lots", "documents", "state", "file_number", "title", "cpv"),
        *("budget", "region", "contract_type", "contract_subtype", "estimated_value", "duration"),
        *("duration_unit", "start_date", "end_date", "buyer_name", "buyer_dir3", "buyer_nif"),
        *("buyer_type", "procedure", "system", "over_threshold", "legislation", "funding"),
        *("urgency", "deadline_date", "deadline_time", "criteria", "technical_solvency"),
        "financial_solvency",
    }
    # A field that the reader starts to keep tomorrow.
    later = shutil.copytree(store, tmp_path / "store")
    for table in ("versions", "lots", "documents"):
        for file in later.glob(f"*/{table}.parquet"):
            new = f"COPY (SELECT *, 5555.5 AS news FROM '{file}') TO '{file}.new' (FORMAT parquet)"
            duckdb.sql(new)
            Path(f"{file}.new").rename(file)
    with open_past(later) as db:
        shown = {
            table: dict(
                db.execute(f"SELECT column_name, column_type FROM (DESCRIBE {table})").fetchall()
            )
            for table in ("tenders", "published")
        }
        seen = tender_at(db, FACTORY, datetime(2022, 5, 1, tzinfo=UTC))
    assert shown["tenders"].keys() == allowed | {"known_until"}
    assert shown["published"].keys() == allowed | {"lots_from_later"}
    assert seen
    assert seen.keys() == allowed - {"known_from"}
    assert {key for paper in seen["documents"] for key in paper} == {
        "kind",
        "name",
        "address",
        "hash",
    }
    inside = " ".join([*shown["tenders"].values(), *shown["published"].values()])
    assert not [word for word in (*ANSWERS, "news") if word in inside]


# T2.11
def test_nobody_reads_the_store_in_another_way() -> None:
    """The tables of the store have the answers, so only the ones that load and check use them."""
    allowed = {"store.py", "past.py", "checks.py", "ingest.py"}
    wrong = []
    for file in (ROOT / "src").rglob("*.py"):
        if file.name in allowed:
            continue
        for node in ast.walk(ast.parse(file.read_text())):
            names = (
                [a.name for a in getattr(node, "names", [])]
                if isinstance(node, ast.Import | ast.ImportFrom)
                else []
            )
            module = getattr(node, "module", "") or ""
            if any("tender_agents.store" in f"{module}.{n}" for n in names) or "duckdb" in (
                module.split(".")[0],
                *(n.split(".")[0] for n in names),
            ):
                wrong.append(f"{file.name}:{getattr(node, 'lineno', 0)}")
    assert not wrong, f"{wrong} read the store: use tender_agents.past, which hides the future"


# T2.12
def test_lots_are_copied_only_when_the_platform_did_not_give_them(store: Path) -> None:
    question = "SELECT tender, lots, lots_from_later, known_from FROM published"
    found = {tender: rest for tender, *rest in ask(store, question)}
    lots, copied, known_from = found[FACTORY]
    assert copied
    assert known_from == datetime(2022, 2, 14, 14, 0, 22, 456000, UTC)
    assert [lot["lot"] for lot in lots] == ["1", "2", "3"]
    assert sum(lot["budget"] for lot in lots) == pytest.approx(3_300_000)
    assert all(
        lot.keys() == {"lot", "title", "cpv", "budget", "region", "criteria"} for lot in lots
    )
    # All the lots, and not only the first one that was awarded.
    lots, copied, _ = found[SERVERS]
    assert copied
    assert {lot["budget"] for lot in lots} == {2978.1, 5508}
    # Only what is published is completed. What was known that day stays as it was.
    with open_past(store) as db:
        that_day = tender_at(db, FACTORY, known_from)
    assert that_day
    assert that_day["lots"] == []
    # These lots came later as well, but in 2026 that means that the buyer added them.
    assert found[VEHICLES][:2] == [[], False]
    assert found[VEHICLES][2] > datetime.fromisoformat(LOTS_SINCE).replace(tzinfo=UTC)
    assert len(found[PAINTS][0]) == 2
    assert [found[t][1] for t in (PAINTS, SCHOOL, COURT, HOUSE)] == [False] * 4


# T2.13
def test_the_order_of_the_load_changes_nothing(store: Path, tmp_path: Path) -> None:
    months = sorted({page.parent.name for page in PAGES}, reverse=True)
    again = load(PAGES, tmp_path / "store", [*months, months[0], months[-1]])
    for table in ("tenders", "awards", "published"):
        question = f"SELECT * FROM {table} ORDER BY ALL"
        assert ask(again, question) == ask(store, question)
        assert ask(store, question), f"{table} is empty"
