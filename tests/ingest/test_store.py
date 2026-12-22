"""What is loaded, what is not, and what survives a failure."""

import re
import shutil
import subprocess
import sys
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pytest
from ci.recount import recount

from tender_agents.download import is_whole
from tender_agents.placsp import FileError, read_month
from tender_agents.store import TABLES, connect, load_month
from tests.ingest.conftest import MakeMonth

PADEL = 20139733  # sent twice with the same time and different content (E-013)
LIGHTS = 19994393  # Christmas lights of the ports of Palma and Alcudia, with two lots
FISH = 20593407  # the same entry is in September and in October


def ask(store: Path, question: str) -> list[tuple[Any, ...]]:
    with connect(store) as db:
        return db.execute(question).fetchall()


def everything(store: Path) -> dict[str, list[tuple[Any, ...]]]:
    return {table: ask(store, f"SELECT * FROM {table} ORDER BY ALL") for table in TABLES}


# T2.1
def test_a_month_loaded_twice_counts_once(make_month: MakeMonth, tmp_path: Path) -> None:
    store = tmp_path / "store"
    load_month(make_month("202609"), store)
    first = everything(store)
    assert all(first.values()), "a table is empty, so this test proves less than it says"
    load_month(make_month("202609"), store)
    assert everything(store) == first


# T2.1
def test_loading_again_brings_what_changed(make_month: MakeMonth, tmp_path: Path) -> None:
    store = tmp_path / "store"
    load_month(make_month("202609"), store)
    load_month(make_month("202609", {">GST26-0064<": ">GST26-0065<"}), store)
    question = f"SELECT file_number FROM versions WHERE tender = {LIGHTS}"
    assert ask(store, question) == [("GST26-0065",)]


# T2.1
def test_an_entry_in_two_months_counts_once(make_month: MakeMonth, tmp_path: Path) -> None:
    store = tmp_path / "store"
    # The later month goes first: the order of the load must not matter.
    for month in ("202610", "202609"):
        load_month(make_month(month), store)
    seen = datetime(2026, 9, 30, 18, 17, 47, 278000, UTC)
    question = f"SELECT seen_at FROM versions WHERE tender = {FISH}"
    assert ask(store, question) == [(seen,)]
    assert ask(store, f"SELECT count(*) FROM documents WHERE tender = {FISH}") == [(3,)]
    assert ask(store, "SELECT count(*) FROM deletions WHERE tender = 20570866") == [(1,)]


# T2.2
def test_two_contents_with_the_same_time_are_both_kept(
    make_month: MakeMonth, tmp_path: Path
) -> None:
    store = tmp_path / "store"
    load_month(make_month("202609"), store)
    rows = ask(
        store,
        f"SELECT updated, seen_at, state FROM versions WHERE tender = {PADEL} ORDER BY seen_at",
    )
    written = datetime(2026, 9, 1, 12, 54, 29, 136000, UTC)
    assert rows == [
        (written, datetime(2026, 9, 1, 18, 13, 32, 289000, UTC), "ADJ"),
        (written, datetime(2026, 9, 23, 19, 10, 8, 435000, UTC), "RES"),
    ]
    # Each result stays with its own version.
    codes = f"SELECT code FROM results WHERE tender = {PADEL} ORDER BY seen_at"
    assert ask(store, codes) == [("8",), ("9",)]


def damaged(whole: bytes) -> dict[str, bytes]:
    middle = len(whole) // 2
    return {
        "cut": whole[:middle],
        "one byte changed": whole[:middle] + bytes([whole[middle] ^ 255]) + whole[middle + 1 :],
        "a web page": b"<html><title>Request Rejected</title></html>",
        "empty": b"",
    }


# T2.3
@pytest.mark.parametrize("damage", list(damaged(b"any")))
def test_a_damaged_file_does_not_enter(damage: str, make_month: MakeMonth, tmp_path: Path) -> None:
    store = tmp_path / "store"
    file = make_month("202609")
    load_month(file, store)
    before = everything(store)
    file.write_bytes(damaged(file.read_bytes())[damage])
    with pytest.raises(FileError):
        load_month(file, store)
    assert everything(store) == before
    assert [f.name for f in store.iterdir()] == ["202609"]


