"""The only door to the paid model.

Each call carries its brakes: a fixed provider, a maximum price and a maximum length. The money
is set aside before the call leaves (`budget.py`), and what happens when a call fails is D-018.
"""

import json
import logging
import math
import os
import re
import time
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from typing import Any

import httpx

from tender_agents.budget import Budget
from tender_agents.recordings import Recordings
from tender_agents.settings import Route, Settings

log = logging.getLogger(__name__)

Message = dict[str, Any]

# The provider is busy and did not start. Waiting can help.
BUSY = {429, 503, 529}
# The answer was lost on the way. It may have been charged.
LOST = {408, 500, 502, 504, 520, 522, 524}
LONGEST_WAIT = 120  # seconds
# Room for what the model adds around each message, in tokens.
AROUND_A_MESSAGE = 16


class ModelError(RuntimeError):
    """The model could not answer, and repeating the call would not help."""


class _BusyError(Exception):
    def __init__(self, reason: str, seconds: float = 0) -> None:
        super().__init__(reason)
        self.seconds = seconds  # what the provider asks to wait


class _LostError(Exception):
    pass


@dataclass(frozen=True)
class Answer:
    text: str
    tool_calls: list[dict[str, Any]]
    # "stop", "tool_calls", or "length" when the answer was cut by its maximum length.
    finish: str
    message: Message
    endpoint: str
    provider: str
    prompt_tokens: int
    cached_tokens: int
    output_tokens: int
    thinking_tokens: int  # part of the output, and paid as such
    # What was charged, and what our prices say. They should be the same.
    cost: float
    expected_cost: float

    @property
    def cut_short(self) -> bool:
        """The answer reached its maximum length, so something is missing."""
        return self.finish == "length"


@dataclass
class Model:
    """Asks the model, inside the budget of one report."""

    settings: Settings
    budget: Budget
    recordings: Recordings | None = None
    repetition: int = 0
    wait: Callable[[float], None] = time.sleep
    _last: tuple[list[Message], Any, int] = field(default=([], None, 0), init=False, repr=False)

    def ask(self, messages: Sequence[Message], tools: Sequence[Message] = ()) -> Answer:
        question = self._question(list(messages), list(tools))
        if self.recordings and self.recordings.replay:
            saved = self.recordings.find(question, self.repetition)
            route = next(r for r in self.settings.routes if r.endpoint == saved["endpoint"])
            return _read(saved["answer"], route)
        route, answer = self._call(question)
        if self.recordings:
            self.recordings.save(question, self.repetition, route.endpoint, answer)
        read = _read(answer, route)
        self._last = (list(messages), question.get("tools"), read.prompt_tokens)
        return read

    def _question(self, messages: list[Message], tools: list[Message]) -> dict[str, Any]:
        """What is asked, without who has to answer it."""
        question: dict[str, Any] = {
            "model": self.settings.model,
            "messages": messages,
            "max_tokens": self.settings.max_output_tokens,
            "reasoning": {"effort": self.settings.reasoning},
        }
        if self.settings.temperature is not None:
            question["temperature"] = self.settings.temperature
        if tools:
            question["tools"] = tools
        return question

    def _call(self, question: dict[str, Any]) -> tuple[Route, dict[str, Any]]:
        """The plan of D-018: wait and repeat, then the backup, then stop."""
        lost = 0
        for position, route in enumerate(self.settings.routes):
            waits = list(self.settings.waits) if position == 0 else []
            while True:
                try:
                    return route, self._send(question, route)
                except _LostError as error:
                    lost += 1
                    if lost > 1:
                        raise ModelError(f"two answers were lost: {error}") from None
                except _BusyError as error:
                    log.warning("%s is busy: %s", route.endpoint, error)
                    if not waits:
                        break
                    self.wait(max(waits.pop(0), min(error.seconds, LONGEST_WAIT)))
        raise ModelError("every route is busy")

    def _send(self, question: dict[str, Any], route: Route) -> dict[str, Any]:
        most = route.price(self._most_tokens(question), 0, self.settings.max_output_tokens)
        number = self.budget.reserve(most)
        body = question | {
            "provider": {
                "only": [route.endpoint],
                "allow_fallbacks": False,
                "require_parameters": True,
                "max_price": {"prompt": route.input, "completion": route.output},
            }
        }
        # On a machine whose network adds the key, any text works here.
        key = os.environ.get("OPENROUTER_API_KEY", "added-by-the-network")
        start = time.monotonic()
        try:
            response = httpx.post(
                self.settings.address,
                json=body,
                headers={"Authorization": f"Bearer {key}"},
                timeout=httpx.Timeout(self.settings.timeout, connect=30),
            )
        except (httpx.ConnectError, httpx.ConnectTimeout) as error:
            self.budget.settle(number, 0, failure="not connected")
            raise _BusyError(type(error).__name__) from None
        except httpx.HTTPError as error:
            self.budget.settle(number, most, failure="lost")
            raise _LostError(type(error).__name__) from None

        answer = _json(response)
        # An error can also arrive inside an answer that looks correct.
        problem = answer.get("error") or ((answer.get("choices") or [{}])[0]).get("error")
        status = response.status_code
        if problem and status == 200:
            status = _number(problem.get("code"), 500)
        charged = _cost(answer)
        if status == 200 and answer.get("choices"):
            self._settle(number, most, route, answer, charged, time.monotonic() - start)
            return answer

        reason = f"{status} {str(problem or 'no answer')[:300]}".replace(key, "***")
        seconds = response.headers.get("retry-after", "")
        # 402 is an empty account, unless it says when to come back.
        if status in BUSY or (status == 402 and seconds):
            self.budget.settle(number, charged or 0, failure="busy")
            raise _BusyError(reason, float(seconds) if seconds.isdigit() else 0)
        if status in LOST or status == 200:
            self.budget.settle(number, most if charged is None else charged, failure="lost")
            raise _LostError(reason)
        self.budget.settle(number, charged or 0, failure=str(status))
        raise ModelError(reason)

    def _settle(
        self,
        number: str,
        most: float,
        route: Route,
        answer: dict[str, Any],
        charged: float | None,
        seconds: float,
    ) -> None:
        if charged is None:
            self.budget.settle(number, most, failure="no cost")
            raise ModelError("the answer does not say what it cost, so it counts as the most")
        read = _read(answer, route)
        details = {
            "endpoint": route.endpoint,
            "provider": read.provider,
            "prompt_tokens": read.prompt_tokens,
            "cached_tokens": read.cached_tokens,
            "output_tokens": read.output_tokens,
            "seconds": round(seconds, 3),
        }
        self.budget.settle(number, charged, **details)
        log.info("%s: %.6f $ %s", self.budget.report, charged, details)
        if read.provider != route.provider:
            raise ModelError(f"{read.provider} answered, and {route.provider} was asked")
        if charged > most:
            raise ModelError(f"the call cost {charged} $, more than the {most} $ set aside")

    def _most_tokens(self, question: dict[str, Any]) -> int:
        """A number of tokens that the question cannot pass.

        A token takes at least one byte. When the question continues the last one, only what is
        new is counted that way: the length of the rest is already known.
        """
        messages = question["messages"]
        before, tools, known = self._last
        same = messages[: len(before)] == before and question.get("tools") == tools
        if before and same:
            new = messages[len(before) :]
            return known + _bytes(new) + AROUND_A_MESSAGE * len(new)
        size = _bytes([messages, question.get("tools", [])])
        return size + AROUND_A_MESSAGE * len(messages)


