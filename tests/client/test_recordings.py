"""A recorded answer is repeated without paying, and never replaced by a paid one."""

from collections.abc import Callable
from pathlib import Path

import pytest

from tender_agents.model import Model
from tender_agents.recordings import NotRecordedError, Recordings
from tests.client.imitation import Imitation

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
