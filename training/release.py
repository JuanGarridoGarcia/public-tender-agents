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

from tender_agents.release import FILES, RECORD, fingerprint


def main(model: str, version: str, until: str, results: str) -> None:
    marks = json.loads(Path(results).read_text())
    record = {
        "version": int(version),
        "learnt until": date.fromisoformat(until).isoformat(),
        "learnt from": marks["learnt"],
        "source": "Origen de los datos: Ministerio de Hacienda",
        "marks": {
            "from": Path(results).name,
            **{who: marks[who]["model"] for who in ("IT", "all")},
        },
        "files": {
            name: {
                "bytes": (Path(model) / name).stat().st_size,
                "sha256": fingerprint(Path(model) / name),
            }
            for name in FILES
        },
    }
    RECORD.write_text(json.dumps(record, indent=1, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main(*sys.argv[1:])
