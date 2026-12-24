"""What an agent did, step by step (D-060).

It keeps the numbers of the pages and never their text, so that it can be shown to anybody. The
answers of the model are kept apart, by `recordings.py`.
"""

from collections.abc import Sequence
from dataclasses import dataclass, field, replace
from typing import Any

from tender_agents.model import Answer, Message, Model
from tender_agents.recordings import NotRecordedError

type Places = dict[str, list[int]]


@dataclass
class Trace:
    """The steps of one run. Every call of an agent to the model goes through here."""

    model: Model
    steps: list[dict[str, Any]] = field(default_factory=list)

    def ask(self, name: str, messages: Sequence[Message], tools: Sequence[Message] = ()) -> Answer:
        """An answer that was already paid is not paid again: the run goes on where it stopped."""
        answer, paid = self._answer(messages, tools)
        self.steps.append(
            {
                "step": name,
                "paid now": paid,
                "cost": answer.cost,
                "prompt_tokens": answer.prompt_tokens,
                "cached_tokens": answer.cached_tokens,
                "output_tokens": answer.output_tokens,
                "thinking_tokens": answer.thinking_tokens,
                "endpoint": answer.endpoint,
                "finish": answer.finish,
            }
        )
        return answer

    def _answer(self, messages: Sequence[Message], tools: Sequence[Message]) -> tuple[Answer, bool]:
        saved = self.model.recordings
        if saved:
            old = replace(self.model, recordings=replace(saved, replay=True))
            try:
                return old.ask(messages, tools), False
            except NotRecordedError:
                pass
        return self.model.ask(messages, tools), True

    def note(self, name: str, **details: Any) -> None:
        """Something that the agent did without the model, such as opening pages."""
        self.steps.append({"step": name, **details})

    def pages(self) -> Places:
        """The pages that the model has had in front of it."""
        found: dict[str, set[int]] = {}
        for step in self.steps:
            for document, numbers in step.get("pages", {}).items():
                found.setdefault(document, set()).update(numbers)
        return {document: sorted(numbers) for document, numbers in found.items()}
