"""A recorded answer is repeated without paying, and never replaced by a paid one."""

import json
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest

from evaluation.measure_cost import Documents, in_one_call, with_a_tool
from tender_agents.budget import Budget
from tender_agents.model import Answer, Model
from tender_agents.pdf import read_pages
from tender_agents.recordings import NotRecordedError, Recordings
from tender_agents.settings import read_settings
from tests.client.imitation import Imitation
from tests.repository.files import ROOT

NewModel = Callable[..., Model]
HELLO = [{"role": "user", "content": "Hola"}]


# T1.17
def test_a_recorded_answer_is_repeated_without_paying(
    openrouter: Imitation, new_model: NewModel, tmp_path: Path
) -> None:
    model = new_model()
    model.recordings = Recordings(tmp_path / "answers")
    openrouter.plan = ["busy"] * 4  # the backup answers, and that is kept too
    first = model.ask(HELLO)
    model.repetition = 1
    openrouter.plan = [{"choices.0.message.content": "Another answer"}]
    second = model.ask(HELLO)
    spent, calls = model.budget.spent(), len(openrouter.questions)

    again = new_model()
    again.recordings = Recordings(tmp_path / "answers", replay=True)
    assert again.ask(HELLO) == first
    again.repetition = 1
    assert again.ask(HELLO) == second != first
    assert (again.budget.spent(), len(openrouter.questions)) == (spent, calls)


# T1.17
@pytest.mark.parametrize("change", ["question", "tools", "repetition", "settings"])
def test_a_question_that_changed_is_not_answered_nor_paid(
    openrouter: Imitation, new_model: NewModel, tmp_path: Path, change: str
) -> None:
    model = new_model()
    model.recordings = Recordings(tmp_path / "answers")
    model.ask(HELLO)
    again = new_model(**({"temperature": 0.5} if change == "settings" else {}))
    again.recordings = Recordings(tmp_path / "answers", replay=True)
    again.repetition = 1 if change == "repetition" else 0
    question = [{"role": "user", "content": "Hola."}] if change == "question" else HELLO
    tools = [{"type": "function"}] if change == "tools" else []
    with pytest.raises(NotRecordedError):
        again.ask(question, tools)
    assert len(openrouter.questions) == 1


ANSWERS = ROOT / "tests/fixtures/answers"


@pytest.fixture
def real(tmp_path: Path) -> Model:
    """The model as it was when the real answers were paid, on 22 December 2026.

    The configuration of that day is kept next to them, so today's can change freely.
    """
    settings = read_settings(ANSWERS / "model.toml")
    budget = Budget(tmp_path / "ledger.jsonl", "report", 0.10, 40, 1.0)
    return Model(settings, budget, Recordings(ANSWERS, replay=True))


# T1.17
@pytest.mark.parametrize("read", [in_one_call, with_a_tool])
def test_a_real_reading_is_repeated_and_our_prices_match_the_invoice(
    real: Model, read: Callable[[Model, Documents], list[Answer]]
) -> None:
    name = "BOE-B-2026-41491"
    answers = read(real, {name: read_pages(ROOT / f"tests/fixtures/{name}.pdf")})
    assert answers[-1].finish == "stop"
    assert "030/26-AF" in answers[-1].text, "the reference of the tender is in the document"
    for answer in answers:
        assert answer.provider == "PrimeIntellect"
        # In the 26 calls of the measurement the difference was below a millionth of a cent.
        assert answer.expected_cost == pytest.approx(answer.cost, abs=1e-8)
    assert real.budget.spent() == 0


def shape(value: Any) -> Any:
    """The names and the types, without the values."""
    if isinstance(value, dict):
        return {name: shape(inside) for name, inside in value.items()}
    if isinstance(value, list):
        return [shape(value[0])] if value else []
    return "number" if isinstance(value, int | float) else type(value).__name__


def missing(imitated: Any, true: Any, place: str = "answer") -> list[str]:
    """What the imitation has and the real answer does not, or has in another way."""
    if isinstance(imitated, dict) and isinstance(true, dict):
        return [
            fault
            for name, inside in imitated.items()
            for fault in missing(inside, true.get(name), f"{place}.{name}")
        ]
    if isinstance(imitated, list) and isinstance(true, list) and imitated and true:
        return missing(imitated[0], true[0], f"{place}[0]")
    return [] if imitated == true else [f"{place}: {imitated}, and it is really {true}"]


# T1.17
def test_the_imitation_answers_with_the_shape_of_the_real_one() -> None:
    question = {
        "model": "any",
        "messages": [],
        "provider": {"only": ["any"], "max_price": {"prompt": 1, "completion": 1}},
    }
    imitated = shape(Imitation().answer(question))
    files = sorted(ANSWERS.glob("*.json"))
    assert files
    texts = [json.loads(file.read_text())["answer"] for file in files]
    for true in [answer for answer in texts if answer["choices"][0]["finish_reason"] == "stop"]:
        assert not missing(imitated, shape(true))
