"""What a company had won at each moment, as the public records say it."""

import json
from datetime import UTC, date, datetime, timedelta
from pathlib import Path
from types import ModuleType
from typing import Any

import pytest

from evaluation import companies as cases
from tender_agents import past
from tender_agents.company import is_company
from tender_agents.past import contracts_at, open_past
from tests.ingest.conftest import MONTHS, arrival, load_pages

PAGES = sorted((MONTHS / "company").glob("*/*.atom"))
MOMENTS = sorted({arrival(page) for page in PAGES})

EVERIS, ITS_VENTURE = "B82387770", "U90414087"
INETUM = "A28855260"

type Contract = dict[str, Any]


@pytest.fixture(scope="module")
def store(tiny_months: None, tmp_path_factory: pytest.TempPathFactory) -> Path:
    return load_pages(PAGES, tmp_path_factory.mktemp("company") / "store")


@pytest.fixture(scope="module")
def companies(store: Path) -> list[str]:
    """Every company that ever appears in these records, also the ones that were corrected."""
    with open_past(store) as db:
        found = db.execute("SELECT DISTINCT unnest(winners).nif AS nif FROM awards ORDER BY nif")
        return [nif for (nif,) in found.fetchall()]


def won(store: Path, companies: list[str], moment: datetime) -> dict[str, list[Contract]]:
    with open_past(store) as db:
        return {nif: contracts_at(db, nif, moment) for nif in companies}


# T2.19
def test_no_contract_comes_from_the_future(
    store: Path, companies: list[str], tmp_path: Path
) -> None:
    """The files arrive one by one, as they did. All the data must say the same about each day."""
    assert len(companies) == 17
    then = tmp_path / "store"
    for moment in MOMENTS:
        just_before = moment - timedelta(microseconds=1)
        if then.exists():
            before = won(then, companies, just_before)
            assert won(store, companies, just_before) == before, f"before {moment}"
        now = [p for p in PAGES if arrival(p) <= moment]
        load_pages(now, then, sorted({p.parent.name for p in now if arrival(p) == moment}))
        assert won(store, companies, moment) == won(then, companies, moment), f"at {moment}"


# T2.19
def test_an_award_counts_until_the_day_it_is_withdrawn(store: Path) -> None:
    awarded = datetime(2025, 5, 19, 16, 24, 26, 24000, UTC)
    withdrawn = datetime(2026, 5, 6, 18, 16, 45, 251000, UTC)
    second = timedelta(seconds=1)
    counted = {
        moment: [
            (c["awarded"], c["exact_date"], c["price"], c["framework"])
            for c in won(store, [INETUM], moment)[INETUM]
        ]
        for moment in (awarded - second, awarded, withdrawn - second, withdrawn)
    }
    # It was done under a framework agreement, so it is work, and not the agreement itself.
    contract = (date(2025, 5, 19), True, 46080, False)
    assert list(counted.values()) == [[], [contract], [contract], []]


# T2.20
def test_each_contract_is_counted_well(store: Path, companies: list[str]) -> None:
    """The values were read by hand in the original records."""
    found = won(store, companies, MOMENTS[-1])
    counted = {
        nif: [
            (c["awarded"], c["exact_date"], c["cpv"], c["price"], c["framework"], c["days"])
            for c in rows
        ]
        for nif, rows in found.items()
        if rows
    }
    # Its last record gives the first and the last day, and not the length.
    framework = [(date(2024, 5, 18), False, ["72200000"], 121100, True, 365)]
    assert counted == {
        # Loudspeakers for the beaches, and cabins for the lifeguards: a lot for each company.
        "B30665400": [(date(2025, 9, 18), True, ["48952000", "51100000"], 58815.19, False, 60)],
        "B72226020": [(date(2025, 9, 18), True, ["44211100", "39100000"], 66750, False, 60)],
        # The record repeats the award. It does not say if it belongs to a framework agreement.
        "A08480519": [(date(2020, 2, 18), True, ["72000000"], 79541, None, 183)],
        # The record also has the vote of the board, before the award, with a price of zero.
        "A35038900": [(date(2019, 10, 21), True, ["45316100"], 62851.11, None, 13)],
        # A framework agreement gives each of the three the same maximum, and it is not work.
        **dict.fromkeys(("B95745592", "B99418956", "B67220160"), framework),
        # The record says the year 0024.
        "A50878842": [(date(2024, 7, 17), True, ["72267000"], 42890.05, False, 365)],
        # It has no date. It was known in 2022, and it came again two years later.
        "B59383596": [(date(2022, 3, 26), False, ["72267000"], 2900, False, 365)],
        # The records say 2029 and 1926.
        "B61622262": [(date(2023, 12, 13), False, ["79212000"], 21500, False, 365)],
        "A87385092": [(date(2026, 8, 3), False, ["66171000"], 50000, False, 30)],
        # The record has the award twice: with a filler, and with the number of the joint venture.
        "U01686161": [(date(2020, 9, 22), True, ["45233000"], 8471400.61, False, 1126)],
        ITS_VENTURE: [(date(2019, 4, 5), False, ["72610000"], 168290.79, None, 731)],
    }
    [cabins] = found["B72226020"]
    assert cabins["lots"] == [
        "Suministro e instalación de tres módulos prefabricados para socorrismo"
    ]
    assert cabins["buyer_name"] == "Junta de Gobierno del Ayuntamiento de San Pedro del Pinatar"


