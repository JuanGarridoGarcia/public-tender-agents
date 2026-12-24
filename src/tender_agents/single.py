"""One agent reads the tender alone. The team of phase F5 has to beat it with the same budget."""

from importlib.resources import files

from tender_agents.model import Model
from tender_agents.report import Documents, Report, ReportError, read_report, shown


def read_whole(model: Model, documents: Documents) -> Report:
    """The whole tender in one call. It sees everything, and it cannot look again."""
    task = (files("tender_agents") / "prompts/report.md").read_text(encoding="utf-8")
    answer = model.ask(
        [{"role": "system", "content": task}, {"role": "user", "content": shown(documents)}]
    )
    if answer.cut_short:
        raise ReportError("the answer reached its maximum length, so it is not whole")
    return read_report(answer.text)
