"""Another AI settles the doubts of the program that gives the marks (D-064). THIS SPENDS MONEY.

It does not know which system wrote each line, and it is not the model of the agents. Before it is
used, it has to agree with a sample that two readers settled one by one (`--against`).

Usage: python -m evaluation.judge NAME DOUBTS PDF_FOLDER --work FOLDER --limit DOLLARS [--spend]
NAME is a file of `evaluation/judges`. With --whole it reads the whole tender, and answers all the
doubts of a tender at once. Without it, it gets one doubt and the pages around its sentences.
"""

import argparse
import json
import re
import sys
from collections.abc import Iterable
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from pathlib import Path
from typing import Any

from evaluation.grade import ANSWERS, FALSE, RIGHT, SAME, WRONG
from evaluation.keys import KEYS, Pages, read_key
from evaluation.readers import GUIDE, shown
from evaluation.score import UNSURE
from tender_agents.budget import Budget, LimitReachedError
from tender_agents.model import Message, Model, ModelError
from tender_agents.pdf import pages_of
from tender_agents.quotes import is_across_columns, is_on_page
from tender_agents.recordings import Recordings
from tender_agents.report import ReportError
from tender_agents.settings import Settings, read_settings
from tender_agents.trace import Trace

REPOSITORY = Path(__file__).resolve().parents[1]
JUDGES = Path(__file__).with_name("judges")
CREDIT = {SAME, RIGHT}  # the answers that give marks to the system
UNTRUE = {FALSE, WRONG}
SECTIONS = {"requirements": (1, 2, 3, 5), "risks": (5, 7), "price": (3, 5, 8), "documents": (5, 9)}
FAILURES = 3  # questions without an answer before it stops: something is wrong, and it costs
LEAST = 0.90  # of what deserves the mark, and of what does not

# A "no" that ends something, as in a form: "¿Más de 50 trabajadores? SI NO Si la empresa tiene".
# What comes after it is another sentence. It is not the "no" of "no se exige seguro" or of "poder
# no adjudicador": without that one, the sentence would say something else.
_ANSWERED = re.compile(
    r"\bno\b(?=\s*[.:;)\]☐☒□✓√])"
    r"|(?:(?<=[.:?)\]☐☒□✓√/])|(?<=\bs[ií]))\s*\bno\b(?=\s+(?-i:[A-ZÁÉÍÓÚÑ][a-záéíóúñ]|\d{1,2}[.)]))",
    re.IGNORECASE,
)

type Doubt = dict[str, Any]
type Verdict = dict[str, Any]


def rules(parts: Iterable[str], tender: str) -> str:
    """The sections of the guide about these lists, without its examples of the same tender."""
    wanted = {number for part in parts for number in SECTIONS[part]}
    sections = GUIDE.read_text(encoding="utf-8").split("\n## ")[1:]
    chosen = [one for one in sections if int(one.split(".")[0]) in wanted]
    return "\n".join(
        line for one in chosen for line in f"## {one}".split("\n") if tender not in line
    )


def near(doubts: Iterable[Doubt], pages: Pages) -> dict[str, tuple[int, ...]]:
    """The pages of the sentences, and one more on each side: a page number is often one off.

    A line without a page gets the whole tender. If not, the judge would have nothing to read.
    """
    found: dict[str, set[int]] = {name: set() for name in pages}
    for doubt in doubts:
        for place in [*doubt["said"]["where"], *(doubt["key"] or {"where": []})["where"]]:
            if place["document"] in pages:
                around = range(place["page"] - 1, place["page"] + 2)
                found[place["document"]] |= {
                    p for p in around if 1 <= p <= len(pages[place["document"]])
                }
    if not any(found.values()):
        return {name: tuple(range(1, len(texts) + 1)) for name, texts in pages.items()}
    return {name: tuple(sorted(numbers)) for name, numbers in found.items()}


