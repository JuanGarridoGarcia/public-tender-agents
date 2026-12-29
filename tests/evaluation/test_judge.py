"""The judge gets what it needs, is not believed without a check, and never costs more than allowed.

The document is a real one. What the judge answers is made up here, because no real judge can be
asked to be lazy or to break its answers.
"""

import json
import re
import shutil
from collections.abc import Callable, Iterator
from dataclasses import replace
from pathlib import Path
from typing import Any

import pypdfium2 as pdfium
import pytest

from evaluation import judge
from tender_agents.settings import read_settings
from tests.client.imitation import Imitation, running
from tests.documents.pages import ANNOUNCEMENT

TENDER = "20845616"  # a real one, that the guide uses as an example. Its documents here are others
PLACE: dict[str, Any] = {
    "document": "administrative",
    "page": 2,
    "quote": "Económico (Ponderación: 60%)",
}


def _line(what: str, *where: dict[str, Any]) -> dict[str, Any]:
    return {"kind": "certificate", "what": what, "data": {}, "where": list(where)}


KEY: dict[str, Any] = {
    "tender": TENDER,
    "requirements": [_line(f"Requirement number {number}", PLACE) for number in range(1, 5)],
    "risks": [_line("Risk that only the key knows", PLACE)],
    "price": [],
    "documents": [],
}


def _doubt(what: str, page: int = 2, about: int = 0, **more: Any) -> dict[str, Any]:
    """A line of the report. With `about`, the doubt is one datum of that line of the key."""
    where = [PLACE | {"page": page}] if page else []
    return {
        "tender": TENDER,
        "list": "requirements",
        "question": "datum" if about else "line",
        "datum": "name" if about else "",
        "said": _line(what, *where),
        "key": KEY["requirements"][about - 1] if about else None,
    } | more


DOUBTS = {
    "a": _doubt("First doubt"),
    "b": _doubt("Second doubt"),
    "c": _doubt("Third doubt", about=2),
    "d": _doubt("Fourth doubt", about=3),
    "e": _doubt("Fifth doubt"),
}
Run = Callable[..., int]


def says(answer: Any, number: int = 1, **more: Any) -> dict[str, Any]:
    return {"doubt": number, "answer": answer, "why": "Because."} | PLACE | more


def reply(*answers: dict[str, Any], name: str = "Parasail", **more: Any) -> dict[str, Any]:
    text = f"```json\n{json.dumps({'answers': answers}, ensure_ascii=False)}\n```"
    return {"provider": name, "choices.0.message.content": text} | more


@pytest.fixture
def openrouter(monkeypatch: pytest.MonkeyPatch) -> Iterator[Imitation]:
    monkeypatch.setenv("OPENROUTER_API_KEY", "sk-or-v1-made-up-key-of-the-tests")
    with running() as imitation:
        yield imitation


