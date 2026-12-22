"""What refuses a month and what is only marked (D-024)."""

import json
import re
import shutil
from pathlib import Path
from typing import Any

import pytest

from tender_agents import ingest
from tender_agents.checks import PROBLEMS, Summary, closest, judge
from tender_agents.download import DATASETS
from tender_agents.placsp import FileError
from tender_agents.store import load_month
from tests.ingest.conftest import MONTHS, MakeMonth, write_zip
from tests.ingest.test_store import ask, everything

USUAL = [f"2026{n:02}" for n in range(5, 11)]
PRICES = (866.15, 8986.34, 51890, 98617.55, 106446.27, 287142, 526503.44, 7424212.11)
FAULTS = {
    "no weights": ({"cac:AwardingCriteria>": "cac:Other>"}, "versions.criteria fell"),
    "no budget": ({"cac:BudgetAmount>": "cac:Other>"}, "versions.budget fell"),
    "no documents": ({"DocumentReference>": "Other>"}, "documents per record fell"),
    "no company numbers": ({"cac:PartyIdentification>": "cac:Other>"}, "results.company fell"),
    "prices x 100": (
        {f">{price}<": f">{price * 100}<" for price in PRICES},
        "price over the budget",
    ),
    "a new state": ({'gc">RES</cbc-place-ext': 'gc">FIN</cbc-place-ext'}, "state FIN"),
}


@pytest.fixture(scope="module")
def usual(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """Six usual months. They are the same records with the names of other months."""
    folder = tmp_path_factory.mktemp("usual")
    for month in USUAL:
        load_month(write_zip(folder / f"{month}.zip"), folder / "store")
    return folder / "store"


@pytest.fixture
def store(usual: Path, tmp_path: Path) -> Path:
    return shutil.copytree(usual, tmp_path / "store")


# T2.7
@pytest.mark.parametrize("fault", list(FAULTS))
def test_a_broken_month_does_not_enter(fault: str, store: Path, tmp_path: Path) -> None:
    file = tmp_path / "202611.zip"
    load_month(write_zip(file), store)
    before = everything(store)
    changes, message = FAULTS[fault]
    with pytest.raises(FileError, match=message):
        load_month(write_zip(file, changes=changes), store)
    assert everything(store) == before


# T2.7
def test_a_strange_tender_does_not_stop_its_month(store: Path, tmp_path: Path) -> None:
    loaded = load_month(write_zip(tmp_path / "202611.zip", changes={">866.15<": ">0<"}), store)
    assert "price is zero in 10.0% of the records, usually 5.0%" in loaded.notices


# T2.7
def test_a_real_change_is_accepted_with_its_reason(
    store: Path,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.setitem(DATASETS, "state", "http://127.0.0.1:1/nobody-is-asked")
    changes, _ = FAULTS["a new state"]
    write_zip(tmp_path / "originals" / "state" / "202611.zip", changes=changes)
    store.rename(tmp_path / "state")
    order = ["202611", "--originals", str(tmp_path / "originals"), "--store", str(tmp_path)]
    assert ingest.main(order) == 1
    assert "state FIN" in capsys.readouterr().err
    assert ingest.main([*order, "--accept", "the platform has a new state"]) == 0
    assert "ACCEPTED, the platform has a new state" in capsys.readouterr().out


# T2.8
def test_each_strange_value_is_marked_and_nothing_else(
    make_month: MakeMonth, tmp_path: Path
) -> None:
    """Real tenders, read by hand on 22 December 2026. ../fixtures/README.md says what each has."""
    store = tmp_path / "store"
    for month in sorted(folder.name for folder in MONTHS.glob("20*")):
        load_month(make_month(month), store)
    marked: dict[int, set[str]] = {}
    for tender, problem in ask(store, "SELECT tender, problem FROM problems"):
        marked.setdefault(tender, set()).add(problem)
    assert marked == {
        20877030: {"budget is zero"},
        20593407: {"budget is zero"},
        20836596: {"estimated value under the budget"},
        20779925: {"weights do not add up to 100"},
        18848840: {"impossible deadline"},
        20897341: {"lots do not add up to the budget"},
        20934721: {"price is zero"},
        20877496: {"price over the budget"},
        # Under the budget of the tender, but over the one of its lot.
        20611690: {"price over the budget"},
        18570993: {"price under 1 % of the budget"},
        18670405: {"price outside the bids", "price over the budget"},
        19994393: {"price outside the bids"},
        19058758: {"price outside the bids", "lowest bid over the highest"},
        19763494: {"impossible award date"},
    }
    # The padel court has nothing strange. Nor has a contract of 2011 with news in 2026, a list of
    # suppliers that is open until 2040, or a tender with a price of 0 because nobody won it.
    clean = {t for (t,) in ask(store, "SELECT DISTINCT tender FROM versions")} - marked.keys()
    assert clean == {20139733, 20877184, 20827688, 20050284}
    # A strange value is marked, but it stays as the platform wrote it.
    assert ask(store, "SELECT price FROM results WHERE tender = 18670405") == [(49920,)]
    assert set().union(*marked.values()) == set(PROBLEMS), "a rule has no real example"


HISTORY = json.loads((MONTHS / "history.json").read_text())


def summary(records: int, fields: list[float], strange: list[float], codes: Any) -> Summary:
    named = dict(zip(HISTORY["fields"], fields, strict=True))
    return Summary(records, named, dict(zip(HISTORY["problems"], strange, strict=True)), codes)


def summaries(dataset: str) -> dict[str, Summary]:
    return {month: summary(*short) for month, short in HISTORY["months"][dataset].items()}


# T2.9
@pytest.mark.parametrize("dataset", ["state", "regions"])
def test_no_real_month_is_refused(dataset: str) -> None:
    months = summaries(dataset)
    assert len(months) == 107
    for name, month in months.items():
        faults, _ = judge(month, [months[m] for m in closest(name, months)])
        assert not faults, f"{name} would have been refused"


# T2.9
def test_a_real_month_that_is_broken_is_refused() -> None:
    months = summaries("state")
    around = [months[m] for m in closest("202611", months)]
    assert len(HISTORY["broken"]) == 13
    for way, short in HISTORY["broken"].items():
        faults, notices = judge(summary(*short), around)
        if way == "half of the records":
            # In April 2020 they really fell by more than half, so this can only be a notice.
            assert not faults
            assert any(re.match(r"\d+ records, usually", n) for n in notices)
        else:
            assert faults, f"{way}: nobody noticed"
