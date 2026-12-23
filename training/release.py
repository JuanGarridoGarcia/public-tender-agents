"""Writes the record of a version of the price model, which goes to the repository (D-044).

Usage: python -m training.release MODEL VERSION LEARNT_UNTIL RESULTS

MODEL is the folder that `training/exam.py` or `training/model.py` wrote, LEARNT_UNTIL the first
day that it did not know, and RESULTS the file with its marks.

src/tender_agents/price_model.json   the version, its marks, and the fingerprint of each file
"""

import json
import sys
from datetime import date
from pathlib import Path
from typing import Any

from tender_agents.release import FILES, RECORD, fingerprint


def write(
    record: Path, model: Path, version: int, until: date, learnt: int, marks: dict[str, Any] | None
) -> None:
    """Without marks, the record says so: a model is never given the ones of another."""
    content = {
        "version": version,
        "learnt until": until.isoformat(),
        "learnt from": learnt,
        "source": "Origen de los datos: Ministerio de Hacienda",
        "marks": marks,
        "files": {
            name: {"bytes": (model / name).stat().st_size, "sha256": fingerprint(model / name)}
            for name in FILES
        },
    }
    record.write_text(json.dumps(content, indent=1, ensure_ascii=False) + "\n")


def main(model: str, version: str, until: str, results: str) -> None:
    found = json.loads(Path(results).read_text())
    marks = {"from": Path(results).name} | {who: found[who]["model"] for who in ("IT", "all")}
    write(RECORD, Path(model), int(version), date.fromisoformat(until), found["learnt"], marks)


if __name__ == "__main__":
    main(*sys.argv[1:])
