"""An imitation of OpenRouter on this machine, for what cannot be asked of the real one.

It keeps its own bill, so the tests do not trust the accounts of the client. T1.17 checks that
its answers have the same shape as the real ones.
"""

import json
import threading
from collections.abc import Iterator
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any

# Measured on the 21 tenders of the audit: 210,619 characters are about 65,000 tokens.
CHARACTERS_PER_TOKEN = 3.24
WRITTEN = 1500  # tokens in each answer


class Imitation:
    """What it does with each call is taken from `plan`, in order, and then it answers well.

    - "busy": refused with 429.
    - "cut": it works, charges, and the connection breaks before the answer arrives.
    - "page": a page of a server in the middle, which is not JSON.
    - "hang": it works, charges, and never answers.
    - A number such as 402: that error.
    - A dictionary: a correct answer with those fields changed.
    """

    def __init__(self) -> None:
        self.plan: list[Any] = []
        self.always: dict[str, Any] = {}  # by endpoint, for every call
        self.questions: list[dict[str, Any]] = []
        self.keys: set[str] = set()
        self.bill = 0.0
        self.address = ""
        self.received = threading.Event()
        self.closing = threading.Event()
        self._lock = threading.Lock()

    @property
    def endpoints(self) -> list[str]:
        return [question["provider"]["only"][0] for question in self.questions]

    def attend(self, question: dict[str, Any], key: str) -> tuple[Any, dict[str, Any]]:
        endpoint = question["provider"]["only"][0]
        with self._lock:
            self.questions.append(question)
            self.keys.add(key)
            action = self.plan.pop(0) if self.plan else self.always.get(endpoint, {})
            answer = self.answer(question)
            if not isinstance(action, int) and action != "busy":
                self.bill += answer["usage"]["cost"]
        self.received.set()
        return action, answer

    def answer(self, question: dict[str, Any]) -> dict[str, Any]:
        """A correct answer, charged at the maximum price and without cache."""
        text = json.dumps(question["messages"], ensure_ascii=False)
        prompt = round(len(text) / CHARACTERS_PER_TOKEN)
        price = question["provider"]["max_price"]
        cost = (prompt * price["prompt"] + WRITTEN * price["completion"]) / 1e6
        return {
            "id": "gen-imitation",
            "provider": "PrimeIntellect",
            "model": question["model"],
            "choices": [
                {
                    "finish_reason": "stop",
                    "message": {"role": "assistant", "content": "palabra " * WRITTEN},
                }
            ],
            "usage": {
                "prompt_tokens": prompt,
                "completion_tokens": WRITTEN,
                "total_tokens": prompt + WRITTEN,
                "cost": cost,
                "prompt_tokens_details": {"cached_tokens": 0},
            },
        }


@contextmanager
def running() -> Iterator[Imitation]:
    imitation = Imitation()

    class Handler(BaseHTTPRequestHandler):
        def do_POST(self) -> None:
            question = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            key = self.headers["Authorization"]
            action, answer = imitation.attend(question, key)
            if action == "hang":
                imitation.closing.wait(30)
                return
            if action == "cut":
                self._send(200, answer, missing=20)
                return
            if action == "page":
                self._send(502, "<html>Bad gateway</html>")
                return
            if action == "busy":
                action = 429
            if isinstance(action, int):
                # The worst case for T1.18: the error repeats the key that it received.
                self._send(action, {"error": {"code": action, "message": f"refused {key}"}})
                return
            changes = dict(action)
            status, headers = changes.pop("status", 200), changes.pop("headers", {})
            self._send(status, _changed(answer, changes), headers=headers)

        def _send(
            self,
            status: int,
            content: dict[str, Any] | str,
            missing: int = 0,
            headers: dict[str, str] | None = None,
        ) -> None:
            data = (content if isinstance(content, str) else json.dumps(content)).encode()
            self.send_response(status)
            for name, value in {"Content-Length": str(len(data)), **(headers or {})}.items():
                self.send_header(name, value)
            self.end_headers()
            self.wfile.write(data[: len(data) - missing])

        def log_message(self, *arguments: Any) -> None:
            pass

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    server.daemon_threads = True
    imitation.address = f"http://127.0.0.1:{server.server_port}/"
    thread = threading.Thread(target=server.serve_forever, kwargs={"poll_interval": 0.02})
    thread.start()
    try:
        yield imitation
    finally:
        imitation.closing.set()
        server.shutdown()
        thread.join()
        server.server_close()


def _changed(answer: dict[str, Any], changes: dict[str, Any]) -> dict[str, Any]:
    """The answer with some fields changed. A field can be deep, such as `usage.cost`."""
    for name, value in changes.items():
        *path, last = name.split(".")
        place: Any = answer
        for step in path:
            place = place[int(step)] if step.isdigit() else place[step]
        if value is MISSING:
            del place[last]
        else:
            place[last] = value
    return answer


MISSING = object()
