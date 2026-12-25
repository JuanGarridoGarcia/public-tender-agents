"""The limits of money hold whatever happens (D-019, E-010). The bill is the imitation's."""

import fcntl
import subprocess
import sys
import time
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

import pytest

from tender_agents.budget import Budget, LimitReachedError
from tender_agents.model import Model, ModelError
from tender_agents.pdf import read_pages
from tender_agents.settings import read_settings
from tests.client.imitation import MISSING, Imitation
from tests.repository.files import ROOT

NewModel = Callable[..., Model]

# Written here on purpose. A change needs a new decision, not only a new configuration.
REPORT_LIMIT = 0.10
# The longest of the 21 tenders of the audit, in characters.
LONGEST = 367_676


def longest_tender() -> str:
    """As long as the longest one, with the words of the only document that can be published."""
    text = "\n".join(read_pages(ROOT / "tests/fixtures/BOE-B-2026-41491.pdf"))
    return (text * (LONGEST // len(text) + 1))[:LONGEST]


def work(model: Model, document: str, turns: int) -> int:
    """An agent that sends everything again in each turn. Gives the turns it finished."""
    messages: list[dict[str, Any]] = [{"role": "user", "content": document}]
    for turn in range(turns):
        try:
            answer = model.ask(messages)
        except LimitReachedError:
            return turn
        messages += [answer.message, {"role": "user", "content": "Sigue."}]
    return turns


# T1.14
@pytest.mark.parametrize("document", ["short", "long"])
@pytest.mark.parametrize("busy", [False, True], ids=["", "with the backup"])
def test_a_report_in_a_loop_stops_at_its_limit(
    openrouter: Imitation, new_model: NewModel, document: str, busy: bool
) -> None:
    if busy:
        openrouter.always["primeintellect/flex"] = "busy"
    model = new_model()
    assert work(model, longest_tender() if document == "long" else "Hola", turns=500) < 500
    assert 0 < openrouter.bill <= REPORT_LIMIT
    assert model.budget.spent() == pytest.approx(openrouter.bill)


# T1.14
def test_a_loop_that_costs_almost_nothing_also_stops(
    openrouter: Imitation, new_model: NewModel
) -> None:
    openrouter.always["primeintellect/flex"] = {"usage.cost": 0.000001}
    openrouter.plan = ["busy"] * 3  # refused calls are not part of a loop
    model = new_model()
    for _ in range(40):
        model.ask([{"role": "user", "content": "Hola"}])
    with pytest.raises(LimitReachedError):
        model.ask([{"role": "user", "content": "Hola"}])


# T1.14
def test_two_programs_cannot_take_the_same_money(tmp_path: Path) -> None:
    # Letting them race finds the fault only half of the times, so the clash is built by hand:
    # another program has its turn on the accounts, and it takes the last money.
    ledger = tmp_path / "ledger.jsonl"
    budget = Budget(ledger, "report", 1.0, 40, round_limit=0.015)
    with ledger.open("a") as other, ThreadPoolExecutor(1) as reports:
        fcntl.flock(other, fcntl.LOCK_EX)
        second = reports.submit(budget.reserve, 0.01)
        time.sleep(0.2)
        assert not second.done(), "it did not wait for its turn"
        other.write('{"call": "first", "report": "other", "most": 0.01}\n')
        other.flush()
        fcntl.flock(other, fcntl.LOCK_UN)
        with pytest.raises(LimitReachedError):
            second.result(timeout=5)


# T1.14
def test_the_longest_tender_fits_on_the_worst_day(
    openrouter: Imitation, new_model: NewModel
) -> None:
    normal_rate = read_settings().routes[1:]
    model = new_model(routes=normal_rate)
    # Two readings, and each one can be asked again. This is double.
    assert work(model, longest_tender(), turns=8) == 8
    assert openrouter.bill > REPORT_LIMIT / 2, "this day was not bad enough to prove anything"


# T1.14
def test_a_round_holds_with_many_reports_at_once_and_after_a_restart(
    openrouter: Imitation, new_model: NewModel
) -> None:
    document = longest_tender()

    def report(number: int) -> int:
        return work(new_model(f"report {number}", round_limit=0.30), document, turns=20)

    with ThreadPoolExecutor(8) as reports:
        list(reports.map(report, range(8)))
    assert 0.20 < openrouter.bill <= 0.30
    # Everything is started again, as after a crash. What was spent is still spent.
    with ThreadPoolExecutor(8) as reports:
        list(reports.map(report, range(8, 16)))
    assert openrouter.bill <= 0.30


# T1.14
def test_a_report_that_reaches_its_limit_does_not_stop_the_others(new_model: NewModel) -> None:
    assert work(new_model("in a loop"), "Hola", turns=500) < 500
    assert work(new_model("normal"), "Hola", turns=10) == 10


# T1.14
@pytest.mark.parametrize(
    "cost", [0, -0.05, float("nan"), float("inf"), "0.001", None, MISSING, True, 1.0]
)
def test_a_cost_that_cannot_be_believed_stops_the_report(
    openrouter: Imitation, new_model: NewModel, cost: Any
) -> None:
    openrouter.plan = [{"usage.cost": cost}]
    model = new_model()
    with pytest.raises(ModelError):
        model.ask([{"role": "user", "content": "Hola"}])
    assert len(openrouter.questions) == 1
    assert model.budget.spent() >= openrouter.bill
    assert work(new_model("another report"), "Hola", turns=1) == 1, "the round is blocked"


# T1.14
def test_a_program_that_dies_during_a_call_leaves_it_as_spent(
    openrouter: Imitation, tmp_path: Path
) -> None:
    openrouter.plan = ["hang"]
    ledger = tmp_path / "ledger.jsonl"
    code = f"""
from dataclasses import replace
from pathlib import Path
from tender_agents.budget import Budget
from tender_agents.model import Model
from tender_agents.settings import read_settings
settings = replace(read_settings(), address={openrouter.address!r})
budget = Budget(Path({str(ledger)!r}), "report", 0.10, 40, 1.0)
Model(settings, budget).ask([{{"role": "user", "content": "Hola"}}])
"""
    program = subprocess.Popen([sys.executable, "-c", code])
    try:
        assert openrouter.received.wait(20), "the call never arrived"
    finally:
        program.kill()
        program.wait()
    assert Budget(ledger, "report", 0.10, 40, 1.0).spent() >= openrouter.bill > 0


# T1.14
def test_accounts_left_half_written_can_be_read_and_never_forget_money(tmp_path: Path) -> None:
    ledger = tmp_path / "ledger.jsonl"
    budget = Budget(ledger, "report", 0.10, 40, 1.0)
    budget.settle(budget.reserve(0.02), 0.01)
    before = ledger.read_bytes()
    budget.settle(budget.reserve(0.03), 0.02)
    after = ledger.read_bytes()
    second_line = after.index(b"\n", len(before)) + 1
    for length in range(len(before), len(after)):
        ledger.write_bytes(after[:length])
        # The second call leaves when its first line is whole, and then it counts as the most.
        spent = 0.01 if length < second_line else 0.04
        assert budget.spent() == pytest.approx(spent), f"cut after {length} bytes"
        budget.settle(budget.reserve(0.01), 0.005)
        assert budget.spent() == pytest.approx(spent + 0.005)
