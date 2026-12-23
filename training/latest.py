"""The model that learns from everything known until a day, to be used and to ask about the future.

Usage: python -m training.latest STORE/state MODEL VERSION LEARNT_UNTIL

It has the recipe of `training/model.py`, which the exam judged, and only sees more data. It
measures nothing: these months include the ones of the exam (D-034), and the only honest marks of
this model are the ones of the tenders published after it.

MODEL                                       the folder with the two files of the model
src/tender_agents/price_model_latest.json   its record, without marks (D-046)
"""

import sys
from datetime import UTC, date, datetime, time, timedelta
from pathlib import Path

from tender_agents.past import Database, open_past
from tender_agents.prices import prepare
from tender_agents.release import RECORD
from training.model import Model
from training.release import write
from training.rivals import AFTER, LEARN, Table, newest, read

LATEST = RECORD.with_name("price_model_latest.json")
HISTORY = 2018  # the first year of the store
# The files of the store end some hours before the month does.
LATE = timedelta(days=3)


def _months(until: datetime) -> list[str]:
    """The ones that it uses, as the store names them. The history of the buyers starts earlier."""
    last = until - timedelta(days=1)
    count = 12 * (last.year - HISTORY) + last.month
    return [f"{HISTORY + i // 12}{i % 12 + 1:02}" for i in range(count)]


def complete(store: Path, db: Database, day: datetime) -> datetime:
    """Prepares the store, if it has everything until a day, and says until when it goes."""
    here = {folder.name for folder in store.iterdir()}
    if missing := [month for month in _months(day) if month not in here]:
        raise ValueError(f"the store does not have {', '.join(missing)}")
    prepare(db)
    last = newest(db)
    if last < day - LATE:
        raise ValueError(f"the store ends on {last:%Y-%m-%d}, before {day:%Y-%m-%d}")
    return last


def known(db: Database, day: datetime) -> Table:
    """All the awards known on a day, also the ones of the months of the exam."""
    return read(db, LEARN, day, day, last=day)


def main(store: str, model: str, version: str, until: str) -> None:
    day = datetime.combine(date.fromisoformat(until), time(), UTC)
    if day < AFTER:
        raise ValueError(f"{until} is before the end of the exam: use training/exam.py")
    with open_past(Path(store)) as db:
        complete(Path(store), db, day)
        learn = known(db, day)
    Model.learn(learn, day).save(Path(model))
    write(LATEST, Path(model), int(version), day.date(), len(learn["single"]), marks=None)


if __name__ == "__main__":
    main(*sys.argv[1:])
