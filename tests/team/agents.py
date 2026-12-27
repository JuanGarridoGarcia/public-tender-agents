"""Recorded answers for each agent of the team, whoever asks first."""

import json
import threading
import time
from collections import Counter
from typing import Any

from tender_agents.single import prompt
from tender_agents.team import READERS
from tests.client.imitation import Imitation

TEXT = "choices.0.message.content"
USELESS = "I cannot help with that"
INSTRUCTIONS = {name: prompt(*reader.prompts) for name, reader in READERS.items()}
INSTRUCTIONS["review"] = prompt("review")


def line(kind: str, what: str, data: dict[str, str], page: int, quote: str) -> dict[str, Any]:
    place = {"document": "administrative", "page": page, "quote": quote}
    return {"kind": kind, "what": what, "data": data, "where": [place]}


# The sentences are of the announcement of the gazette, which is the document of these tests.
VALUE = line("economic solvency", "Value", {"amount": "847.583"}, 1, "Valor estimado: 847.583")
WEIGHT = line("price", "Price", {"points": "60"}, 2, "Económico (Ponderación: 60%)")
FIRST = line("penalty", "First", {"amount": "847.583"}, 1, "Valor estimado: 847.583")
SECOND = line("duty", "Second", {}, 2, "Económico (Ponderación: 60%)")
CLASH = {
    "what": "Third, which is made up",
    "data": {"first": "847.583", "second": "60%"},
    "where": [VALUE["where"][0], WEIGHT["where"][0]],
}
SAID: dict[str, Any] = {
    "access": {"requirements": [VALUE], "documents": [], "absent": ["team"]},
    "money": {"risks": [FIRST, SECOND], "price": [WEIGHT]},
    # It says again what another reader has said.
    "general": {
        "requirements": [VALUE],
        "documents": [],
        "risks": [],
        "price": [],
        "absent": ["team"],
    },
    "contradictions": {"contradictions": [CLASH]},
    "review": {"checked": []},
}


class Agents:
    """Answers each agent with what it has to say, and keeps who asked and what.

    `said` changes the answer of some of them: a text, what will be written as JSON, or an action
    of the imitation, such as "busy". The first ones to ask can be made to wait for each other
    (`together`), and every answer can take some seconds (`slow`).
    """

    def __init__(
        self, openrouter: Imitation, together: int = 1, slow: float = 0, **said: Any
    ) -> None:
        self.said = SAID | said
        self.slow = slow
        self.questions: list[tuple[str, dict[str, Any]]] = []
        self.at_once = threading.Barrier(together)  # the first ones wait for each other
        self._to_wait = together if together > 1 else 0
        self._lock = threading.Lock()
        self._attend = openrouter.__class__.attend
        self._openrouter = openrouter
        openrouter.attend = self.attend  # type: ignore[method-assign]

    @property
    def asked(self) -> Counter[str]:
        return Counter(name for name, _ in self.questions)

    def attend(self, question: dict[str, Any], key: str) -> tuple[Any, dict[str, Any]]:
        time.sleep(self.slow)
        action, answer = self._attend(self._openrouter, question, key)
        [name] = [n for n, one in INSTRUCTIONS.items() if one == question["messages"][0]["content"]]
        with self._lock:
            self.questions.append((name, question))
            waits, self._to_wait = self._to_wait > 0, self._to_wait - 1
        if waits:
            try:
                self.at_once.wait(10)
            except threading.BrokenBarrierError:
                return 400, answer  # nobody else came: they do not work at the same time
        said = self.said[name]
        if said in ("busy", "cut"):
            return said, answer
        text = said if isinstance(said, str) else json.dumps(said, ensure_ascii=False)
        return ({TEXT: text} if action == {} else action), answer