@pytest.fixture
def run(openrouter: Imitation, monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> Run:
    real = judge.new_model
    monkeypatch.setattr(judge, "new_model", lambda *of: replace(real(*of), wait=lambda _: None))
    (tmp_path / TENDER).mkdir()
    (tmp_path / "keys").mkdir()
    (tmp_path / f"keys/{TENDER}.json").write_text(json.dumps(KEY), encoding="utf-8")
    with pdfium.PdfDocument(ANNOUNCEMENT) as document:
        document.save(tmp_path / TENDER / "administrative.pdf")
        document.new_page(600, 800, 0)  # so the two documents are not the same
        document.save(tmp_path / TENDER / "technical.pdf")

    def start(
        *more: str, doubts: Any = None, name: str = "deepseek", limit: float = 1, workers: int = 1
    ) -> int:
        (tmp_path / "doubts.json").write_text(json.dumps(doubts or {"a": DOUBTS["a"]}))
        own = ["--work", str(tmp_path / "work"), "--keys", str(tmp_path / "keys")]
        own += ["--address", openrouter.address, "--limit", str(limit), "--workers", str(workers)]
        return judge.main([name, str(tmp_path / "doubts.json"), str(tmp_path), *own, *more])

    return start


def _verdicts(folder: Path, name: str = "deepseek") -> dict[str, Any]:
    found: dict[str, Any] = json.loads((folder / f"work/{name}.json").read_text(encoding="utf-8"))
    return found


def _sent(openrouter: Imitation, number: int = 0) -> tuple[str, str]:
    system, user = openrouter.questions[number]["messages"][:2]
    return system["content"], user["content"]


def _pages(text: str) -> list[tuple[str, int]]:
    marks = re.findall(r"^\[(\w+) document, page (\d+)\]$", text, flags=re.MULTILINE)
    return [(name, int(number)) for name, number in marks]


# T4.23
def test_the_judge_has_all_the_lines_of_the_list_and_the_pages(
    openrouter: Imitation, run: Run
) -> None:
    openrouter.plan = [reply(says("ignored"))]
    assert run("--spend") == 0
    task, given = _sent(openrouter)
    # Its answer names a line by its number, so each number has to be the right one.
    lines = re.findall(r"^requirements (\d+): .*Requirement number (\d+)", given, re.M)
    assert lines == [(str(n), str(n)) for n in range(1, 5)]
    assert '{"doubt": 1, ' in given
    assert "Risk that only the key knows" not in given  # it is another list
    assert _pages(given) == [("administrative", 1), ("administrative", 2), ("administrative", 3)]
    assert PLACE["quote"] in given
    sections = [int(number) for number in re.findall(r"^## (\d+)\.", task, re.M)]
    assert sections == [1, 2, 3, 5]
    assert TENDER not in task  # the examples of the same tender would give the answer
    assert "20867219" in task  # and the others are there


# T4.23
@pytest.mark.parametrize("whole", [False, True])
def test_the_whole_tender_is_given_when_asked_or_when_there_is_no_page(
    openrouter: Imitation, run: Run, whole: bool
) -> None:
    openrouter.plan = [reply(says("ignored"))]
    doubt = _doubt("No page") if whole else _doubt("No page", page=0)
    assert run("--spend", *["--whole"] * whole, doubts={"a": doubt}) == 0
    pages = [("administrative", n) for n in (1, 2, 3)] + [("technical", n) for n in (1, 2, 3, 4)]
    assert _pages(_sent(openrouter)[1]) == pages


# T4.23
def test_the_pages_are_those_of_the_report_and_those_of_the_key(
    openrouter: Imitation, run: Run
) -> None:
    openrouter.plan = [reply(says("right"))]
    doubt = _doubt("A datum", about=1)
    doubt["said"]["where"] = [{"document": "technical", "page": 4, "quote": "A sentence"}]
    doubt["key"] = KEY["requirements"][0] | {"where": [PLACE | {"page": 1}]}
    assert run("--spend", doubts={"a": doubt}) == 0
    expected = [("administrative", 1), ("administrative", 2), ("technical", 3), ("technical", 4)]
    assert _pages(_sent(openrouter)[1]) == expected


# T4.23
def test_the_judge_is_not_told_who_wrote_the_line(openrouter: Imitation, run: Run) -> None:
    openrouter.plan = [reply(says("ignored"))]
    doubt = _doubt("A line", system="whole-low", run="20845616-2", model="Qwen")
    assert run("--spend", doubts={"a": doubt}) == 0
    sent = json.dumps(openrouter.questions[0]["messages"]).lower()
    assert not [word for word in ("whole-low", "20845616-2", "qwen") if word in sent]


# T4.24
@pytest.mark.parametrize(
    ("said", "answer", "line"),
    [
        (says("same", line=4), "same", "Requirement number 4"),
        (says("missed"), "missed", ""),
        (says("false"), "false", ""),
        (says("unsure", quote=None, page=None), "unsure", ""),
        (says("missed", line=2), "missed", ""),
        (says("ignored", quote="Tipo de procedimiento: Criterios de adjudicación"), "unsure", ""),
        (
            says("ignored", quote="Plazo para la recepción de ofertas de participación"),
            "ignored",
            "",
        ),
        (says("ignored", why=""), "unsure", ""),
        (says("same", line=5), "unsure", ""),  # the key has four lines
        (says("same", line=0), "unsure", ""),
        (says("same"), "unsure", ""),
        (says("right"), "unsure", ""),  # a word of the other question
        (says("probably"), "unsure", ""),
        (says(["same"]), "unsure", ""),
        (says("ignored", quote="una frase que nadie escribió nunca"), "unsure", ""),
        (says("ignored", quote=None), "unsure", ""),
        (says("ignored", page=1), "unsure", ""),  # the sentence is on page 2
        (says("ignored", page="2"), "unsure", ""),
        (says("ignored", document="another"), "unsure", ""),
    ],
)
def test_what_cannot_be_believed_is_unsure(
    openrouter: Imitation, run: Run, tmp_path: Path, said: dict[str, Any], answer: str, line: str
) -> None:
    openrouter.plan = [reply(said)]
    assert run("--spend") == 0
    verdict = _verdicts(tmp_path)["a"]
    assert (verdict["answer"], verdict["line"]) == (answer, line)
    assert ("problem" in verdict) == (answer == "unsure" != said["answer"])


# T4.24
@pytest.mark.parametrize(
    ("page", "quote", "read"),
    [  # The first ones are of real forms, and the judge was right in all of them (E-069)
        (
            "¿Tiene más de 50 trabajadores? SI NO Si la empresa tiene más",
            "Si la empresa tiene",
            True,
        ),
        (
            "Garantía provisional: No Garantía complementaria : No",
            "Garantía complementaria : No",
            True,
        ),
        (
            "14.1 Garantía provisional. No. 14.2 Garantía definitiva. Sí.",
            "14.2 Garantía definitiva",
            True,
        ),
        ("8.1.- Prórrogas. No 8.2.- Programa de trabajo. No.", "8.2.- Programa de trabajo", True),
        (
            "ofertas √ SI ☐ NO Criterios de valoración √ Art. 85",
            "Criterios de valoración √ Art. 85",
            True,
        ),
        ("No se exige seguro alguno", "se exige seguro alguno", False),
        ("Clasificación. NO SE EXIGE SEGURO ALGUNO", "SE EXIGE SEGURO ALGUNO", False),
        (
            "un poder no Administración Pública de acuerdo",
            "Administración Pública de acuerdo",
            False,
        ),
        ("sin No. Seguro de vida ni Seguro de daños propios", "Seguro de daños propios", False),
        # E-074
        ("PREVISTAS. No Procede 15.- PENALIDADES.", "Procede 15.- PENALIDADES", False),
        ("Seguro: NO. Garantía definitiva: SÍ", "Seguro: Garantía definitiva: SÍ", False),
    ],
)
def test_the_no_of_a_box_is_not_part_of_the_next_sentence(
    page: str, quote: str, read: bool
) -> None:
    text = json.dumps({"answers": [says("ignored", page=1, quote=quote)]})
    [found] = judge.read_answers(text, [DOUBTS["a"]], KEY, {"administrative": [page]})
    assert found["answer"] == ("ignored" if read else "unsure")


# T4.24
def test_a_datum_has_its_own_answers(openrouter: Imitation, run: Run, tmp_path: Path) -> None:
    openrouter.plan = [reply(says("missing")), reply(says("same", line=3))]
    assert run("--spend", doubts={one: DOUBTS[one] for one in "cd"}) == 0
    assert [one["answer"] for one in _verdicts(tmp_path).values()] == ["missing", "unsure"]


# T4.24
@pytest.mark.parametrize(
    "bad",
    [
        reply(says("ignored"), **{"choices.0.message.content": "I think that it is right"}),
        reply(says("ignored"), **{"choices.0.finish_reason": "length"}),
        reply(says("ignored"), says("ignored", 2)),
        reply(says("ignored", 7)),
        reply(),
    ],
)
def test_an_answer_that_cannot_be_read_has_one_more_chance(
    openrouter: Imitation, run: Run, tmp_path: Path, bad: dict[str, Any]
) -> None:
    openrouter.plan = [bad, reply(says("missed")), bad, bad]
    assert run("--spend", doubts={one: DOUBTS[one] for one in "ab"}) == 0
    assert [one["answer"] for one in _verdicts(tmp_path).values()] == ["missed", "unsure"]
    assert len(openrouter.questions) == 4
    said = [message["role"] for message in openrouter.questions[1]["messages"]]
    assert said == ["system", "user", "assistant", "user"]  # it sees what was wrong


# T4.24
def test_several_answers_go_to_their_doubts(
    openrouter: Imitation, run: Run, tmp_path: Path
) -> None:
    good = [says("ignored", 1), says("missed", 2), says("right", 3)]
    crossed = [good[1], good[0], good[2]]
    google = "Google AI Studio"
    openrouter.plan = [reply(*crossed, name=google), reply(*good, name=google)]
    assert run("--spend", "--whole", doubts={o: DOUBTS[o] for o in "abc"}, name="gemini") == 0
    found = {name: one["answer"] for name, one in _verdicts(tmp_path, "gemini").items()}
    assert found == {"a": "ignored", "b": "missed", "c": "right"}


# The sample as it is: some deserve the mark, more do not, and very few are untrue
SAMPLE = {
    **{f"same {n}": {"answer": "same", "line": f"line {n}"} for n in range(10)},
    **{f"right {n}": {"answer": "right", "line": ""} for n in range(10)},
    **{f"ignored {n}": {"answer": "ignored", "line": ""} for n in range(15)},
    **{f"missing {n}": {"answer": "missing", "line": ""} for n in range(12)},
    **{f"untrue {n}": {"answer": ("false", "wrong", "false")[n], "line": ""} for n in range(3)},
}


def _changed(names: list[str], **to: str) -> dict[str, Any]:
    return SAMPLE | {name: SAMPLE[name] | to for name in names}


# T4.25
@pytest.mark.parametrize(
    ("verdicts", "deserve", "rest", "untrue", "accepted"),
    [
        (SAMPLE, 20, 30, 3, True),
        # Two and three mistakes are exactly 90 % of each group, and one more is not enough.
        (_changed(["right 0", "right 1"], answer="missing"), 18, 30, 3, True),
        (_changed(["right 0", "right 1", "right 2"], answer="missing"), 17, 30, 3, False),
        (_changed([f"missing {n}" for n in range(3)], answer="right"), 20, 27, 3, True),
        (_changed([f"missing {n}" for n in range(4)], answer="right"), 20, 26, 3, False),
        # It is about another line of the key: the mark would go to the wrong one.
        (_changed([f"same {n}" for n in range(3)], line="another"), 17, 30, 3, False),
        # The mark is the same, but not what it says of a line that is not true.
        (_changed(["untrue 0"], answer="ignored"), 20, 30, 2, True),
        (_changed(["ignored 0"], answer="missed"), 20, 30, 3, True),
        (_changed([f"ignored {n}" for n in range(4)], answer="unsure"), 20, 26, 3, False),
        (_changed(list(SAMPLE), answer="same", line="line 0"), 11, 0, 0, False),  # always yes
        (_changed(list(SAMPLE), answer="false"), 0, 30, 3, False),  # always no
        (_changed(list(SAMPLE), answer="unsure"), 0, 0, 0, False),
    ],
)
def test_a_lazy_judge_is_not_accepted(
    verdicts: dict[str, Any], deserve: int, rest: int, untrue: int, accepted: bool
) -> None:
    found = judge.agreement(verdicts, SAMPLE)
    assert found["deserve the mark"] == (deserve, 20)
    assert found["do not deserve it"] == (rest, 30)
    assert found["untrue"] == (untrue, 3)
    assert found["accepted"] is accepted
    assert found["unsure"] == sum(one["answer"] == "unsure" for one in verdicts.values())


# T4.25
def test_a_sample_without_one_of_the_groups_accepts_nobody() -> None:
    only = {name: one for name, one in SAMPLE.items() if name.startswith("right")}
    assert judge.agreement(only, only)["accepted"] is False


# T4.25
def test_the_agreement_is_told_at_the_end(
    openrouter: Imitation, run: Run, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    known = {"a": {"answer": "missed", "line": ""}, "c": {"answer": "right", "line": ""}}
    (tmp_path / "known.json").write_text(json.dumps(known))
    openrouter.plan = [reply(says("missed")), reply(says("wrong"))]
    doubts = {one: DOUBTS[one] for one in "ac"}
    assert run("--spend", "--against", str(tmp_path / "known.json"), doubts=doubts) == 0
    told = " ".join(capsys.readouterr().out.split())
    assert "do not deserve it 1 of 1" in told
    assert "deserve the mark 0 of 1" in told
    assert "accepted False" in told


# T4.26
def test_nothing_is_paid_without_the_order(
    openrouter: Imitation, run: Run, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert run(doubts=DOUBTS) == 0
    assert not openrouter.questions
    assert not (tmp_path / "work").exists()
    told = capsys.readouterr().out
    assert "5 doubts, 5 left in 5 questions, 0.30 $ at most" in told
    assert int(re.findall(r"(\d+) characters to send", told)[0]) > 10_000


# T4.26
def test_what_was_paid_is_not_paid_again(
    openrouter: Imitation, run: Run, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    openrouter.always = {"parasail/fp8": reply(says("ignored"))}
    two = {one: DOUBTS[one] for one in "ab"}
    assert run("--spend", doubts=two) == 0
    first = _verdicts(tmp_path)
    # Whoever reads the answer later sees the question, and who answered.
    assert first["b"].items() >= DOUBTS["b"].items()
    assert first["b"]["by"] == "deepseek/deepseek-v4.1-flash-1214"
    assert run("--spend", doubts=DOUBTS) == 0
    assert "5 doubts, 3 left" in capsys.readouterr().out
    assert len(openrouter.questions) == 5
    (tmp_path / "work/deepseek.json").unlink()  # the answers are still saved
    assert run("--spend", doubts=two) == 0
    assert len(openrouter.questions) == 5
    assert _verdicts(tmp_path) == first


# T4.26
def test_the_limit_is_of_all_the_judges_together(
    openrouter: Imitation, run: Run, capsys: pytest.CaptureFixture[str]
) -> None:
    openrouter.always = {
        "parasail/fp8": reply(says("ignored")),
        "mistral/zdr": reply(says("ignored"), name="Mistral"),
    }
    assert run("--spend", doubts=DOUBTS) == 0
    asked = len(openrouter.questions)
    # There would be room for a question of the second judge if the first had not spent.
    assert run("--spend", doubts=DOUBTS, name="mistral", limit=0.01) == 1
    assert len(openrouter.questions) == asked
    assert "the round" in capsys.readouterr().out
    assert run("--spend", doubts=DOUBTS, name="mistral") == 0  # with room, it goes on
    assert len(openrouter.questions) == asked + 5


# T4.26
def test_three_failures_stop_it(openrouter: Imitation, run: Run, tmp_path: Path) -> None:
    stranger = reply(says("ignored"), name="Another")  # it charges, and it is not who was asked
    openrouter.always = {"parasail/fp8": stranger, "deepinfra/fp8": stranger}
    assert run("--spend", doubts=DOUBTS) == 1
    assert len(openrouter.questions) == 3
    assert _verdicts(tmp_path) == {}  # what failed is asked again, and is not `unsure`


# T4.26
def test_one_failure_does_not_stop_it(openrouter: Imitation, run: Run, tmp_path: Path) -> None:
    openrouter.plan = [reply(says("ignored"), name="Another")]
    openrouter.always = {"parasail/fp8": reply(says("ignored"))}
    assert run("--spend", doubts=DOUBTS) == 1
    assert list(_verdicts(tmp_path)) == ["b", "c", "d", "e"]


# T4.26
def test_the_agents_do_not_judge_themselves(
    openrouter: Imitation, run: Run, monkeypatch: pytest.MonkeyPatch
) -> None:
    names = sorted(path.stem for path in judge.JUDGES.glob("*.toml"))
    assert names == ["deepseek", "gemini", "mistral"]
    family = read_settings().model.split("/")[0]
    models = [read_settings(judge.JUDGES / f"{name}.toml").model for name in names]
    assert family not in [model.split("/")[0] for model in models]
    own = read_settings()
    monkeypatch.setattr(judge, "read_settings", lambda *_: own)
    with pytest.raises(SystemExit):
        run("--spend")
    assert not openrouter.questions


# T4.26
def test_the_texts_of_the_tenders_stay_out_of_the_repository(
    openrouter: Imitation, run: Run
) -> None:
    with pytest.raises(SystemExit):
        run("--spend", "--work", str(judge.REPOSITORY / "work"))
    assert not openrouter.questions


# T4.26
@pytest.mark.parametrize("name", ["deepseek", "mistral"])
def test_each_judge_only_gets_what_it_accepts(openrouter: Imitation, run: Run, name: str) -> None:
    """Mistral refuses the temperature, and the others need the one that was measured (E-036)."""
    openrouter.plan = [reply(says("ignored"), name={"mistral": "Mistral"}.get(name, "Parasail"))]
    assert run("--spend", name=name) == 0
    assert openrouter.questions[0].get("temperature") == (None if name == "mistral" else 1.0)
    assert ("temperature" in openrouter.questions[0]) == (name == "deepseek")


# T4.40
def test_the_second_time_it_is_told_what_went_wrong_and_not_what_it_had_said(
    openrouter: Imitation, run: Run, tmp_path: Path
) -> None:
    first = says("ignored", quote="una frase que nadie escribió nunca", why="A first reason.")
    openrouter.plan = [reply(first), reply(says("missed"))]
    assert run("--spend") == 0
    assert _verdicts(tmp_path)["a"]["answer"] == "unsure"
    shutil.move(tmp_path / "work", tmp_path / "first")
    assert run("--spend", "--again") == 0
    assert _verdicts(tmp_path)["a"]["answer"] == "missed"
    before, now = (_sent(openrouter, number) for number in (0, 1))
    note = (judge.JUDGES / "again.md").read_text(encoding="utf-8")
    assert now == (before[0], f"{before[1]}\n\n{note}")
    assert len(openrouter.questions[1]["messages"]) == 2
    assert first["quote"] not in now[1]
    assert first["why"] not in now[1]