def question(
    doubts: list[Doubt], key: dict[str, Any], pages: Pages, whole: bool, again: bool = False
) -> list[Message]:
    """With `again`, it is told what went wrong the first time, and not what it had answered."""
    tender, parts = doubts[0]["tender"], sorted({doubt["list"] for doubt in doubts})
    given = {name: tuple(range(1, len(texts) + 1)) for name, texts in pages.items()}
    texts = [
        shown(name, numbers, pages)
        for name, numbers in (given if whole else near(doubts, pages)).items()
    ]
    lines = [
        f"{part} {number}: {json.dumps(line, ensure_ascii=False)}"
        for part in parts
        for number, line in enumerate(key[part], 1)
    ]
    asked = [
        json.dumps(
            {"doubt": n} | {k: d[k] for k in ("list", "question", "datum", "said", "key")},
            ensure_ascii=False,
        )
        for n, d in enumerate(doubts, 1)
    ]
    task = (JUDGES / "judge.md").read_text(encoding="utf-8") + rules(parts, tender)
    if again:
        asked.append((JUDGES / "again.md").read_text(encoding="utf-8"))
    content = "\n\n".join([*texts, "# The lines of the key", *lines, "# The doubts", *asked])
    return [{"role": "system", "content": task}, {"role": "user", "content": content}]


def read_answers(
    text: str, doubts: list[Doubt], key: dict[str, Any], pages: Pages
) -> list[Verdict]:
    """One verdict for each doubt. What cannot be believed is `unsure`, and says why."""
    try:
        content = json.loads(text[text.find("{") : text.rfind("}") + 1])
    except ValueError as error:
        raise ReportError(f"it is not JSON: {error}") from None
    said = content.get("answers")
    if not isinstance(said, list) or [
        one.get("doubt") for one in said if isinstance(one, dict)
    ] != [*range(1, len(doubts) + 1)]:
        raise ReportError("it does not have one answer for each doubt, in order")
    return [
        _verdict(one, doubt, key[doubt["list"]], pages)
        for one, doubt in zip(said, doubts, strict=True)
    ]


def _was_read(place: dict[str, Any], pages: Pages) -> bool:
    """The sentence shows that the judge read the page. In a table, its columns can be mixed."""
    number, quote = place["page"], place["quote"]
    if type(number) is not int or not isinstance(quote, str):
        return False
    texts = pages.get(place["document"], []) if isinstance(place["document"], str) else []
    if not 1 <= number <= len(texts):
        return False
    text = texts[number - 1]
    return is_across_columns(quote, text) or any(
        is_on_page(quote, one) for one in (text, _ANSWERED.sub(" ", text))
    )


def _verdict(said: dict[str, Any], doubt: Doubt, lines: list[Any], pages: Pages) -> Verdict:
    answer, number = said.get("answer"), said.get("line")
    place = {name: said.get(name) for name in ("document", "page", "quote")}
    verdict = {"answer": answer, "line": "", "where": place, "why": str(said.get("why") or "")}
    problem = ""
    if answer == UNSURE:
        return verdict
    if not isinstance(answer, str) or answer not in ANSWERS[doubt["question"]]:
        problem = f"{answer!r} is not an answer to this question"
    elif answer == SAME and not (isinstance(number, int) and 1 <= number <= len(lines)):
        problem = f"the key has no line {number!r}"
    elif not _was_read(place, pages):
        problem = "its sentence is not on its page"
    elif not str(verdict["why"]).strip():
        problem = "it gives no reason"
    if problem:
        return verdict | {"answer": UNSURE, "problem": problem, "refused": answer}
    return verdict | ({"line": lines[number - 1]["what"]} if answer == SAME and number else {})


def settle(
    model: Model,
    doubts: list[Doubt],
    key: dict[str, Any],
    pages: Pages,
    whole: bool,
    again: bool = False,
) -> list[Verdict]:
    trace, messages = Trace(model), question(doubts, key, pages, whole, again)
    for name in ("judge", "judge, again"):
        answer = trace.ask(name, messages)
        try:
            if answer.cut_short:
                raise ReportError("it reached the maximum length, so it is not whole")
            return read_answers(answer.text, doubts, key, pages)
        except ReportError as error:
            more = f"That answer cannot be used: {error}. Write it again, whole."
            messages = [*messages, answer.message, {"role": "user", "content": more}]
    return [
        {"answer": UNSURE, "line": "", "where": {}, "why": "", "problem": "no answer could be read"}
    ] * len(doubts)


