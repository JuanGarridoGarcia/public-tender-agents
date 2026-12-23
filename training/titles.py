"""How much each word of a title adds to the hints of the price model (D-039).

It is a linear regression for each hint. The price model learns from the hints of old awards, and
a hint must not come from a regression that has already seen how that award ended. So the awards
are cut in four periods, and each one gets its hints from what was learnt in the other three.
"""

from collections import Counter
from typing import TYPE_CHECKING, Any

import numpy as np
from scipy import sparse
from sklearn.linear_model import Ridge

from tender_agents.titles import Titles, words

if TYPE_CHECKING:
    from training.rivals import Numbers, Table

# A word seen fewer times is not learnt.
LEAST = 20
PERIODS = 4


def learn_titles(table: "Table") -> tuple[Titles, "Numbers"]:
    """The regressions with all the awards, and the hints of each award without its own answer."""
    written = [words(*both) for both in zip(table["title"], table["lot_title"], strict=True)]
    times = Counter(word for row in written for word in row)
    known = sorted(word for word, n in times.items() if n >= LEAST)
    rare = np.array([np.log((1 + len(written)) / (1 + times[word])) + 1 for word in known]).round(6)
    facts = _matrix(written, {word: i for i, word in enumerate(known)}, rare)
    answers = np.column_stack([table["discount"], table["single"], np.log(table["bids"])])

    own = np.empty(answers.shape)
    day = table["known_from"].astype("int64")
    period = np.searchsorted(np.quantile(day, np.arange(1, PERIODS) / PERIODS), day)
    for one in range(PERIODS):
        base, adds = _regressions(facts[period != one], answers[period != one])
        own[period == one] = base + facts[period == one] @ adds
    base, adds = _regressions(facts, answers)
    saved = {word: [float(r), *a] for word, r, a in zip(known, rare, adds.tolist(), strict=True)}
    return Titles({"base": base.tolist(), "words": saved}), own.round(4)


def _matrix(written: list[list[str]], place: dict[str, int], rare: "Numbers") -> Any:
    """A row for each title. The square of its numbers adds up to one."""
    rows = [[place[word] for word in row if word in place] for row in written]
    columns = np.array([x for row in rows for x in row], dtype=int)
    ends = np.cumsum([0, *map(len, rows)])
    facts = sparse.csr_matrix((rare[columns], columns, ends), shape=(len(rows), len(place)))
    size = np.sqrt(np.asarray(facts.multiply(facts).sum(axis=1)).ravel())
    return sparse.diags(1 / np.where(size > 0, size, 1)) @ facts


def _regressions(facts: Any, answers: "Numbers") -> tuple["Numbers", "Numbers"]:
    """The base of each hint, and what each word adds to it."""
    base, adds = np.full(answers.shape[1], np.nan), np.zeros((facts.shape[1], answers.shape[1]))
    for i, answer in enumerate(answers.T):
        real = ~np.isnan(answer)
        if real.any() and facts.shape[1]:
            # `alpha` keeps the weights small: a word seen a few times can be chance.
            found = Ridge(alpha=5, solver="sparse_cg", max_iter=40, tol=1e-3)
            found.fit(facts[real], answer[real])
            base[i], adds[:, i] = found.intercept_, found.coef_
        elif real.any():
            base[i] = answer[real].mean()
    return base.round(6), adds.round(6)
