"""The price model: the reader of its trees, its range, how it learns, and the whole program.

The trees are small and learn from the real awards of `tests/fixtures/awards`. No test asks for a
mark: whether the model beats its rivals is in `training/results/model.json`.
"""

import json
from dataclasses import astuple
from pathlib import Path
from typing import Any

import numpy as np
import pytest

from tender_agents.engine import Engine
from tender_agents.forecast import NUMBERS, TOGETHER, PriceModel
from tender_agents.past import open_past
from tender_agents.prices import MOST, prepare
from tests.image.test_image import AS_LAMBDA, IMAGE, docker
from tests.ingest.conftest import MONTHS, load_pages
from tests.training.conftest import ANSWERS, examples, said, small_trees, some
from training import model
from training.model import NAMES, Model, advantage, grow
from training.rivals import EXAM, RIVALS, TUNE, Guess, Numbers, Table, errors


def read_back(trained: Model, folder: Path, engine: Path) -> PriceModel:
    trained.save(folder / "model")
    return PriceModel(folder / "model", engine)


def forecasts(reader: PriceModel, rows: Table) -> Numbers:
    return np.array([astuple(reader.forecast(example)) for example in examples(rows)])


def absurd(rows: Table) -> Table:
    """In each award, some facts are empty, or have a value that nobody has seen."""
    draw = np.random.default_rng(0)
    titles = ["", "|", "ñ" * 9999, "服务器 🚀", "xqzt 2025 \x00", "SUMINISTRO suministro " * 99]
    found = {name: column.copy() for name, column in rows.items()}
    for i in range(len(rows["tender"])):
        for name in ("title", "lot_title"):
            if draw.random() < 0.5:
                found[name][i] = draw.choice(titles)
        for name in draw.choice([*NAMES, *NUMBERS], 8, replace=False):
            if name in NAMES:
                found[name][i] = draw.choice(["none", "?"])
            elif name == "budget":
                found[name][i] = draw.choice([0.01, 1e12])
            else:
                found[name][i] = draw.choice([np.nan, 0, -1e9, 1e9, 1e-40, np.inf])
    return found


# T3.7
def test_the_system_says_the_same_as_the_libraries(
    trained: Model, ask: Table, tmp_path: Path, engine: Path
) -> None:
    reader = read_back(trained, tmp_path, engine)
    assert all(trees.lists for trees in reader.trees.values()), "no question about a name"
    for rows in (ask, absurd(ask)):
        expected = said(trained.guess(rows))
        assert forecasts(reader, rows) == pytest.approx(expected, abs=1e-12)
        # It is not the same because they always say the same.
        assert len(np.unique(expected[:, 0])) > 100
        assert 0 < np.mean(expected[:, 1] == 0) < 1, "only one of the two high ends was tried"


# T3.7
@pytest.mark.parametrize("budget", [None, 0, -5, float("nan"), float("inf")])
def test_without_a_budget_there_is_no_forecast(
    budget: float | None, trained: Model, ask: Table, tmp_path: Path, engine: Path
) -> None:
    reader = read_back(trained, tmp_path, engine)
    with pytest.raises(ValueError, match="budget"):
        reader.forecast(examples(ask)[0] | {"budget": budget})


