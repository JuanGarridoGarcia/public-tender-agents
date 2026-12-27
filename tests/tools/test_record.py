"""What the program asks about a tender: the contracts of a company, and the price (D-089)."""

from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, date, datetime
from pathlib import Path
from typing import Any

import pytest

from tender_agents.prices import prepare
from tender_agents.record import Record, record_for
from tender_agents.release import RECORDS
from tender_agents.tools import ToolError
from tests.ingest.conftest import arrival
from tests.tools.conftest import REGIONS, STATE, load, new_record

ESRI = "A28855260"
# Each one was published between an award and its correction, or just after an award.
TENDERS = (8027306, 16051904, 16559659, 17275270)
FIRST = 6142194  # published in 2020, before any version of the price model
FRAMEWORK = 15481118


def companies(record: Record) -> list[str]:
    found = set()
    for db in record._dbs:
        found |= {nif for (nif,) in db.execute("SELECT unnest(winners).nif FROM awards").fetchall()}
    return sorted(nif for nif in found if nif and nif[0].isalpha() and "00000" not in nif)


def contracts(record: Record, tender: int, asked: list[str]) -> dict[str, Any]:
    found: dict[str, Any] = {}
    for nif in asked:
        try:
            found[nif] = record.contracts(tender, nif)
        except ToolError:  # what a buyer writes when there is no number yet
            found[nif] = None
    return found


# T5.1
@pytest.mark.parametrize("tender", TENDERS)
def test_the_answer_is_the_same_with_and_without_the_future(
    tender: int, record: Record, models: Path, engine: Path, tmp_path: Path
) -> None:
    moment = record.published(tender)
    old = [[page for page in pages if arrival(page) <= moment] for pages in (STATE, REGIONS)]
    assert len(old[0]) < len(STATE)
    assert len(old[1]) < len(REGIONS)
    then = new_record(load(tmp_path, *old), models, engine)
    asked = companies(record)[::3]  # all of them take three times as long, and say the same
    known = contracts(then, tender, asked)
    assert contracts(record, tender, asked) == known
    assert then.published(tender) == moment
    assert record.price(tender) == then.price(tender)
    # What was already known is not lost: some companies had won something in each store.
    tenders = {one["tender"] for rows in known.values() for one in rows or ()}
    for pages in old:
        text = "".join(page.read_text() for page in pages)
        assert any(f"/{one}<" in text for one in tenders)


# T5.1
def test_what_was_known_that_day_is_given(record: Record) -> None:
    """The figures were read by hand in the original records."""
    # The day of the announcement, and not the one of its correction, on 5 August.
    assert record.published(8027306).date() == date(2021, 7, 28)
    assert record.contracts(16559659, "B30665400") == []  # it won in September 2025, months later
    [lights] = record.contracts(16559659, "A35038900")
    assert (lights["awarded"], lights["price"]) == (date(2019, 10, 21), 62851.11)


# T5.2
@pytest.mark.parametrize(
    ("tender", "version"), [(FIRST, None), (8027306, 1), (13943943, 1), (16051904, 2)]
)
def test_the_price_model_had_not_seen_the_tender(
    tender: int, version: int | None, record: Record, models: Path
) -> None:
    if version is None:
        with pytest.raises(ToolError, match="published before 2021-07-28"):
            record.price(tender)
        return
    [said] = record.price(tender)
    assert said["version"] == version
    assert said["range is right"] == (0.76 if version == 1 else None)
    assert 0 < said["single bid"] < 1
    assert 0 <= said["discount"]["low"] <= said["discount"]["middle"] <= said["discount"]["high"]


# T5.2
def test_the_versions_in_use_change_on_the_day_they_stopped_learning() -> None:
    days = {
        "2025-05-31T23:59:59": None,
        "2025-06-01T00:00:00": 2,
        "2026-11-30T23:59:59": 2,
        "2026-12-01T00:00:00": 3,
        "2030-01-01T00:00:00": 3,
    }
    found: dict[str, int | None] = {}
    for day in days:
        try:
            found[day] = record_for(datetime.fromisoformat(day).replace(tzinfo=UTC))["version"]
        except ToolError:
            found[day] = None
    assert found == days
    assert len(RECORDS) == 2


# T5.3
@pytest.mark.parametrize("tender", [0, -5, True, 2**70, 1.5, None, "20697894", "../../etc", 999])
def test_an_impossible_tender_is_explained(tender: Any, record: Record) -> None:
    for ask in (
        record.published,
        record.price,
        lambda one: record.contracts(one, ESRI),
    ):
        with pytest.raises(ToolError, match="20845616"):
            ask(tender)


# T5.3
def test_what_is_not_a_company_is_explained_and_not_repeated(record: Record) -> None:
    person = f"{12345678}Z"  # made up, and written so that it is not a whole number here
    for wrong in (person, person.lower(), "B88888888", "' OR 1=1 --", "", None, 5):
        with pytest.raises(ToolError, match="tax number of a company") as error:
            record.contracts(16559659, wrong)  # type: ignore[arg-type]
        if wrong:
            assert str(wrong) not in str(error.value)
    assert record.contracts(16559659, f" {ESRI.lower()} ") == record.contracts(16559659, ESRI)


# T5.3
def test_a_tender_without_forecast_is_explained(record: Record) -> None:
    with pytest.raises(ToolError, match="framework agreements"):
        record.price(FRAMEWORK)


# T5.4
def test_several_agents_can_ask_at_the_same_time(
    stores: Path, models: Path, engine: Path, record: Record, monkeypatch: pytest.MonkeyPatch
) -> None:
    jobs: list[tuple[str, tuple[Any, ...]]] = []
    for tender in TENDERS:
        jobs += [("price", (tender,)), ("published", (tender,))]
        jobs += [("contracts", (tender, nif)) for nif in ("A35038900", "A08480519")]
    alone = [getattr(record, name)(*asked) for name, asked in jobs]
    assert len({str(answer) for answer in alone}) > len(TENDERS) * 2
    prepared = []

    def prepare_once(db: Any) -> None:
        prepared.append(db)
        prepare(db)

    monkeypatch.setattr("tender_agents.record.prepare", prepare_once)
    new = new_record(stores, models, engine)
    with ThreadPoolExecutor(8) as pool:
        # Eight at once ask for the price before anything is ready.
        first = list(pool.map(new.price, [TENDERS[0]] * 8))
        together = list(pool.map(lambda job: getattr(new, job[0])(*job[1]), jobs * 2))
    assert first == [record.price(TENDERS[0])] * 8
    assert together == alone * 2
    # With the real store it takes several gigabytes, so twice at once would stop the machine.
    assert len(prepared) == 1