# T2.3
@pytest.mark.parametrize(
    ("old", "new"),
    [
        ("GST26-0064</cbc:ContractFolderID>", "GST26-0064"),
        ("<updated>2026-09-01T14:54:29.136+02:00</updated>", ""),
        ("2026-09-01T14:54:29.136+02:00", "2026-09-01T14:54:29.136"),
        ("2026-09-01T14:54:29.136+02:00", "yesterday"),
        ("/20139733</id>", "/</id>"),
    ],
    ids=[
        "broken page",
        "entry without time",
        "time without zone",
        "not a time",
        "entry without number",
    ],
)
def test_a_month_with_one_bad_page_does_not_enter(
    old: str, new: str, make_month: MakeMonth, tmp_path: Path
) -> None:
    store = tmp_path / "store"
    load_month(make_month("202609"), store)
    before = everything(store)
    with pytest.raises(FileError):
        load_month(make_month("202609", {old: new}), store)
    assert everything(store) == before


# T2.3
def test_no_damaged_byte_goes_unnoticed(make_month: MakeMonth) -> None:
    """Some of them hid files, or stopped the program, instead of raising FileError (E-015)."""
    file = make_month("202609")
    whole, rows = file.read_bytes(), list(read_month(file))
    refused = 0
    # The index is at the end, and there every byte is tried.
    for place in [*range(0, len(whole), 50), *range(len(whole) - 500, len(whole))]:
        file.write_bytes(whole[:place] + bytes([whole[place] ^ 1]) + whole[place + 1 :])
        try:
            found = list(read_month(file))
        except FileError:
            refused += 1
            assert not is_whole(file)
        else:
            # Such as the dates of the files, which nobody uses.
            assert found == rows, f"the damage of byte {place} changed the data"
            assert is_whole(file)
    assert refused > 500


# The program dies, without time to clean, just before the step that it is told.
DIES = """
import os, sys
from pathlib import Path
from tender_agents.store import load_month

left = int(sys.argv[3])

def watch(event, arguments):
    global left
    if event in ("os.rename", "shutil.rmtree"):
        left -= 1
        if left == 0:
            os._exit(9)

sys.addaudithook(watch)
load_month(Path(sys.argv[1]), Path(sys.argv[2]))
"""


# T2.3
def test_a_month_survives_a_program_that_dies(make_month: MakeMonth, tmp_path: Path) -> None:
    question = f"SELECT file_number FROM versions WHERE tender = {LIGHTS}"
    old = make_month("202609")
    new = make_month("202609", {">GST26-0064<": ">GST26-0065<"}, "newer")
    seen = []
    for step in range(1, 20):
        store = tmp_path / f"store{step}"
        load_month(old, store)
        run = subprocess.run([sys.executable, "-c", DIES, str(new), str(store), str(step)])
        untouched = tmp_path / f"untouched{step}"
        shutil.copytree(store, untouched)
        seen.append(ask(store, question))
        assert len(ask(store, "SELECT * FROM versions")) == 4
        if run.returncode == 0:
            break
        assert run.returncode == 9
        # And the next load works as if nothing had happened, also if nobody read before it.
        load_month(new, untouched)
        assert ask(untouched, question) == [("GST26-0065",)]
        assert [f.name for f in untouched.iterdir()] == ["202609"], "a dead load left files behind"
    assert run.returncode == 0
    assert len(seen) > 2, "it did not die at any step, so this test proves nothing"
    assert set(map(tuple, seen)) == {(("GST26-0064",),), (("GST26-0065",),)}


