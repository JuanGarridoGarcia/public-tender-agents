"""No call to the model leaves without its brakes, and there is no other way to call it."""

import ast
import json
import re
from collections.abc import Callable
from dataclasses import replace
from pathlib import Path

import pytest

from tender_agents.budget import Budget
from tender_agents.model import Model, ModelError
from tender_agents.settings import DEFAULT, read_settings
from tests.client.imitation import Imitation
from tests.repository.files import ROOT, repository_files

NewModel = Callable[..., Model]
HELLO = [{"role": "user", "content": "Hola"}]

# Code that may use the network, each with its reason. The model is called only in the first.
NETWORK = {
    "src/tender_agents/model.py": "the door to the paid model, with its limits",
    "src/tender_agents/download.py": "the public monthly files of tenders, which are free",
    "src/tender_agents/documents.py": "the public documents of the tenders, which are free",
    "src/tender_agents/team.py": "LangGraph only gives the turns: each agent asks model.py (D-092)",
}
LIBRARIES = {
    *("httpx", "requests", "aiohttp", "urllib3", "http.client", "urllib.request", "socket"),
    *("openai", "anthropic", "openrouter", "litellm", "langchain", "langgraph", "boto3"),
}


# T1.16
def test_every_call_carries_its_brakes(openrouter: Imitation, new_model: NewModel) -> None:
    openrouter.plan = ["busy"] * 4 + [{}, "cut"]
    model = new_model()
    model.ask(HELLO)
    model.ask(HELLO, tools=[{"type": "function", "function": {"name": "search"}}])
    assert len(openrouter.questions) == 7
    prices = {route.endpoint: route for route in read_settings().routes}
    for question in openrouter.questions:
        provider = question["provider"]
        [endpoint] = provider["only"]
        assert provider["allow_fallbacks"] is False
        assert provider["max_price"] == {
            "prompt": prices[endpoint].input,
            "completion": prices[endpoint].output,
        }
        assert 0 < question["max_tokens"] <= 48_000


# T1.16
def test_an_answer_from_another_provider_stops_the_report(
    openrouter: Imitation, new_model: NewModel
) -> None:
    openrouter.plan = [{"provider": "Another"}]
    model = new_model()
    with pytest.raises(ModelError, match="Another"):
        model.ask(HELLO)
    assert model.budget.spent() == pytest.approx(openrouter.bill)


# T1.16
def test_an_answer_cut_by_its_length_says_so(openrouter: Imitation, new_model: NewModel) -> None:
    openrouter.plan = [{"choices.0.finish_reason": "length"}, {}]
    model = new_model()
    assert [model.ask(HELLO).cut_short, model.ask(HELLO).cut_short] == [True, False]


# T1.16
def test_the_model_and_the_provider_change_without_touching_the_code(
    openrouter: Imitation, tmp_path: Path
) -> None:
    text = DEFAULT.read_text()
    for old, new in {
        "qwen/qwen4-35b-a3b": "mistralai/mistral-large-4",
        "primeintellect/": "io-net/",
        "PrimeIntellect": "Io Net",
    }.items():
        assert old in text
        text = text.replace(old, new)
    file = tmp_path / "another.toml"
    file.write_text(text)
    settings = replace(read_settings(file), address=openrouter.address)
    openrouter.plan = [{"provider": "Io Net"}]
    budget = Budget(tmp_path / "ledger.jsonl", "report", 0.10, 40, 1.0)
    answer = Model(settings, budget).ask(HELLO)
    assert (answer.provider, answer.endpoint) == ("Io Net", "io-net/flex")
    assert openrouter.questions[0]["model"] == "mistralai/mistral-large-4"


def network_libraries(name: str) -> set[str]:
    """The libraries of the list that a Python file or a notebook imports."""
    source = (ROOT / name).read_text()
    if name.endswith(".ipynb"):
        cells = [c for c in json.loads(source)["cells"] if c["cell_type"] == "code"]
        source = "\n".join("".join(cell["source"]) for cell in cells)
        source = re.sub(r"^\s*[%!].*$", "", source, flags=re.MULTILINE)
    imported = set()
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Import):
            imported |= {alias.name for alias in node.names}
        elif isinstance(node, ast.ImportFrom) and node.module:
            imported |= {node.module, *(f"{node.module}.{alias.name}" for alias in node.names)}
    return {lib for lib in LIBRARIES for name in imported if f"{name}.".startswith(f"{lib}.")}


# T1.16
def test_nothing_else_can_call_the_model() -> None:
    door = "src/tender_agents/model.py"
    for name in repository_files():
        if name.startswith("tests/") or name == "src/tender_agents/model.toml":
            continue
        if name.endswith((".py", ".ipynb")):
            used = network_libraries(name)
            assert not used or name in NETWORK, (
                f"{name} uses {used}: ask the model through {door}, or if it talks to another "
                "site, add it to NETWORK with its reason"
            )
        if name.endswith((".py", ".ipynb", ".sh", ".yml", ".toml", "Makefile", "Dockerfile")):
            calls = "openrouter.ai" in (ROOT / name).read_text()
            assert not calls, f"{name} has the address of the model, which is only in model.toml"
    assert network_libraries(door), "the door is not recognised, so this test proves nothing"
