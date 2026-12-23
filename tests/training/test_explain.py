"""The explanations of the price model (D-041).

They are checked with a small model and real awards. What is right is calculated here in another
way: with the rows of the table instead of the numbers of the model, and in all the orders.
"""

from itertools import pairwise, permutations
from pathlib import Path
from statistics import fmean
from typing import Any

import pytest

from tender_agents.explain import GROUPS, PLACE, Effect, explain
from tender_agents.forecast import NAMES, NUMBERS, TOGETHER, PriceModel
from tender_agents.titles import HINTS
from tests.training.conftest import examples
from tests.training.test_model import read_back
from training.model import USUAL, Model
from training.rivals import Table

# What each group has, in the words of the table `examples`.
COLUMNS = {
    "title": ["title", "lot_title"],
    "buyer": [
        "buyer", "buyer_type", "region", "buyer_discount", "buyer_single", "buyer_awards",
    ],
    "purchase": [
        "cpv2", "cpv3", "cpv5", "sector_discount", "sector_single", "sector_awards",
        "buyer_and_sector",
    ],
    "earlier contract": ["earlier_bids", "earlier_discount"],
    "size and dates": ["budget", "days", "has_lots", "month"],
    "rules": [
        "contract_type", "procedure", "over_threshold", "price_weight", "funding", "urgency",
    ],
}  # fmt: skip

type Said = dict[frozenset[str], tuple[float, float]]


@pytest.fixture(scope="module")
def reader(trained: Model, tmp_path_factory: pytest.TempPathFactory, engine: Path) -> PriceModel:
    return read_back(trained, tmp_path_factory.mktemp("explain"), engine)


def compared_with(reader: PriceModel, others: list[dict[str, Any]]) -> PriceModel:
    reader.usual = [reader.facts(other) for other in others]
    return reader


# T3.17
def test_the_reasons_add_up_to_the_forecast(
    reader: PriceModel, ask: Table, monkeypatch: pytest.MonkeyPatch
) -> None:
    rows = examples(ask)
    # The ranges end lower than they should, so some of them leave the middle out.
    monkeypatch.setattr(reader, "move", [-0.15, -0.15])
    compared_with(reader, rows[1:4])
    empty = dict.fromkeys(("title", "lot_title", "buyer", "days", "earlier_bids"))
    corrected = []
    for row in rows[::20]:
        for example in (row, row | empty):
            why = explain(reader, example)
            assert why.forecast == reader.forecast(example)
            single = why.start.single + sum(group.single for group in why.groups.values())
            middle = why.start.discount + sum(group.discount for group in why.groups.values())
            assert single == pytest.approx(why.forecast.single, abs=1e-12)
            assert middle + why.range == pytest.approx(why.forecast.middle, abs=1e-12)
            # The last step is only for a middle that was out of its range.
            alone = reader.middle(reader.facts(example))
            inside = why.forecast.low <= alone <= why.forecast.high
            assert (abs(why.range) < 1e-12) == inside
            corrected.append(not inside)

            # The words of the title add up to its hints.
            discount, chance, _ = reader.titles.hints(example["title"], example["lot_title"])
            bases, words = reader.titles.base, why.words.values()
            assert bases[0] + sum(x.discount for x in words) == pytest.approx(discount, abs=1e-4)
            assert bases[1] + sum(x.single for x in words) == pytest.approx(chance, abs=1e-4)
    assert 0 < sum(corrected) < len(corrected)


# T3.17
def test_it_is_compared_with_real_tenders_of_it(
    trained: Model, learn: Table, tmp_path: Path, engine: Path
) -> None:
    model = read_back(trained, tmp_path, engine)
    computing = [str(model.facts(row)) for row in examples(learn) if row["cpv2"] in ("48", "72")]
    found = [str(facts) for facts in model.usual]
    assert len(set(found)) == USUAL == 40
    assert set(found) < set(computing)


# T3.18
def test_each_group_gets_its_fair_part(reader: PriceModel, ask: Table) -> None:
    rows = examples(ask)
    others = rows[50:53]
    compared_with(reader, others)
    for here in (rows[0], rows[200]):
        # The groups enter one by one, in the 720 orders. The part of each one is what the answer
        # moves when it enters, on average.
        said: Said = {}

        def answer(
            groups: tuple[str, ...], here: dict[str, Any] = here, said: Said = said
        ) -> tuple[float, float]:
            if frozenset(groups) not in said:
                own = {name: here[name] for group in groups for name in COLUMNS[group]}
                mixed = [reader.facts(other | own) for other in others]
                said[frozenset(groups)] = (
                    fmean(reader.single(facts) for facts in mixed),
                    fmean(reader.middle(facts) for facts in mixed),
                )
            return said[frozenset(groups)]

        moved: dict[str, list[tuple[float, float]]] = {group: [] for group in COLUMNS}
        for order in permutations(COLUMNS):
            steps = [answer(order[:size]) for size in range(len(order) + 1)]
            for group, (before, after) in zip(order, pairwise(steps), strict=True):
                moved[group].append((after[0] - before[0], after[1] - before[1]))
        why = explain(reader, here)
        assert (why.start.single, why.start.discount) == pytest.approx(answer(()), abs=1e-12)
        assert why.groups.keys() == moved.keys()
        for group, parts in moved.items():
            single, discount = (fmean(part) for part in zip(*parts, strict=True))
            assert why.groups[group].single == pytest.approx(single, abs=1e-12), group
            assert why.groups[group].discount == pytest.approx(discount, abs=1e-12), group
        assert sum(abs(part.single) > 1e-3 for part in why.groups.values()) >= 4


# T3.18
def test_what_is_the_same_explains_nothing(reader: PriceModel, ask: Table) -> None:
    here, *others = examples(ask)[:20]
    compared_with(reader, [here])
    assert set(explain(reader, here).groups.values()) == {Effect(0, 0)}
    for group, columns in COLUMNS.items():
        compared_with(reader, [here | {name: other[name] for name in columns} for other in others])
        parts = explain(reader, here).groups
        assert parts.pop(group) != Effect(0, 0), group
        for part in parts.values():
            assert (part.single, part.discount) == pytest.approx((0, 0), abs=1e-12)


# T3.19
def test_each_fact_is_in_one_group(reader: PriceModel, ask: Table) -> None:
    grouped = [fact for facts in GROUPS.values() for fact in facts]
    assert sorted(grouped) == sorted([*NAMES, *NUMBERS, *HINTS, TOGETHER])
    facts = reader.facts(examples(ask)[0])
    assert sorted(PLACE[fact] for fact in grouped) == list(range(len(facts.numbers)))
