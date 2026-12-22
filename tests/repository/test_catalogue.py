"""docs/tests.md and the tests say the same. A comment `# T1.1` above a test gives its number."""

import ast
import re

from tests.repository.files import ROOT, repository_files

NUMBER = re.compile(r"^\s*# (T\d+\.\d+)\s*$")
ROW = re.compile(r"^\| (T\d+\.\d+) \|", flags=re.MULTILINE)


def numbered_tests() -> dict[str, str | None]:
    """Each test of the project with the number written above it, or None."""
    tests: dict[str, str | None] = {}
    for name in repository_files():
        if not re.fullmatch(r"tests/(.*/)?(test_\w+|\w+_test)\.py", name):
            continue
        source = (ROOT / name).read_text()
        lines = source.split("\n")
        for node in ast.walk(ast.parse(source)):
            if not isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef):
                continue
            if node.name.startswith("test_"):
                first = min([node.lineno, *(d.lineno for d in node.decorator_list)])
                above = NUMBER.match(lines[first - 2]) if first > 1 else None
                tests[f"{name}::{node.name}"] = above[1] if above else None
    return tests


# T1.4
def test_every_test_is_in_the_catalogue_and_the_other_way_round() -> None:
    tests = numbered_tests()
    unnumbered = [name for name, number in tests.items() if number is None]
    assert not unnumbered, f"write a line like `# T1.1` just above {unnumbered}"
    rows = ROW.findall((ROOT / "docs/tests.md").read_text())
    assert len(rows) == len(set(rows)), "a number has two rows in docs/tests.md"
    in_code = set(tests.values())
    assert in_code == set(rows), (
        f"only in the code: {sorted(in_code - set(rows), key=str)}; "
        f"only in docs/tests.md: {sorted(set(rows) - in_code)}"
    )
