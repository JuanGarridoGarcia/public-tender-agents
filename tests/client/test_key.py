"""The key is sent to the provider and is never written anywhere."""

import logging
import traceback
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest

from tender_agents.model import Model, ModelError
from tender_agents.recordings import Recordings
from tests.client.conftest import KEY
from tests.client.imitation import Imitation

NewModel = Callable[..., Model]


# T1.18
def test_the_key_is_not_written_anywhere(
    openrouter: Imitation,
    new_model: NewModel,
    tmp_path: Path,
    caplog: pytest.LogCaptureFixture,
    capfd: pytest.CaptureFixture[str],
) -> None:
    caplog.set_level(logging.DEBUG)
    written: list[str] = []
    plans: list[list[Any]] = [[], ["busy"], ["busy"] * 5, ["cut"], ["cut"] * 2]
    plans += [[error] * 5 for error in (400, 401, 402, 403, 404, 500, 502, 503)]
    plans += [[{"provider": "Another"}], [{"usage.cost": 0}]]
    failures = 0
    for number, plan in enumerate(plans):
        openrouter.plan = list(plan)
        model = new_model(f"report {number}")
        model.recordings = Recordings(tmp_path / "answers")
        try:
            written.append(repr(model.ask([{"role": "user", "content": "Hola"}])))
        except ModelError as error:
            failures += 1
            written.append("".join(traceback.format_exception(error)))
        written.append(repr(model))
    openrouter.plan = []
    assert failures == 12
    assert openrouter.keys == {f"Bearer {KEY}"}, "the key did not arrive, so nothing is proved"

    out, err = capfd.readouterr()
    files = [path.read_text() for path in tmp_path.rglob("*") if path.is_file()]
    assert len(files) >= 2
    for text in [*written, *files, caplog.text, out, err]:
        assert KEY not in text
