"""The record of the version of the price model, and that no other model answers (D-044)."""

import ast
import json
import shutil
from pathlib import Path

import pytest

from tender_agents import release
from tender_agents.release import FILES, RECORD, released
from tests.image.test_image import IMAGE, docker
from tests.repository.files import ROOT
from tests.training.conftest import examples, small_trees
from training import exam
from training import release as writer
from training.model import Model
from training.rivals import EXAM, Table


@pytest.fixture(scope="module")
def folder(trained: Model, tmp_path_factory: pytest.TempPathFactory) -> Path:
    path = tmp_path_factory.mktemp("release") / "model"
    trained.save(path)
    return path


@pytest.fixture
def record(folder: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """The record of the small model, written by the program that writes the real one."""
    path = tmp_path / "price_model.json"
    monkeypatch.setattr(writer, "RECORD", path)
    writer.main(str(folder), "7", "2025-06-01", str(exam.RESULTS))
    return path


# T3.24
def test_the_model_of_the_record_answers(
    folder: Path, record: Path, trained: Model, ask: Table, engine: Path
) -> None:
    said = released(folder, engine, record).forecast(examples(ask)[0])
    assert said.single == pytest.approx(trained.guess(ask).single[0])


# T3.24
@pytest.mark.parametrize("name", FILES)
@pytest.mark.parametrize("broken", ["one bit", "missing", "another version"])
def test_another_model_never_answers(
    broken: str, name: str, folder: Path, record: Path, learn: Table, tmp_path: Path, engine: Path
) -> None:
    copy = tmp_path / "copy"
    shutil.copytree(folder, copy)
    if broken == "one bit":
        content = bytearray((copy / name).read_bytes())
        content[len(content) // 2] ^= 1
        (copy / name).write_bytes(content)
    elif broken == "missing":
        (copy / name).unlink()
    else:
        with small_trees(trees=5):
            Model.learn(learn).save(tmp_path / "other")
        shutil.copyfile(tmp_path / "other" / name, copy / name)
    with pytest.raises(RuntimeError, match=name):
        released(copy, engine, record)


# T3.24
@pytest.mark.parametrize("left", [(), FILES[:1], FILES[1:]])
def test_a_record_without_a_file_opens_nothing(
    left: tuple[str, ...], folder: Path, record: Path, engine: Path
) -> None:
    content = json.loads(record.read_text())
    content["files"] = {name: content["files"][name] for name in left}
    record.write_text(json.dumps(content))
    with pytest.raises(RuntimeError, match="does not have the files"):
        released(folder, engine, record)


# T3.25
def test_the_record_says_the_truth(folder: Path, record: Path) -> None:
    found, marks = json.loads(RECORD.read_text()), json.loads(exam.RESULTS.read_text())
    written = json.loads(record.read_text())
    assert written["version"] == 7
    for name in FILES:
        assert written["files"][name]["bytes"] == (folder / name).stat().st_size
    # The version in use learnt until the day the exam started, and has its marks.
    assert found["learnt until"] == EXAM.date().isoformat()
    for one in (found, written):
        assert one["learnt from"] == marks["learnt"]
        assert one["marks"] == {
            "from": exam.RESULTS.name,
            "IT": marks["IT"]["model"],
            "all": marks["all"]["model"],
        }
        assert "Ministerio de Hacienda" in one["source"]


# T3.26
def test_no_program_of_the_system_skips_the_fingerprint() -> None:
    programs = [p for p in (ROOT / "src").rglob("*.py") if p.name != Path(release.__file__).name]
    assert len(programs) > 5
    for program in programs:
        for node in ast.walk(ast.parse(program.read_text())):
            if isinstance(node, ast.Call):
                called = getattr(node.func, "id", getattr(node.func, "attr", None))
                assert called != "PriceModel", f"{program.name} opens a model without its record"


# T3.26
@pytest.mark.image
def test_the_record_is_inside_the_image() -> None:
    code = "from tender_agents.release import RECORD; print(RECORD.read_text())"
    said = docker("run", "--rm", "--entrypoint", "python", IMAGE, "-c", code)
    assert json.loads(said) == json.loads(RECORD.read_text())