def agreement(verdicts: dict[str, Verdict], sample: dict[str, Verdict]) -> dict[str, Any]:
    """How often the judge is right, apart for what deserves the mark and for what does not.

    A judge that says yes to everything looks good if most lines are good, so one figure is not
    enough. "Unsure" is never right.
    """

    def right(one: str, wanted: set[str]) -> bool:
        said, known = verdicts[one], sample[one]
        if known["answer"] == SAME and said["line"] != known["line"]:
            return False
        return said["answer"] != UNSURE and (said["answer"] in wanted) == (
            known["answer"] in wanted
        )

    deserve = [one for one in sample if sample[one]["answer"] in CREDIT]
    rest = [one for one in sample if one not in deserve]
    untrue = [one for one in sample if sample[one]["answer"] in UNTRUE]
    rates = {
        "deserve the mark": (sum(right(one, CREDIT) for one in deserve), len(deserve)),
        "do not deserve it": (sum(right(one, CREDIT) for one in rest), len(rest)),
    }
    return {
        **rates,
        "untrue": (sum(right(one, UNTRUE) for one in untrue), len(untrue)),
        "unsure": sum(verdicts[one]["answer"] == UNSURE for one in sample),
        "accepted": all(total and good / total >= LEAST for good, total in rates.values()),
    }


def new_model(settings: Settings, name: str, group: str, work: Path, limit: float) -> Model:
    budget = Budget(
        work / "ledger.jsonl",
        f"{name}, {group}",
        settings.report_limit,
        settings.report_calls,
        limit,
    )
    return Model(settings, budget, Recordings(work / "answers" / name))


def main(arguments: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("name", choices=sorted(path.stem for path in JUDGES.glob("*.toml")))
    parser.add_argument("doubts", type=Path)
    parser.add_argument("documents", type=Path)
    parser.add_argument("--work", type=Path, required=True)
    parser.add_argument("--limit", type=float, required=True, help="dollars, for all the judges")
    parser.add_argument("--keys", type=Path, default=KEYS)
    parser.add_argument("--whole", action="store_true")
    parser.add_argument("--again", action="store_true", help="what it could not settle before")
    parser.add_argument("--against", type=Path, help="the sample already settled")
    parser.add_argument("--workers", type=int, default=6)
    parser.add_argument("--spend", action="store_true")
    parser.add_argument("--address", help="another address, to rehearse with an imitation")
    options = parser.parse_args(arguments)
    if options.work.resolve().is_relative_to(REPOSITORY):
        parser.error("--work has to be out of the repository: it will have texts of the tenders")
    settings = read_settings(JUDGES / f"{options.name}.toml")
    if settings.model == read_settings().model:
        parser.error("the model of the agents cannot be its own judge")
    if options.address:
        settings = replace(settings, address=options.address)
    doubts: dict[str, Doubt] = json.loads(options.doubts.read_text())
    file = options.work / f"{options.name}.json"
    done: dict[str, Verdict] = json.loads(file.read_text()) if file.exists() else {}
    left = [name for name in doubts if name not in done]
    groups = {name: [name] for name in left}
    if options.whole:
        groups = {}
        for name in left:
            groups.setdefault(doubts[name]["tender"], []).append(name)
    most = min(len(groups) * settings.report_limit, options.limit)
    print(
        f"{len(doubts)} doubts, {len(left)} left in {len(groups)} questions, {most:.2f} $ at most"
    )
    pages = {one: pages_of(options.documents / one) for one in {doubts[n]["tender"] for n in left}}
    keys = {one: read_key(options.keys / f"{one}.json") for one in pages}
    problems: list[str] = []

    def attend(group: str) -> None:
        if len(problems) >= FAILURES:
            return
        names = groups[group]
        asked = [doubts[name] for name in names]
        tender = asked[0]["tender"]
        model = new_model(settings, options.name, group, options.work, options.limit)
        try:
            found = settle(model, asked, keys[tender], pages[tender], options.whole, options.again)
        except (LimitReachedError, ModelError) as error:
            problems.append(f"{group}: {error}")
            return
        for name, verdict in zip(names, found, strict=True):
            done[name] = doubts[name] | verdict | {"by": settings.model}

    if options.spend and left:
        with ThreadPoolExecutor(options.workers) as pool:
            list(pool.map(attend, groups))
        file.write_text(json.dumps(done, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
        print("\n".join(problems))
        print(f"{Budget(options.work / 'ledger.jsonl', '', 0, 0, 0).round_spent():.4f} $ in total")
    elif left:
        size = sum(
            len(m["content"])
            for g in groups.values()
            for m in question(
                [doubts[n] for n in g],
                keys[doubts[g[0]]["tender"]],
                pages[doubts[g[0]]["tender"]],
                options.whole,
                options.again,
            )
        )
        print(f"{size} characters to send")
    if options.against and not [name for name in doubts if name not in done]:
        found = agreement(done, json.loads(options.against.read_text()))
        for name, figure in found.items():
            text = f"{figure[0]} of {figure[1]}" if isinstance(figure, tuple) else str(figure)
            print(f"  {name:18} {text}")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
