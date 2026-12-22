"""Nothing automatic can spend money."""

import http.server
import re
import subprocess
import sys
import threading
import urllib.request

import pytest

from tests.conftest import PaidCallError
from tests.repository.files import ROOT

# The secrets that a workflow may read, each with its reason.
ALLOWED_SECRETS = {"GITHUB_TOKEN": "created by GitHub for each run, and it cannot spend"}


# T1.9
@pytest.mark.parametrize(
    "address", ["https://openrouter.ai/api/v1/key", "https://eu.openrouter.ai"]
)
def test_a_test_cannot_call_the_paid_model(address: str) -> None:
    with pytest.raises(PaidCallError):
        urllib.request.urlopen(address, timeout=5)


# T1.9
def test_a_program_started_by_a_test_does_not_get_the_key() -> None:
    # The key is added by the proxy of the machine, so the program has to go without it.
    code = "import urllib.request as r; print(bool(r.proxy_bypass('openrouter.ai')))"
    result = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True)
    assert result.stdout.strip() == "True"


# T1.9
def test_other_addresses_still_work() -> None:
    with http.server.HTTPServer(("127.0.0.1", 0), http.server.SimpleHTTPRequestHandler) as server:
        threading.Thread(target=server.handle_request, daemon=True).start()
        address = f"http://localhost:{server.server_port}/pyproject.toml"
        with urllib.request.urlopen(address, timeout=5) as answer:
            assert answer.status == 200


# T1.9
def test_ci_has_no_key_that_can_spend() -> None:
    for workflow in (ROOT / ".github/workflows").iterdir():
        text = workflow.read_text()
        read = set(re.findall(r"\bsecrets\s*\.\s*(\w+)", text))
        assert read <= set(ALLOWED_SECRETS), f"{workflow.name} reads {read - set(ALLOWED_SECRETS)}"
        assert not re.search(r"\bsecrets\s*(\[|:\s*inherit|\))", text), workflow.name
