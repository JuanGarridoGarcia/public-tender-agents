"""What the tests of the client share."""

from collections.abc import Callable, Iterator
from dataclasses import replace
from pathlib import Path

import pytest

from tender_agents.budget import Budget
from tender_agents.model import Model
from tender_agents.settings import Settings, read_settings
from tests.client.imitation import Imitation, running

KEY = "sk-or-v1-made-up-key-of-the-tests"


@pytest.fixture
def openrouter(monkeypatch: pytest.MonkeyPatch) -> Iterator[Imitation]:
    monkeypatch.setenv("OPENROUTER_API_KEY", KEY)
    with running() as imitation:
        yield imitation


@pytest.fixture
def settings(openrouter: Imitation) -> Settings:
    """The real configuration of the project, pointing to the imitation."""
    return replace(read_settings(), address=openrouter.address)


@pytest.fixture
def waits() -> list[float]:
    """The waits that the client asked for. Nobody really waits."""
    return []


@pytest.fixture
def new_model(settings: Settings, waits: list[float], tmp_path: Path) -> Callable[..., Model]:
    def create(report: str = "report", round_limit: float = 5.0, **changes: object) -> Model:
        own = replace(settings, **changes)  # type: ignore[arg-type]
        ledger = tmp_path / "ledger.jsonl"
        budget = Budget(ledger, report, own.report_limit, own.report_calls, round_limit)
        return Model(own, budget, wait=waits.append)

    return create
