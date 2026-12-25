"""GitHub Actions workflow commands that annotate lines of a pull request."""

from losterror.core.models import RULES, Finding
from losterror.core.secrets import clean


def command(level: str, message: str, **properties: object) -> str:
    """One ``::level key=value::message`` line.

    Encoded so that scanned text cannot end the line or add a property, either
    of which would let it give the runner commands of its own.
    """

    def data(value: str) -> str:
        return value.replace("%", "%25").replace("\r", "%0D").replace("\n", "%0A")

    joined = ",".join(
        f"{key}={data(str(value)).replace(':', '%3A').replace(',', '%2C')}"
        for key, value in properties.items()
    )
    return f"::{level}{' ' if joined else ''}{joined}::{data(message)}"


def annotate(finding: Finding, path: str) -> str:
    """``path`` is relative to the repository, as GitHub expects."""
    at, rule = finding.location, RULES[finding.rule]
    position: dict[str, object] = {"line": at.start_line, "endLine": at.end_line}
    # GitHub drops columns from an annotation that spans lines.
    if at.start_line == at.end_line:
        position |= {"col": at.start_column, "endColumn": at.end_column}
    return command(
        str(rule.severity),
        f"{finding.message}. {rule.fix}",
        file=clean(path),
        title=f"LostError {finding.rule}",
        **position,
    )
