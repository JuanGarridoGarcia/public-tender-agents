"""What the model says about tenders that nobody has won yet (D-047).

Usage: python -m training.future STORE/state MODEL MONTH [libcatboostmodel.so]

It runs once a month, when the file of the month before comes out. It asks the model that is used
(D-046) and its two rivals about the IT tenders published that month, and keeps what they say.
Nobody can know how good it is until the awards arrive.

training/future/MONTH.csv    what each one said of each tender or lot
training/future/MONTH.json   which model it was, what it knew, and how many were left out
"""

import csv
import json
import sys
from datetime import UTC, datetime
from pathlib import Path

import numpy as np

from tender_agents.engine import LIBRARY
from tender_agents.past import open_past
from tender_agents.release import fingerprint, released
from training.latest import LATEST, complete, known
from training.rivals import RIVALS, Guess, waiting

FOLDER = Path(__file__).parent / "future"


def main(store: str, model: str, month: str, library: str | Path = LIBRARY) -> None:
    since = datetime.strptime(month, "%Y%m").replace(tzinfo=UTC)
    if month != f"{since:%Y%m}":
        raise ValueError(f"{month} is not a month like 202611")
    until = since.replace(year=since.year + since.month // 12, month=since.month % 12 + 1)
    kept = FOLDER / f"{month}.csv"
    if kept.exists():
        raise ValueError(f"{kept.name} was already kept, and it never changes")
    price = released(Path(model), Path(library), LATEST)
    record = json.loads(LATEST.read_text())
    day = datetime.fromisoformat(record["learnt until"]).replace(tzinfo=UTC)
    if until < day:
        raise ValueError(f"the model learnt until {day:%Y-%m-%d}: {month} is not the future for it")
    with open_past(Path(store)) as db:
        last = complete(Path(store), db, max(day, until))
        # The rivals learn from the same awards as the model.
        learn = known(db, day)
        ask, won = waiting(db, since, until)
    if not len(ask["tender"]):
        raise ValueError(f"no IT tender of {month} is waiting for a winner")
    each = [
        price.forecast({name: column[row] for name, column in ask.items()})
        for row in range(len(ask["tender"]))
    ]
    fields = ("single", "low", "middle", "high")
    ours = Guess(*(np.array([getattr(one, field) for one in each]) for field in fields))
    guesses = {"model": ours} | {name: rival(learn, ask) for name, rival in RIVALS.items()}

    FOLDER.mkdir(exist_ok=True)
    half = kept.with_suffix(".half")  # it gets its name at the end, when nothing can fail
    with half.open("w", newline="") as file:
        lines = csv.writer(file, lineterminator="\n")
        lines.writerow(
            ["tender", "lot", "published"]
            + [f"{name}: {field}" for name in guesses for field in fields]
        )
        for row, tender in enumerate(ask["tender"]):
            lot = str(ask["lot"][row])
            lines.writerow(
                [int(tender), "" if lot == "none" else lot, str(ask["known_from"][row])[:10]]
                + [
                    f"{getattr(guess, field)[row]:.4f}"
                    for guess in guesses.values()
                    for field in fields
                ]
            )
    about = {
        "month": month,
        "version": record["version"],
        "model": {name: file["sha256"] for name, file in record["files"].items()},
        "kept": datetime.now(UTC).isoformat(timespec="seconds"),
        "the data ends": last.isoformat(timespec="seconds"),
        "asked": len(each),
        "left out, already decided": won,
        "source": "Origen de los datos: Ministerio de Hacienda",
        "sha256": fingerprint(half),
    }
    kept.with_suffix(".json").write_text(json.dumps(about, indent=1) + "\n")
    half.rename(kept)


if __name__ == "__main__":
    main(*sys.argv[1:])