# T3.14
@pytest.mark.parametrize("broken", ["missing", "empty", "cut", "another thing"])
def test_a_broken_model_gives_an_error_and_never_a_number(
    broken: str, trained: Model, tmp_path: Path, engine: Path
) -> None:
    trained.save(tmp_path)
    path = tmp_path / "single.cbm"
    whole = path.read_bytes()
    assert Engine(path, engine)
    if broken == "missing":
        path.unlink()
    else:
        content = {"empty": b"", "cut": whole[: len(whole) // 2], "another thing": b"x" * 999}
        path.write_bytes(content[broken])
    with pytest.raises(RuntimeError, match=r"\w"):
        PriceModel(tmp_path, engine)


# T3.14
def test_a_model_that_learnt_with_other_facts_is_not_asked(
    trained: Model, ask: Table, tmp_path: Path, engine: Path
) -> None:
    reader = read_back(trained, tmp_path, engine)
    facts = reader.facts(examples(ask)[0])
    numbers = facts.numbers[len(facts.names) : -1]
    assert 0 < reader.single(facts) < 1
    for wrong in (
        (numbers[1:], facts.names),
        ([*numbers, 0], facts.names),
        (numbers, facts.names[1:]),
        (numbers, [*facts.names, "none"]),
    ):
        with pytest.raises(ValueError, match="other facts"):
            reader.engine.ask(*wrong)


# T3.15
def test_the_buyer_with_the_sector_only_moves_the_range(trained: Model, learn: Table) -> None:
    whole = trained.guess(learn)
    other = np.random.default_rng(0).permutation(learn[TOGETHER])
    changed = trained.guess(learn | {TOGETHER: other})
    assert np.array_equal(changed.single, whole.single)
    assert np.mean(changed.high != whole.high) > 0.1
    # The middle only moves when the new range leaves it out.
    inside = (whole.middle > changed.low) & (whole.middle < changed.high)
    assert inside.mean() > 0.8
    kept = (whole.middle > whole.low) & (whole.middle < whole.high) & inside
    assert np.array_equal(changed.middle[kept], whole.middle[kept])


# T3.8
@pytest.mark.parametrize("points", [-2, 2])
def test_the_range_follows_what_happened_the_year_before(points: int, learn: Table) -> None:
    """If the trees had already seen that year, they would not notice that it was different."""
    year = learn["known_from"] >= np.datetime64("2023-06-01")
    assert 200 < year.sum() < len(year) / 2
    other = np.clip(learn["discount"] + points / 100, 0, MOST)
    changed = learn | {"discount": np.where(year, other, learn["discount"])}
    with small_trees():
        before, after = Model.learn(learn).move, Model.learn(changed).move
    assert np.subtract(after, before) == pytest.approx([points / 100] * 2, abs=0.0026)


# T3.8
def test_the_correction_does_not_use_what_was_not_known(learn: Table) -> None:
    """The awards of older tenders that were not known when that year began."""
    cut = np.datetime64("2023-06-01")
    late = (learn["known_from"] < cut) & (learn["day"] >= cut)
    assert late.sum() > 50
    changed = learn | {"discount": np.where(late, 0.9, learn["discount"])}
    with small_trees():
        assert Model.learn(changed).move == Model.learn(learn).move


def always(learn: Table, single: Any, **values: float) -> Model:
    """A model whose trees have no questions: they say the same about every tender."""
    facts, numbers = model.Facts.learn(learn)
    return Model(
        facts,
        single,
        {
            name: grow(model.END | {"num_iterations": 1}, numbers, np.full(len(numbers), value))
            for name, value in values.items()
        },
    )


# T3.8
def test_the_high_end_is_passed_as_many_times_as_it_says(learn: Table) -> None:
    _, numbers = model.Facts.learn(learn)
    real = learn["discount"][~np.isnan(learn["discount"])]
    for low, goal in ((0.004, 0.2), (0.02, 0.1)):
        fixed = always(learn, None, low=low, one_in_five=0.2, one_in_ten=0.3)
        _, high = fixed.ends(numbers, fixed.missing(numbers, learn["discount"]))
        [end] = np.unique(high)
        assert np.mean(real > end) <= goal
        assert np.mean(real > end - 0.01) > goal, "a shorter range was enough"
        # There is nobody to correct the other end with.
        assert fixed.missing(numbers, learn["discount"])[low < 0.01] == 0


# T3.8
@pytest.mark.parametrize(
    ("low", "five", "ten", "middle", "expected"),
    [
        # From 0 %, one winner in five passes the high end. If not, one in ten.
        (0.0007, 0.181, 0.25, 0.10, (0, 0.10, 0.19)),
        (0.0190, 0.181, 0.25, 0.10, (0.01, 0.10, 0.25)),
        # A whole number stays as it is, although 0.29 x 100 is 28.999999999999996.
        (0.29, 0.40, 0.58, 0.35, (0.29, 0.35, 0.58)),
        (0.0, 0.07, 0.20, 0.05, (0, 0.05, 0.07)),  # and 0.07 x 100 is 7.000000000000001
        # As it happened with 16676882: 1.8 % with a range from 0 to 1 %.
        (0.0, 0.0095, 0.03, 0.018, (0, 0.01, 0.01)),
        (0.05, 0.10, 0.12, 0.03, (0.05, 0.05, 0.12)),
        # What cannot be.
        (-0.1, 1.3, 1.3, -0.2, (0, 0, 0.95)),
    ],
)
def test_the_range_is_written_in_whole_points(
    low: float, five: float, ten: float, middle: float, expected: tuple[float, ...],
    learn: Table, ask: Table, trained: Model, tmp_path: Path, engine: Path,
) -> None:  # fmt: skip
    fixed = always(learn, trained.single, low=low, one_in_five=five, one_in_ten=ten, middle=middle)
    few = some(ask, slice(3))
    for found in (said(fixed.guess(few)), forecasts(read_back(fixed, tmp_path, engine), few)):
        assert found[:, 1:] == pytest.approx(np.array([expected] * 3))


# T3.9
def test_the_same_awards_give_the_same_file(
    trained: Model, learn: Table, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    files = []
    for threads in (None, 1, 3):
        if threads:
            monkeypatch.setitem(model.ALWAYS, "num_threads", threads)
            monkeypatch.setitem(model.SINGLE, "thread_count", threads)
        with small_trees():
            again = Model.learn(learn) if threads else trained
        again.save(tmp_path)
        files.append(tuple(file.read_bytes() for file in sorted(tmp_path.iterdir())))
    assert len(set(files)) == 1


# T3.9
def test_the_model_does_not_see_what_it_is_asked(trained: Model, ask: Table) -> None:
    whole = said(trained.guess(ask))
    backwards = ask | {column: ask[column][::-1] for column in ANSWERS}
    assert np.array_equal(said(trained.guess(backwards)), whole)
    few = np.arange(0, len(whole), 7)
    assert np.array_equal(said(trained.guess(some(ask, few))), whole[few])


# T3.9
def test_the_model_uses_every_fact(trained: Model, learn: Table) -> None:
    whole = said(trained.guess(learn))
    draw = np.random.default_rng(0).permutation(len(whole))
    # The first five digits of `cpv` are a fact, and `it` comes from the first two.
    facts = set(learn) - {"tender", "lot", "known_from", "cpv", "it", *ANSWERS}
    assert len(facts) == 27
    for fact in facts:
        moved = np.abs(said(trained.guess(learn | {fact: learn[fact][draw]})) - whole)
        assert moved.max() > 0.001, f"{fact} does not count"


# T3.9
def test_the_model_learns(trained: Model, learn: Table) -> None:
    """With the awards it has seen. How well it does with others is in the results."""
    size = len(learn["single"])
    empty = np.zeros(size)
    nothing = Guess(
        np.full(size, learn["single"].mean()),
        empty,
        np.full(size, np.nanmedian(learn["discount"])),
        empty,
    )
    ours, theirs = errors(learn, trained.guess(learn)), errors(learn, nothing)
    for answer in ("single", "discount"):
        assert np.nanmean(ours[answer]) < 0.9 * np.nanmean(theirs[answer]), answer
    over = (learn["discount"] > trained.guess(learn).middle)[~np.isnan(learn["discount"])]
    assert 0.4 < over.mean() < 0.6, "the middle does not leave half of the winners at each side"


# T3.9
def test_an_award_without_discount_teaches_nothing_about_it(trained: Model, learn: Table) -> None:
    numbers, discount = trained.facts.numbers(learn), learn["discount"]
    real = ~np.isnan(discount)
    assert 0 < real.sum() < len(real)
    with small_trees():
        whole, only = (
            grow(model.MIDDLE, numbers[rows], discount[rows]).predict(numbers)
            for rows in (slice(None), real)
        )
    assert np.array_equal(whole, only)


# T3.9
def test_a_name_with_few_awards_counts_as_unknown(trained: Model, learn: Table) -> None:
    names, times = np.unique(learn["buyer"], return_counts=True)
    one = some(learn, slice(1))
    numbers = {
        name: trained.facts.numbers(one | {"buyer": np.array([name])}).tobytes()
        for name in ("nobody", *(str(names[times == n][0]) for n in (1, 5, times.max())))
    }
    never, once, enough, many = numbers.values()
    assert never == once
    assert len({never, enough, many}) == 3


# T3.10
def test_the_advantage_is_to_miss_less(ask: Table) -> None:
    real = np.nan_to_num(ask["discount"])
    # The wrong one only misses in IT: 10 points, and the bids upside down.
    it = ask["it"]
    right = Guess(ask["single"], real, real, real)
    wrong = Guess(np.abs(it - ask["single"]), real, real + 0.1 * it, real)
    ours = advantage(ask, dict.fromkeys(RIVALS, wrong) | {"model": right})
    theirs = advantage(ask, dict.fromkeys(RIVALS, right) | {"model": wrong})
    for name in RIVALS:
        for answer, size in (("discount", 10), ("single", 100)):
            assert ours["IT"][name][answer] == pytest.approx((size, size))
            assert theirs["IT"][name][answer] == pytest.approx((-size, -size))
            assert 0 < ours["all"][name][answer][0] < ours["all"][name][answer][1] < size


# T3.10
def test_the_whole_program_saves_what_it_measures(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, engine: Path
) -> None:
    monkeypatch.setattr("tender_agents.store.check", lambda *_: ([], []))
    monkeypatch.setattr(model, "RESULTS", tmp_path / "model.json")
    folders = ("past", "prices", "exploration")
    pages = sorted(page for name in folders for page in MONTHS.glob(f"{name}/*/*"))
    store = load_pages(pages, tmp_path / "store")
    with small_trees(awards=1, trees=5):
        model.main(str(store), str(tmp_path / "model"))
    found = json.loads((tmp_path / "model.json").read_text())
    # The same awards as the rivals: they are counted by hand in T3.6.
    assert (found["learnt"], found["all"]["awards"], found["IT"]["awards"]) == (12, 6, 5)

    # The file, with the tenders as the system will find them, misses the same.
    reader = PriceModel(tmp_path / "model", engine)
    with open_past(store) as db:
        prepare(db)
        asked = db.execute(
            """SELECT e.*, a.single, a.discount FROM examples e JOIN answers a
            ON a.tender = e.tender AND a.lot IS NOT DISTINCT FROM e.lot
            WHERE e.known_from BETWEEN $1 AND $2 AND a.known_until > '9000-01-01'""",
            [TUNE, EXAM],
        )
        names = [column[0] for column in asked.description or ()]
        rows = [dict(zip(names, row, strict=True)) for row in asked.fetchall()]
    assert len(rows) == 6
    said_now = [reader.forecast(row) for row in rows]
    single = [100 * (row["single"] - f.single) ** 2 for row, f in zip(rows, said_now, strict=True)]
    discount = [
        100 * abs(row["discount"] - f.middle)
        for row, f in zip(rows, said_now, strict=True)
        if row["discount"] is not None
    ]
    assert found["all"]["model"]["single"] == pytest.approx(np.mean(single))
    assert found["all"]["model"]["discount"] == pytest.approx(np.mean(discount))
    assert len({f.single for f in said_now}) > 1


# T3.11
@pytest.mark.image
def test_the_price_model_works_without_the_libraries(
    trained: Model, ask: Table, tmp_path: Path
) -> None:
    trained.save(tmp_path / "model")
    asked = examples(some(ask, slice(20)))
    (tmp_path / "asked.json").write_text(json.dumps(asked))
    tmp_path.chmod(0o755)
    program = (
        "import json, pathlib, dataclasses, tender_agents.forecast as f;"
        "model = f.PriceModel(pathlib.Path('/model/model'));"
        "asked = json.loads(pathlib.Path('/model/asked.json').read_text());"
        "print(json.dumps([dataclasses.astuple(model.forecast(one)) for one in asked]))"
    )
    printed = docker(
        "run", *AS_LAMBDA, "--network", "none", "--volume", f"{tmp_path}:/model:ro",
        "--entrypoint", "python", IMAGE, "-c", program,
    )  # fmt: skip
    expected = said(trained.guess(some(ask, slice(20))))
    assert np.array(json.loads(printed)) == pytest.approx(expected, abs=1e-12)
