"""No test can reach the paid model (E-008).

Some machines add the key to every request to OpenRouter, so a test could spend without
anybody writing a key. The measurements that do spend are commands of their own, not tests.
"""

import os
import socket
from typing import Any

PAID = "openrouter.ai"


class PaidCallError(RuntimeError):
    """A test tried to call the paid model."""


def pytest_configure() -> None:
    # Without a proxy, the request goes straight to the name lookup below. The programs that
    # a test starts inherit this too, and the proxy is what would give them the key.
    for name in ("NO_PROXY", "no_proxy"):
        os.environ[name] = ",".join(filter(None, [os.environ.get(name), PAID]))

    look_up = socket.getaddrinfo

    def refuse_the_paid_model(host: Any, *arguments: Any, **options: Any) -> Any:
        name = host.decode() if isinstance(host, bytes) else str(host)
        if name.rstrip(".").lower().endswith(PAID):
            raise PaidCallError(f"a test tried to call {name}: use a recorded answer")
        return look_up(host, *arguments, **options)

    socket.getaddrinfo = refuse_the_paid_model
