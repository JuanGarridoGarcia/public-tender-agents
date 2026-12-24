"""Two paid readers look for what is missing in an answer key (D-010). THIS SPENDS MONEY.

1. Gemini reads the whole tender with the labelling guide, without seeing the key.
2. A program throws away the lines whose sentence is not on its page.
3. Its list is compared with the key (`compare.py`).
4. Mistral gets both lists joined and looks for what is missing, twenty pages at a time. It has to
   say something about every page.

Nothing changes the key. The doubts are written in WORK/<tender>.json for a person. Every paid
answer is saved in WORK/answers, and it is never paid twice: when the program is run again, it goes
on where it stopped. Without `--spend` it only shows the most that it could cost.

Usage: python -m evaluation.readers FOLDER TENDER... --work FOLDER --limit DOLLARS [--spend]
"""

import argparse
import json
import sys
from dataclasses import dataclass, field, replace
from itertools import batched
from pathlib import Path
from typing import Any

from evaluation.compare import Comparison, Line, compare
from evaluation.keys import EXTRA, KEYS, KINDS, Pages, line_problems, pages_of, read_key
from tender_agents.budget import Budget, LimitReachedError
from tender_agents.model import Message, Model, ModelError
from tender_agents.quotes import is_on_page
from tender_agents.recordings import NotRecordedError, Recordings
from tender_agents.settings import Settings, read_settings

GUIDE = Path(__file__).parents[1] / "docs/labelling_guide.md"
CONFIGURATION = Path(__file__).parent / "readers"
PAGES_AT_A_TIME = 20

type Lists = dict[str, list[Line]]


class AnswerError(RuntimeError):
    """The answer was paid, and it is not what was asked."""


@dataclass
class Reading:
    """What a reader found, and what it said that the documents do not say."""

    lines: Lists = field(default_factory=lambda: {part: [] for part in KINDS})
    refused: list[dict[str, Any]] = field(default_factory=list)
    faults: list[dict[str, Any]] = field(default_factory=list)
    pages_without_answer: list[str] = field(default_factory=list)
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
    if not reading.lines["requirements"]:
        raise AnswerError("no requirement of the answer can be used")  # before paying the next one
    return reading


def look_for_more(model: Model, tender: str, pages: Pages, known: Lists) -> Reading:
    # The list goes before the pages: what does not change is cheaper when it is first.
    listed = json.dumps(known, ensure_ascii=False)
    task = f"{instructions('missing', tender)}\n\n# The list\n\n{listed}"
    reading = Reading()
    for name, texts in pages.items():
        for numbers in batched(range(1, len(texts) + 1), PAGES_AT_A_TIME):
            content = ask(model, task, shown(name, numbers, pages), reading)
            check(content, pages, reading)
            about = content.get("pages")
            told = {str(one.get("page")) for one in about or [] if isinstance(one, dict)}
            reading.pages_without_answer += [f"{name} {n}" for n in numbers if str(n) not in told]
    return reading


def both(first: Lists, second: Lists) -> tuple[dict[str, Comparison], Lists]:
    """How two lists compare, and the two joined without what both have."""
    compared = {part: compare(first[part], second[part]) for part in KINDS}
    return compared, {part: first[part] + compared[part].only_second for part in KINDS}


def summary(reading: Reading, compared: dict[str, Comparison], cost: float) -> dict[str, Any]:
    """What a person needs to settle the doubts. The lines that agree are only counted."""
    return {
        "cost": round(cost, 6),
        "output_tokens": reading.output_tokens,
        "thinking_tokens": reading.thinking_tokens,
        "pages_without_answer": reading.pages_without_answer,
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


def read_tender(folder: Path, tender: str, models: dict[str, Model]) -> dict[str, Any]:
    pages = pages_of(folder / tender)
    key = read_key(KEYS / f"{tender}.json")
    own: Lists = {part: key[part] for part in KINDS}
    whole = read_whole(models["gemini"], tender, pages)
    compared, joined = both(own, whole.lines)
    more = look_for_more(models["mistral"], tender, pages, joined)
    return {
        "gemini": summary(whole, compared, models["gemini"].budget.spent()),
        "mistral": summary(more, both(joined, more.lines)[0], models["mistral"].budget.spent()),
    }


def new_model(settings: Settings, tender: str, reader: str, work: Path, limit: float) -> Model:
    budget = Budget(
        work / "ledger.jsonl",
        f"{tender}, {reader}",
        settings.report_limit,
        settings.report_calls,
        limit,
    )
    return Model(settings, budget, Recordings(work / "answers" / tender / reader))


def main(arguments: list[str]) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("folder", type=Path)
    parser.add_argument("tenders", nargs="+")
    parser.add_argument("--work", type=Path, required=True)
    parser.add_argument("--limit", type=float, required=True, help="dollars, for all the runs")
    parser.add_argument("--spend", action="store_true")
    parser.add_argument("--address", help="another address, to rehearse with an imitation")
    options = parser.parse_args(arguments)
    settings = {
        name: read_settings(CONFIGURATION / f"{name}.toml") for name in ("gemini", "mistral")
    }
    if options.address:
        settings = {name: replace(one, address=options.address) for name, one in settings.items()}
    most = len(options.tenders) * sum(one.report_limit for one in settings.values())
    print(f"{len(options.tenders)} tenders, {min(most, options.limit):.2f} $ at most")
    if not options.spend:
        return 0
    for tender in options.tenders:
        models = {
            name: new_model(one, tender, name, options.work, options.limit)
            for name, one in settings.items()
        }
        try:
            result = read_tender(options.folder, tender, models)
        except (AnswerError, LimitReachedError, ModelError) as error:
            print(f"{tender}: {error}\nStopped: look at the problem before going on")
            return 1
        file = options.work / f"{tender}.json"
        file.write_text(json.dumps(result, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
        whole, more = (one["lists"]["requirements"] for one in result.values())
        print(
            f"{tender}, requirements. Gemini: {whole['agreed']} agreed, {len(whole['different'])} "
            f"different, {len(whole['only_known'])} not seen, {len(whole['only_reader'])} new. "
            f"Mistral: {len(more['only_reader'])} new, {len(more['different'])} different. "
            f"{sum(one['cost'] for one in result.values()):.4f} $"
        )
    print(f"{models['gemini'].budget.round_spent():.4f} $ in total")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