def _cost(answer: dict[str, Any]) -> float | None:
    """What was charged, or None when the answer does not say it in a way that can be added.

    A cost of zero, or a strange one, would leave the limit of the report without effect.
    """
    cost = (answer.get("usage") or {}).get("cost")
    if isinstance(cost, int | float) and math.isfinite(cost) and cost > 0:
        return cost
    return None


def _bytes(value: Any) -> int:
    return len(json.dumps(value, ensure_ascii=False).encode())


def _number(value: Any, otherwise: int) -> int:
    return value if isinstance(value, int) else otherwise


def _json(response: httpx.Response) -> dict[str, Any]:
    try:
        content = response.json()
    except ValueError:
        return {}
    return content if isinstance(content, dict) else {}


def _text(message: Message, finish: str) -> str:
    """What the model answers. Sometimes it writes the whole answer where it thinks (E-038).

    That is taken only if there is nothing else: a finished JSON object, without any thoughts
    around it that could make it a draft.
    """
    written: str = message.get("content") or ""
    if written.strip() or message.get("tool_calls") or finish != "stop":
        return written
    thought: str = (message.get("reasoning") or "").strip()
    fenced = re.fullmatch(r"```(?:json)?\s*(.*?)\s*```", thought, re.DOTALL)
    try:
        whole = json.loads(fenced[1] if fenced else thought)
    except ValueError:
        return written
    return thought if isinstance(whole, dict) else written


def _read(answer: dict[str, Any], route: Route) -> Answer:
    choice = answer["choices"][0]
    message: Message = choice["message"]
    finish: str = choice.get("finish_reason") or ""
    usage = answer["usage"]
    prompt = usage["prompt_tokens"]
    cached = (usage.get("prompt_tokens_details") or {}).get("cached_tokens") or 0
    output = usage["completion_tokens"]
    return Answer(
        text=_text(message, finish),
        tool_calls=message.get("tool_calls") or [],
        finish=finish,
        message=message,
        endpoint=route.endpoint,
        provider=str(answer.get("provider")),
        prompt_tokens=prompt,
        cached_tokens=cached,
        output_tokens=output,
        thinking_tokens=(usage.get("completion_tokens_details") or {}).get("reasoning_tokens") or 0,
        cost=usage["cost"],
        expected_cost=route.price(prompt, cached, output),
    )
