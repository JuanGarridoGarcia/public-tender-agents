"""Saves the answers of the model, so that they can be repeated without paying again."""

import hashlib
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any


class NotRecordedError(LookupError):
    """There is no recorded answer to this question. The model is not called instead."""


@dataclass(frozen=True)
class Recordings:
    """A folder of answers. With `replay`, nothing else is used and the network is not touched.

    The question is not saved, only its fingerprint: it can carry a whole document.
    """

    folder: Path
    replay: bool = False

    def find(self, question: dict[str, Any], repetition: int) -> dict[str, Any]:
        path = self._path(question, repetition)
        if not path.exists():
            raise NotRecordedError(f"no recorded answer in {path}: the question has changed")
        found: dict[str, Any] = json.loads(path.read_text())
        return found

    def save(
        self, question: dict[str, Any], repetition: int, endpoint: str, answer: dict[str, Any]
    ) -> None:
        self.folder.mkdir(parents=True, exist_ok=True)
        content = json.dumps({"endpoint": endpoint, "answer": answer}, indent=1, ensure_ascii=False)
        self._path(question, repetition).write_text(content + "\n")

    def _path(self, question: dict[str, Any], repetition: int) -> Path:
        text = json.dumps([question, repetition], sort_keys=True, ensure_ascii=False)
        return self.folder / f"{hashlib.sha256(text.encode()).hexdigest()[:32]}.json"
