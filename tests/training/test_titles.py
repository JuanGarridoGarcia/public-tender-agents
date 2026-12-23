"""The hints that the price model takes from the words of a title (D-039)."""

import numpy as np
import pytest

from tender_agents.titles import HINTS, Titles, words
from tests.training.conftest import small_trees
from training.model import Facts
from training.rivals import Numbers, Table
from training.titles import _matrix, learn_titles


def learnt(table: Table) -> tuple[Titles, Numbers]:
    with small_trees():
        return learn_titles(table)


def hints(table: Table) -> Numbers:
    """The hints of each award, as the trees learn from them."""
    with small_trees():
        return Facts.learn(table)[1][:, -1 - len(HINTS) : -1]


# T3.12
def test_the_hint_of_an_award_does_not_know_how_it_ended(learn: Table) -> None:
    before = hints(learn)
    assert len(np.unique(before[:, 0])) > len(before) / 2
    # Awards of each of the four periods. The results of all of them change at the same time.
    awards = np.random.default_rng(0).choice(len(before), 25, replace=False)
    day = learn["known_from"].astype("int64")
    period = np.searchsorted(np.quantile(day, (0.25, 0.5, 0.75)), day)
    for one in range(4):
        chosen = awards[period[awards] == one]
        assert len(chosen) > 2
        changed = {name: column.copy() for name, column in learn.items()}
        changed["discount"][chosen] = 0.95
        changed["single"][chosen] = 1 - changed["single"][chosen]
        changed["bids"][chosen] = 500
        moved = np.any(hints(changed) != before, axis=1)
        assert not moved[np.isin(learn["tender"], learn["tender"][chosen])].any()
        assert moved[period != one].mean() > 0.9, "nobody learns from them"


# T3.13
def test_the_words_are_added_as_by_hand() -> None:
    titles = Titles(
        {
            "base": [0.2, 0.5, 1.0],
            "words": {
                "licencias": [3.0, 0.02, -0.10, 0.5],
                "adobe": [4.0, -0.01, -0.40, 1.0],
                "adobe |": [12.0, 0.03, 0.05, 0.0],
            },
        }
    )
    # The square root of 3 x 3 + 4 x 4 + 12 x 12 is 13. The first hint is
    # 0.2 + (3 x 0.02 - 4 x 0.01 + 12 x 0.03) / 13, and so on.
    expected = [0.2292, 0.4, 1.4231]
    for title in ("Licencias Adobe", "LICENCIAS  de ADOBE 2025-27", "adobé, licencias... a Adobe"):
        assert titles.hints(title, None) == expected
        assert titles.hints(title, "lote 3") == expected
    # In the title of the lot, "adobe" is not at the end of the one of the tender.
    assert titles.hints("Licencias", "Adobe") == [0.204, 0.12, 2.1]
    for nothing in (None, "", "2025", "服务器 🚀", "xqzt", "\x00", "|"):
        assert titles.hints(nothing, nothing) == [0.2, 0.5, 1.0]


# T3.13
def test_the_words_of_a_title() -> None:
    found = words("Suministro de Señales, suministro (2ª fase)", "Lote 1: señales")
    assert sorted(found) == sorted(
        [
            "suministro", "de", "senales", "fase", "|", "lote", "suministro de", "de senales",
            "senales suministro", "suministro fase", "fase |", "| lote", "lote senales",
        ]
    )  # fmt: skip


# T3.13
def test_each_hint_is_about_its_own_answer(learn: Table) -> None:
    titles, own = learnt(learn)
    answers = (learn["discount"], learn["single"], np.log(learn["bids"]))
    for hint, answer in zip(own.T, answers, strict=True):
        real = ~np.isnan(answer)
        assert hint[real].mean() == pytest.approx(answer[real].mean(), abs=0.02)
        # What the other periods say of an award looks like what happened with it.
        assert np.corrcoef(hint[real], answer[real])[0, 1] > 0.15
    # A rare word counts more: 1 + ln((1 + awards) / (1 + awards with the word)).
    both = [words(*one) for one in zip(learn["title"], learn["lot_title"], strict=True)]
    for word in ("suministro", "licencias"):
        times = sum(word in title for title in both)
        expected = 1 + np.log((1 + len(both)) / (1 + times))
        assert titles.words[word][0] == pytest.approx(expected, abs=1e-6)


# T3.13
def test_the_system_adds_as_the_training_does(learn: Table) -> None:
    titles, _ = learnt(learn)
    assert len(titles.words) > 300
    both = list(zip(learn["title"], learn["lot_title"], strict=True))
    numbers = np.array(list(titles.words.values()))
    place = {word: i for i, word in enumerate(titles.words)}
    facts = _matrix([words(*one) for one in both], place, numbers[:, 0])
    expected = titles.base + facts @ numbers[:, 1:]
    found = np.array([titles.hints(*one) for one in both])
    assert found == pytest.approx(expected, abs=0.00006)
    assert np.ptp(found, axis=0).min() > 0.1