# T2.5
def test_the_values_are_the_ones_of_the_record(make_month: MakeMonth, tmp_path: Path) -> None:
    """Read by hand in the file of the platform, on 22 December 2026."""
    store = tmp_path / "store"
    load_month(make_month("202609"), store)
    where = f"WHERE tender = {LIGHTS}"
    assert ask(
        store,
        "SELECT state, file_number, budget, estimated_value, cpv, duration, duration_unit,"
        ' buyer_name, buyer_nif, "procedure", deadline_date, contract_subtype, system,'
        f" over_threshold, legislation, funding FROM versions {where}",
    ) == [
        (
            "ADJ",
            "GST26-0064",
            651159.74,
            1953479.22,
            ["34991000"],
            12,
            "MON",
            "Presidencia de la Autoridad Portuaria de Baleares",
            "Q0767004E",
            "1",
            "2026-08-10",
            "2",
            "0",
            True,
            "3",
            "NO-EU",
        )
    ]
    assert ask(store, f"SELECT lot, budget FROM lots {where} ORDER BY lot") == [
        ("1", 450107.85),
        ("2", 201051.89),
    ]
    company = [{"nif": "A14099022", "name": "PORGESA SA", "scheme": "NIF"}]
    assert ask(
        store,
        "SELECT lots, code, award_date, bids, lowest_bid, highest_bid, price, winners"
        f" FROM results {where} ORDER BY lots",
    ) == [
        (["1"], "8", "2026-09-01", 3, 335613.15, 386577.74, 450107.85, company),
        (["2"], "8", "2026-09-01", 2, 153399.41, 183008.31, 201051.89, company),
    ]
    assert ask(store, f"SELECT kind, name FROM documents {where} ORDER BY ALL") == [
        ("additional", "GST260064 Modelo de proposicion economica Lote 1.xlsx"),
        ("additional", "GST260064 Modelo de proposicion economica Lote 2.xlsx"),
        ("additional", "GST260064deuc.pdf"),
        ("administrative", "GST260064 Pliego de Condiciones y CC.pdf"),
        ("technical", "GST260064 Pliego de Prescripciones Tecnicas.pdf"),
    ]
    # Its procedure says "open", but it is a contract under a framework agreement.
    framework = f'SELECT "procedure", system FROM versions WHERE tender = {FISH}'
    assert ask(store, framework) == [("1", "3")]
    weights = "SELECT criteria FROM versions WHERE state = 'RES' AND tender = "
    [(criteria,)] = ask(store, f"{weights}{PADEL}")
    assert {c["description"]: c["weight"] for c in criteria} == {
        "Precio": 94,
        "Ampliación del plazo de garantía": 6,
    }


# T2.5
def test_the_recount_of_a_month_notices_what_is_lost(make_month: MakeMonth, tmp_path: Path) -> None:
    file = make_month("202609")
    store = tmp_path / "store"
    load_month(file, store)
    assert recount(file, store / "202609") == []
    for lost in ("ProcurementProjectLot", "TenderResult", "LegalDocumentReference"):
        load_month(make_month("202609", {f"cac:{lost}>": f"cac:Other{lost}>"}, "without"), store)
        assert recount(file, store / "202609"), f"nobody noticed that {lost} is missing"
    load_month(make_month("202610"), store)
    difference = recount(file, store / "202610")[0]
    assert re.fullmatch(r"2 entries were lost and [1-9]\d* appeared", difference)


# T2.6
@pytest.mark.parametrize("label", ["NIF", "OTROS"])
@pytest.mark.parametrize("letter", ["", "X"], ids=["DNI", "NIE"])
def test_nothing_of_a_person_is_kept(
    letter: str, label: str, make_month: MakeMonth, tmp_path: Path
) -> None:
    """The person is made up: the number and the name of a real one cannot be published.

    Many companies come with the label "OTROS" instead of "NIF", and they are kept too.
    """
    number = f"{letter}1234567" + ("L" if letter else "8Z")
    name = "Persona Inventada Para Este Test"
    store = tmp_path / "store"
    changes = {
        ">B75705863<": f">{number}<",
        ">SIRIUS IRONWORKS INNOVACIONES SLU<": f">{name}<",
        "de Palma y Alcudia. Lote 1": f"de {number}. Lote 1",
        "pistas de pádel": f"pistas ({number})",
        ">Pliego administrativo.pdf<": f">{number} pliego.pdf<",
        ">P1939600A<": f">{number}<",
        'schemeName="NIF"': f'schemeName="{label}"',
    }
    load_month(make_month("202609", changes), store)
    kept = str(everything(store))
    assert number not in kept
    assert name not in kept
    # What is around stays, and so do the companies.
    assert "centro deportivo municipal Valdeluz" in kept
    assert "PORGESA SA" in kept
    assert "A14099022" in kept
    # That the winner was not a company is known, and the rest of the result is there.
    result = f"SELECT price, winners[1].nif FROM results WHERE tender = {PADEL} AND code = '8'"
    assert ask(store, result) == [(106446.27, None)]
