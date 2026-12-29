"""A paid reader looks for what is missing in the answer keys (D-010, D-056). THIS SPENDS MONEY.

1. Gemini reads the whole tender with the labelling guide, without seeing the key.
2. A program throws away the lines whose sentence is not on its page.
3. Its list is compared with the key (`compare.py`).

Nothing changes the key. The doubts are written in WORK/<tender>.json for a person. Every paid
answer is saved in WORK/answers, and it is never paid twice: when the program is run again, it goes
on where it stopped. Without `--spend` it only shows the most that it could cost.

Usage: python -m evaluation.readers FOLDER TENDER... --work FOLDER --limit DOLLARS [--spend]
The keys of the exam are not in the repository (D-054): `--keys FOLDER` says where they are.
"""

import argparse
import json
import sys
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import Any

from evaluation.compare import Comparison, Line, compare
from evaluation.keys import EXTRA, KEYS, KINDS, Pages, line_problems, read_key
from tender_agents.apart import pages_of
from tender_agents.budget import Budget, LimitReachedError
from tender_agents.model import Message, Model, ModelError
from tender_agents.quotes import is_on_page
from tender_agents.recordings import NotRecordedError, Recordings
from tender_agents.settings import Settings, read_settings

REPOSITORY = Path(__file__).resolve().parents[1]
GUIDE = REPOSITORY / "docs/labelling_guide.md"
CONFIGURATION = Path(__file__).parent / "readers"
READER = "gemini"

type Lists = dict[str, list[Line]]


class AnswerError(RuntimeError):
    """The answer was paid, and it is not what was asked."""


@dataclass
class Reading:
    """What a reader found, and what it said that the documents do not say."""

    lines: Lists = field(default_factory=lambda: {part: [] for part in KINDS})
    refused: list[dict[str, Any]] = field(default_factory=list)
    faults: list[dict[str, Any]] = field(default_factory=list)
    output_tokens: int = 0
    thinking_tokens: int = 0


def instructions(task: str, tender: str) -> str:
    """What to do, how to write each line, and the labelling guide."""
    kinds = "\n".join(f"- {part}: {', '.join(sorted(kinds))}" for part, kinds in KINDS.items())
    guide = GUIDE.read_text(encoding="utf-8").splitlines()
    return "".join(
        [
            (CONFIGURATION / f"{task}.md").read_text(encoding="utf-8"),
            (CONFIGURATION / "line.md").read_text(encoding="utf-8"),
            f"{kinds}\n\n",
            # Its examples are real, and some give away the answers of this same tender.
            "\n".join(line for line in guide if tender not in line),
        ]
    )


def shown(document: str, numbers: tuple[int, ...], pages: Pages) -> str:
    return "\n\n".join(
        f"[{document} document, page {number}]\n{pages[document][number - 1]}" for number in numbers
    )


def ask(model: Model, task: str, question: str, reading: Reading) -> dict[str, Any]:
    """The answer as an object. If it was paid before, it is not paid again."""
    messages: list[Message] = [
        {"role": "system", "content": task},
        {"role": "user", "content": question},
    ]
    if not model.recordings:
        raise ValueError("a paid answer has to be saved")
    try:
        answer = replace(model, recordings=replace(model.recordings, replay=True)).ask(messages)
    except NotRecordedError:
        answer = model.ask(messages)
    reading.output_tokens += answer.output_tokens
    reading.thinking_tokens += answer.thinking_tokens
    if answer.cut_short:
        raise AnswerError("the answer reached its maximum length, so it is not whole")
    start, end = answer.text.find("{"), answer.text.rfind("}")
    try:
        content = json.loads(answer.text[start : end + 1])
    except ValueError as error:
        raise AnswerError(f"the answer is not JSON: {error}") from None
    if not isinstance(content, dict) or not all(isinstance(content.get(p), list) for p in KINDS):
        raise AnswerError(f"the answer does not have its lists: {', '.join(KINDS)}")
    return content


def tidy(line: Any, pages: Pages) -> Line:
    """The line, only with the fields it can have and the places where its sentence really is."""
    places = [
        {"document": place["document"], "page": int(place["page"]), "quote": str(place["quote"])}
        for place in line["where"]
    ]
    return {
        **{field: str(line[field]) for field in EXTRA & line.keys() if line[field]},
        "kind": str(line["kind"]),
        "what": str(line["what"]),
        "data": {str(name): str(value) for name, value in (line.get("data") or {}).items()},
        "where": [place for place in places if is_there(place, pages)],
    }


