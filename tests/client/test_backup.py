"""What happens when a call fails is what was decided (D-018)."""

from collections.abc import Callable
from typing import Any

import pytest

from tender_agents.model import Model, ModelError
from tests.client.imitation import Imitation

NewModel = Callable[..., Model]
FLEX, NORMAL = "primeintellect/flex", "primeintellect/fp8"
HELLO = [{"role": "user", "content": "Hola"}]


def inside(code: Any) -> dict[str, Any]:
    """An error that arrives inside an answer that looks correct, as OpenRouter documents."""
    return {"error": {"code": code, "message": "made up"}, "choices": []}


# T1.15
@pytest.mark.parametrize("busy", ["busy", 503, 529, inside(429)], ids=str)
@pytest.mark.parametrize(
    ("refusals", "endpoints", "expected_waits"),
    [
        (1, [FLEX] * 2, [5]),
        (3, [FLEX] * 4, [5, 20, 60]),
        (4, [FLEX] * 4 + [NORMAL], [5, 20, 60]),
    ],
)
def test_a_refused_call_waits_and_then_uses_the_backup(
    openrouter: Imitation,
    new_model: NewModel,
    waits: list[float],
    busy: Any,
    refusals: int,
    endpoints: list[str],
    expected_waits: list[float],
) -> None:
    openrouter.plan = [busy] * refusals
    answer = new_model().ask(HELLO)
    assert openrouter.endpoints == endpoints
    assert waits == expected_waits
    assert answer.endpoint == endpoints[-1]


# T1.15
def test_when_the_backup_is_also_busy_it_stops(openrouter: Imitation, new_model: NewModel) -> None:
    openrouter.plan = ["busy"] * 50
    model = new_model()
    with pytest.raises(ModelError):
        model.ask(HELLO)
    assert openrouter.endpoints == [FLEX] * 4 + [NORMAL]
    assert model.budget.spent() == 0


# T1.15
def test_the_next_turn_goes_back_to_the_cheap_rate(
    openrouter: Imitation, new_model: NewModel
) -> None:
    openrouter.plan = ["busy"] * 4
    model = new_model()
    assert [model.ask(HELLO).endpoint, model.ask(HELLO).endpoint] == [NORMAL, FLEX]


# T1.15
def test_it_waits_longer_when_the_provider_asks_for_it(
    openrouter: Imitation, new_model: NewModel, waits: list[float]
) -> None:
    asked = [{"status": 429, "headers": {"Retry-After": text}} for text in ("30", "9999", "soon")]
    openrouter.plan = asked
    new_model().ask(HELLO)
    assert waits == [30, 120, 60]


# T1.15
@pytest.mark.parametrize("lost", ["cut", "page", 502, 504, inside(502), inside("strange")], ids=str)
def test_a_lost_answer_is_asked_again_once_and_counts_as_spent(
    openrouter: Imitation, new_model: NewModel, waits: list[float], lost: Any
) -> None:
    openrouter.plan = [lost]
    model = new_model()
    answer = model.ask(HELLO)
    assert len(openrouter.questions) == 2
    assert waits == []
    assert model.budget.spent() >= 2 * answer.cost, "the lost one has to count too"
    openrouter.plan = [lost, lost]
    with pytest.raises(ModelError):
        model.ask(HELLO)
    assert len(openrouter.questions) == 4


# T1.15
@pytest.mark.parametrize("error", [400, 401, 402, 403, 404, 413, 301, inside(402)], ids=str)
def test_an_error_that_waiting_does_not_fix_stops_at_once(
    openrouter: Imitation, new_model: NewModel, waits: list[float], error: Any
) -> None:
    openrouter.plan = [error]
    with pytest.raises(ModelError):
        new_model().ask(HELLO)
    assert len(openrouter.questions) == 1
    assert waits == []


# T1.15
def test_a_machine_that_does_not_answer_is_like_a_busy_one(
    openrouter: Imitation, new_model: NewModel, waits: list[float]
) -> None:
    model = new_model(address="http://127.0.0.1:9/")
    with pytest.raises(ModelError):
        model.ask(HELLO)
    assert waits == [5, 20, 60]
    assert model.budget.spent() == 0