# T2.21
def test_what_is_not_known_is_not_made_up(store: Path) -> None:
    corrected = datetime(2019, 4, 5, 1, 8, 20, 942000, UTC)
    before = won(store, [EVERIS, ITS_VENTURE], corrected - timedelta(seconds=1))
    after = won(store, [EVERIS, ITS_VENTURE], corrected)
    # The buyer wrote the name of one of the partners, and then the one of the joint venture.
    assert [c["price"] for c in before[EVERIS]] == [168290.79]
    assert before[ITS_VENTURE] == []
    assert after[EVERIS] == []
    assert [c["price"] for c in after[ITS_VENTURE]] == [168290.79]
    # A company without public contracts has an empty list. It is not an error, and not a "no".
    assert won(store, ["B12345674"], corrected) == {"B12345674": []}


# T2.21
@pytest.mark.parametrize("filler", ["U00000005", "B88888888"])
def test_a_number_that_is_only_filler_is_not_a_company(
    store: Path, companies: list[str], filler: str
) -> None:
    """Many joint ventures share these numbers, and one would get the contracts of the others."""
    assert filler in companies
    assert won(store, [filler], MOMENTS[-1]) == {filler: []}


# T4.34
def test_the_file_of_the_companies_has_what_was_known_when_the_tender_was_published(
    tiny_months: None, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """9297953 has three lots, two companies that won and another winner without a number."""
    factory, winners = "9297953", ["A79153920", "B84043470"]
    load_pages(sorted((MONTHS / "past").glob("*/*.atom")), tmp_path / "state")
    load_pages(PAGES, tmp_path / "regions")
    (tmp_path / "practice.txt").write_text(factory)
    monkeypatch.setattr(cases, "PRACTICE", tmp_path / "practice.txt")
    order = [str(tmp_path), str(tmp_path / "cases.json")]
    cases.main(order)
    [(number, case)] = cases.read_cases(tmp_path / "cases.json").items()
    assert (number, case.tender.day, case.tender.days) == (factory, date(2022, 2, 14), 304)
    with open_past(tmp_path / "state") as db:
        after = {nif: contracts_at(db, nif, datetime(2027, 1, 1, tzinfo=UTC)) for nif in winners}
    # The award of this same tender came later: with it, the company would always have the work.
    assert case.companies == {nif: [] for nif in winners}
    assert {str(one["tender"]) for rows in after.values() for one in rows} == {factory}

    # With contracts of another company, to see that both stores are asked about the same day.
    def everis(db: Any, nif: str, moment: datetime) -> list[Contract]:
        assert (nif in winners, moment.date()) == (True, date(2022, 2, 14))
        return contracts_at(db, ITS_VENTURE, moment)

    monkeypatch.setattr(cases, "contracts_at", everis)
    cases.main(order)
    found = cases.read_cases(tmp_path / "cases.json")[factory].companies
    assert [[c["awarded"] for c in rows] for rows in found.values()] == [[date(2019, 4, 5)]] * 2


# T5.21
def test_the_file_of_the_rehearsal_has_only_its_tenders(
    tiny_months: None, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    load_pages(sorted((MONTHS / "past").glob("*/*.atom")), tmp_path / "state")
    load_pages(PAGES, tmp_path / "regions")
    (tmp_path / "practice.txt").write_text("18849016")
    (tmp_path / "rehearsal").mkdir()
    (tmp_path / "rehearsal/9297953.json").write_text("{}")
    monkeypatch.setattr(cases, "PRACTICE", tmp_path / "practice.txt")
    monkeypatch.setattr(cases, "REHEARSAL", tmp_path / "rehearsal")
    order = [str(tmp_path), str(tmp_path / "cases.json")]
    for option, tender in (([], "18849016"), (["--rehearsal"], "9297953")):
        cases.main([*order, *option])
        assert [*cases.read_cases(tmp_path / "cases.json")] == [tender]
    with pytest.raises(SystemExit):
        cases.main([*order, "--rehearsal", "--excluded"])


# T4.34
def test_the_file_says_what_each_lot_is_about(
    tiny_months: None, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The lots of 18849016 came in its second announcement, four weeks later. The ones of 9297953
    came with its award, when nobody could bid any more."""
    load_pages(sorted((MONTHS / "past").glob("*/*.atom")), tmp_path / "state")
    load_pages(PAGES, tmp_path / "regions")
    (tmp_path / "practice.txt").write_text("18849016 9297953")
    monkeypatch.setattr(cases, "PRACTICE", tmp_path / "practice.txt")
    cases.main([str(tmp_path), str(tmp_path / "cases.json")])
    found = {n: case.tender for n, case in cases.read_cases(tmp_path / "cases.json").items()}
    assert found["18849016"].day == date(2026, 1, 19)
    assert found["18849016"].lots == {"1": "Lote nº1", "2": "Lote nº2"}
    assert found["9297953"].lots == {}


# T4.34
@pytest.mark.parametrize("program", [cases, past], ids=lambda program: program.__name__)
def test_a_file_of_another_version_of_the_programs_is_refused(
    program: ModuleType, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The practice was measured once with an old file, without the length of 1,506 contracts."""
    file, copy = tmp_path / "cases.json", tmp_path / "changed.py"
    file.write_text(json.dumps({"made by": cases.made_by(), "cases": []}))
    assert cases.read_cases(file) == {}
    copy.write_bytes(Path(str(program.__file__)).read_bytes() + b"# another line")
    monkeypatch.setattr(program, "__file__", str(copy))
    for old in (file.read_text(), "[]"):  # a list is what the first files were
        file.write_text(old)
        with pytest.raises(ValueError, match="make it again"):
            cases.read_cases(file)


# T4.34
def test_every_excluded_company_is_in_the_file_with_its_contracts(
    tiny_months: None, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Two of the same tender, and one that has never won a contract, so its number is not known."""
    factory = "9297953"
    names = [ITS_VENTURE, "A company without a number"]
    load_pages(sorted((MONTHS / "past").glob("*/*.atom")), tmp_path / "state")
    load_pages(PAGES, tmp_path / "regions")
    why = {"missing": "experience", "why": "why", "source": "source"}
    excluded = [{"tender": factory, "company": name, **why} for name in names]
    (tmp_path / "excluded.json").write_text(json.dumps(excluded))
    monkeypatch.setattr(cases, "EXCLUDED", tmp_path / "excluded.json")
    cases.main([str(tmp_path), str(tmp_path / "cases.json"), "--excluded"])
    [(number, case)] = cases.read_cases(tmp_path / "cases.json").items()
    assert (number, list(case.companies)) == (factory, names)
    assert {name: bool(rows) for name, rows in case.companies.items()} == dict(
        zip(names, (True, False), strict=True)
    )


# T4.34
@pytest.mark.parametrize(
    "number", ["12345678A", "X1234567A", "****1234*", "", "B1234567", "ESB82387770", "B88888888"]
)
def test_a_person_is_not_a_company(number: str) -> None:
    assert not is_company(number)
    assert is_company(EVERIS)


# T4.34
def test_the_winner_is_the_company_of_the_last_record(store: Path) -> None:
    with open_past(store) as db:
        assert cases.winners(db, 2354200) == [ITS_VENTURE]  # it was corrected, and it was Everis
        assert cases.winners(db, 4475989) == ["U01686161"]  # it also came with a filler
        assert cases.winners(db, 17494259) == ["B30665400", "B72226020"]
