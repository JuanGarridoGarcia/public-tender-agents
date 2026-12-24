"""Smallest improvement in recall that a paired test can tell from noise, by simulation.

Two systems read the same tenders. Each tender has several requirements. Some tenders are harder than others, and a
requirement that one system misses is often missed by the other too. The test is a bootstrap over tenders.

Usage: python evaluation/sample_size.py evaluation/results/sample_size.json
"""

import json
import sys
from pathlib import Path

import numpy as np

GAINS = (0.0, 0.03, 0.05, 0.08, 0.10, 0.15)
IN_THE_EXAM = 142  # requirements, counted on 24 December 2026

rng = np.random.default_rng(20261222)


def z(p):
    return np.log(p / (1 - p))


def simulate(
    tenders, base, gain, runs, per_tender=12, hard=0.6, shared=1.2, own=0.6, times=600, sizes=None
):
    """Share of experiments in which the 95 % interval of the difference leaves out zero."""
    size = np.clip(rng.poisson(per_tender, (times, tenders)), 3, 40)
    if sizes is not None:
        size = np.tile(sizes, (times, 1))
    k = size.max()
    mask = np.arange(k) < size[..., None]
    level = rng.normal(0, hard, (times, tenders, 1)) + rng.normal(0, shared, (times, tenders, k))
    scale = np.sqrt(1 + (hard**2 + shared**2 + 2 * own**2) / 2.9)
    hits = []
    for p in (base, base + gain):
        # difficulty of the tender for this system, and of each requirement for this system
        q = 1 / (
            1
            + np.exp(
                -(
                    z(p) * scale
                    + level
                    + rng.normal(0, own, (times, tenders, 1))
                    + rng.normal(0, own, (times, tenders, k))
                )
            )
        )
        hits.append(rng.binomial(runs, q) / runs * mask)
    d = (hits[1] - hits[0]).sum(-1)
    pick = rng.integers(0, tenders, (400, tenders))
    boot = d[:, pick].sum(-1) / size[:, pick].sum(-1)
    lo, hi = np.percentile(boot, [2.5, 97.5], axis=1)
    return ((lo > 0) | (hi < 0)).mean()


def exam_sizes():
    """As many requirements as the exam has, spread as in the development keys: those are public."""
    keys = sorted(Path(__file__).with_name("keys").glob("*.json"))
    sizes = np.array([len(json.loads(key.read_text())["requirements"]) for key in keys])
    return np.maximum(1, np.round(sizes * IN_THE_EXAM / sizes.sum())).astype(int)


if __name__ == "__main__":
    out = []
    for runs in (1, 3):
        for tenders in (20, 30, 40, 50, 80):
            row = {f"{g:.2f}": round(float(simulate(tenders, 0.75, g, runs)), 3) for g in GAINS}
            out.append({"runs": runs, "tenders": tenders, "detected": row})
            print(runs, tenders, row)
    real = exam_sizes()
    row = {
        f"{g:.2f}": round(float(simulate(20, 0.75, g, 3, times=3000, sizes=real)), 3) for g in GAINS
    }
    out.append({"runs": 3, "tenders": 20, "requirements": int(real.sum()), "detected": row})
    print("with the sizes of the exam", row)
    with open(sys.argv[1], "w") as f:
        json.dump(out, f, indent=1)
