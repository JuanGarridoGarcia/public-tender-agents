"""Measures what it really costs to read a tender (step 1.5). THIS SPENDS MONEY.

Each tender is read in two ways: everything in one call, and an agent that asks for pages with
a tool. Without `--spend` it only shows the most that it could cost.

Usage: python -m evaluation.measure_cost FOLDER... --work FOLDER [--limit 0.50] [--spend]
"""

import argparse
import json
import time
from dataclasses import replace
from pathlib import Path
from typing import Any

from tender_agents.budget import Budget, LimitReachedError
from tender_agents.model import Answer, Model, ModelError
from tender_agents.pdf import read_pages
from tender_agents.recordings import Recordings
from tender_agents.settings import Settings, read_settings

TASK = (
    "Eres un analista de licitaciones públicas. Haz la lista de los requisitos que tiene que "
    "cumplir una empresa para presentarse: solvencia económica, solvencia técnica, equipo, "
    "certificados, registros y garantías. De cada uno da el documento, la página y una cita "
    "literal corta. Si algo no aparece, dilo. No inventes nada."
)
PAGES_IN_A_TURN = 12
MOST_TURNS = 20
TOOL = {
    "type": "function",
    "function": {
        "name": "read_pages",
        "description": f"Lee páginas seguidas de un documento, {PAGES_IN_A_TURN} como máximo.",
        "parameters": {
            "type": "object",
            "properties": {
                "document": {"type": "string"},
                "first": {"type": "integer"},
                "last": {"type": "integer"},
            },
            "required": ["document", "first", "last"],
        },
    },
}
Documents = dict[str, list[str]]


def show(documents: Documents, name: str, first: int, last: int) -> str:
    pages = documents[name][max(first, 1) - 1 : last]
    return "\n".join(f"[{name}, página {n}]\n{text}" for n, text in enumerate(pages, max(first, 1)))


def in_one_call(model: Model, documents: Documents) -> list[Answer]:
    everything = "\n".join(show(documents, name, 1, len(documents[name])) for name in documents)
    return [
        model.ask([{"role": "system", "content": TASK}, {"role": "user", "content": everything}])
    ]


def with_a_tool(model: Model, documents: Documents) -> list[Answer]:
    index = "\n".join(f"- {name}: {len(pages)} páginas" for name, pages in documents.items())
    messages: list[dict[str, Any]] = [
        {"role": "system", "content": TASK},
        {"role": "user", "content": f"Lee los documentos con la herramienta.\n{index}"},
    ]
    answers: list[Answer] = []
    while len(answers) < MOST_TURNS:
        answer = model.ask(messages, [TOOL])
        answers.append(answer)
        messages.append(answer.message)
        if not answer.tool_calls:
            break
        for call in answer.tool_calls:
            messages.append(
                {"role": "tool", "tool_call_id": call["id"], "content": run(call, documents)}
            )
    return answers


def run(call: dict[str, Any], documents: Documents) -> str:
    try:
        asked = json.loads(call["function"]["arguments"])
        first = int(asked["first"])
        last = min(int(asked["last"]), first + PAGES_IN_A_TURN - 1)
        return show(documents, asked["document"], first, last) or "No existen esas páginas."
    except (ValueError, KeyError, TypeError) as error:
        return f"Petición incorrecta: {error!r}. Documentos: {', '.join(documents)}"


def measure(settings: Settings, tender: Path, way: str, work: Path, limit: float) -> dict[str, Any]:
    documents = {file.stem: read_pages(file) for file in sorted(tender.glob("*.pdf"))}
    report = f"{tender.name}, {way}"
    ledger = work / "ledger.jsonl"
    budget = Budget(ledger, report, settings.report_limit, settings.report_calls, limit)
    model = Model(settings, budget, Recordings(work / "answers" / tender.name / way))
    start = time.monotonic()
    answers: list[Answer] = []
    problem = None
    try:
        answers = (
            in_one_call(model, documents) if way == "one call" else with_a_tool(model, documents)
        )
    except (LimitReachedError, ModelError) as error:
        problem = str(error)
    return {
        "tender": tender.name,
        "way": way,
        "pages": sum(map(len, documents.values())),
        "characters": sum(len(page) for pages in documents.values() for page in pages),
        "turns": len(answers),
        "prompt_tokens": sum(a.prompt_tokens for a in answers),
        "cached_tokens": sum(a.cached_tokens for a in answers),
        "output_tokens": sum(a.output_tokens for a in answers),
        "cost": budget.spent(),
        "expected_cost": sum(a.expected_cost for a in answers),
        "endpoints": sorted({a.endpoint for a in answers}),
        "finish": answers[-1].finish if answers else None,
        "problem": problem,
        "seconds": round(time.monotonic() - start),
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("tenders", nargs="+", type=Path)
    parser.add_argument("--work", type=Path, required=True)
    parser.add_argument("--limit", type=float, default=0.50)
    parser.add_argument("--spend", action="store_true")
    parser.add_argument("--address", help="another address, to rehearse with an imitation")
    options = parser.parse_args()
    settings = read_settings()
    if options.address:
        settings = replace(settings, address=options.address)
    reports = 2 * len(options.tenders)
    most = min(reports * settings.report_limit, options.limit)
    print(f"{reports} reports, {most:.2f} $ at most")
    if not options.spend:
        return
    results = []
    for tender in options.tenders:
        for way in ("one call", "with a tool"):
            results.append(measure(settings, tender, way, options.work, options.limit))
            print(json.dumps(results[-1], ensure_ascii=False), flush=True)
            (options.work / "results.json").write_text(json.dumps(results, indent=1) + "\n")
            if results[-1]["problem"]:
                print("Stopped: look at the problem before going on")
                return


if __name__ == "__main__":
    main()
