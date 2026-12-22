"""The entry point of AWS Lambda. Phase F6 gives it its work; today it reports what it runs."""

from importlib.metadata import version


def handler(event: dict[str, object], context: object) -> dict[str, str]:
    """Answers with the version of the package."""
    return {"version": version("tender-agents")}
