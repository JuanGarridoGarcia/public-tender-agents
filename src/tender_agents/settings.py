"""The configuration of the model, read from `model.toml` or from another file like it."""

import tomllib
from dataclasses import dataclass
from pathlib import Path
from typing import Any

DEFAULT = Path(__file__).with_name("model.toml")


@dataclass(frozen=True)
class Route:
    """One rate of one provider. Prices are in dollars per million tokens."""

    endpoint: str
    provider: str
    input: float
    cached: float
    output: float

    def price(self, prompt: int, cached: int, completion: int) -> float:
        """What a call costs, in dollars."""
        fresh = prompt - cached
        return (fresh * self.input + cached * self.cached + completion * self.output) / 1e6


@dataclass(frozen=True)
class Settings:
    model: str
    address: str
    max_output_tokens: int
    reasoning: str
    temperature: float | None  # some models refuse it: without it in the file, it is not sent
    report_limit: float
    report_calls: int
    waits: tuple[float, ...]
    timeout: float
    routes: tuple[Route, ...]


def read_settings(path: Path = DEFAULT) -> Settings:
    values: dict[str, Any] = tomllib.loads(path.read_text())
    if "address" not in values:  # it is written only once, in the file of the system
        values["address"] = tomllib.loads(DEFAULT.read_text())["address"]
    values.setdefault("temperature", None)
    routes = tuple(Route(**route) for route in values.pop("routes"))
    if not routes:
        raise ValueError(f"{path} has no routes")
    return Settings(routes=routes, waits=tuple(values.pop("waits")), **values)