def is_there(place: dict[str, Any], pages: Pages) -> bool:
    texts = pages.get(place["document"], [])
    return 1 <= place["page"] <= len(texts) and is_on_page(place["quote"], texts[place["page"] - 1])


def check(content: dict[str, Any], pages: Pages, reading: Reading) -> None:
    """Refuses the lines whose sentences are on no page. The other faults are only written down."""
    for part in KINDS:
        for line in content[part]:
            try:
                tidied = tidy(line, pages)
            except (AttributeError, KeyError, TypeError, ValueError) as error:
                why = f"it does not have the shape of a line: {error!r}"
                reading.refused.append({"list": part, "line": line, "why": why})
                continue
            if not tidied["where"]:
                why = "its sentences are not on the pages that it says"
                reading.refused.append({"list": part, "line": line, "why": why})
                continue
            reading.lines[part].append(tidied)
            if faults := line_problems(tidied, part, pages):
                reading.faults.append({"list": part, "what": tidied["what"], "why": faults})


def read_whole(model: Model, tender: str, pages: Pages) -> Reading:
    question = "\n\n".join(
        shown(name, tuple(range(1, len(texts) + 1)), pages) for name, texts in pages.items()
    )
    reading = Reading()
    check(ask(model, instructions("whole", tender), question, reading), pages, reading)
    if not any(reading.lines.values()):
        raise AnswerError("nothing of the answer can be used")  # before paying the next one
    return reading


def summary(reading: Reading, compared: dict[str, Comparison], cost: float) -> dict[str, Any]:
    """What a person needs to settle the doubts. The lines that agree are only counted."""
    return {
        "cost": round(cost, 6),
        "output_tokens": reading.output_tokens,
        "thinking_tokens": reading.thinking_tokens,
        "refused": reading.refused,
        "faults": reading.faults,
        "lines": reading.lines,  # to compare them again without asking again
        "lists": {
            part: {
                "agreed": len(one.agreed),
                "different": [{"known": a, "reader": b} for a, b in one.different],
                "only_known": one.only_first,
                "only_reader": one.only_second,
            }
            for part, one in compared.items()
        },
    }


def read_tender(folder: Path, keys: Path, tender: str, model: Model) -> dict[str, Any]:
    key = read_key(keys / f"{tender}.json")
    reading = read_whole(model, tender, pages_of(folder / tender))
    compared = {part: compare(key[part], reading.lines[part]) for part in KINDS}
    return {READER: summary(reading, compared, model.budget.spent())}


def new_model(settings: Settings, tender: str, work: Path, limit: float) -> Model:
    budget = Budget(
        work / "ledger.jsonl",
        f"{tender}, {READER}",
        settings.report_limit,
        settings.report_calls,
        limit,
    )
    return Model(settings, budget, Recordings(work / "answers" / tender / READER))


def main(arguments: list[str]) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("folder", type=Path)
    parser.add_argument("tenders", nargs="+")
    parser.add_argument("--work", type=Path, required=True)
    parser.add_argument("--limit", type=float, required=True, help="dollars, for all the runs")
    parser.add_argument("--spend", action="store_true")
    parser.add_argument("--keys", type=Path, default=KEYS, help="where the keys are")
    parser.add_argument("--address", help="another address, to rehearse with an imitation")
    options = parser.parse_args(arguments)
    if options.work.resolve().is_relative_to(REPOSITORY):
        parser.error("--work has to be out of the repository: it will have the answers (D-054)")
    settings = read_settings(CONFIGURATION / f"{READER}.toml")
    if options.address:
        settings = replace(settings, address=options.address)
    most = min(len(options.tenders) * settings.report_limit, options.limit)
    print(f"{len(options.tenders)} tenders, {most:.2f} $ at most")
    if not options.spend:
        return 0
    for tender in options.tenders:
        model = new_model(settings, tender, options.work, options.limit)
        try:
            result = read_tender(options.folder, options.keys, tender, model)
        except (AnswerError, LimitReachedError, ModelError) as error:
            print(f"{tender}: {error}\nStopped: look at the problem before going on")
            return 1
        file = options.work / f"{tender}.json"
        file.write_text(json.dumps(result, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
        found = result[READER]["lists"]["requirements"]
        refused = len(result[READER]["refused"])
        print(
            f"{tender}, requirements: {found['agreed']} agreed, {len(found['different'])} "
            f"different, {len(found['only_known'])} not seen, {len(found['only_reader'])} new. "
            f"In all the lists, {refused} refused. {result[READER]['cost']:.4f} $"
        )
    print(f"{model.budget.round_spent():.4f} $ in total")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
