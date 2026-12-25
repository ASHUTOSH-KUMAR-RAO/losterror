"""Terminal output. Nothing here is read as Rich markup."""

from collections import Counter
from textwrap import dedent

from rich.console import Console
from rich.table import Table
from rich.text import Text

from losterror.core.models import (
    RULES,
    Finding,
    ScanResult,
    Severity,
    Snippet,
    docs_url,
)
from losterror.core.secrets import clean, escape

_ROSE = "#FFA8C5"
_ORANGE = "#FF6A3D"
_TEAL = "#7CC7C9"
_SEVERITY_COLORS = {Severity.ERROR: _ORANGE, Severity.WARNING: _ROSE}
# A minified line would otherwise fill many screens.
_MAX_LINE = 200


def render(result: ScanResult, console: Console) -> None:
    ascii_only = console.options.ascii_only
    for finding in result.findings:
        _finding(finding, console, ascii_only)
    for skipped in result.skipped:
        console.print(Text(f"Skipped {clean(skipped.path)}: {skipped.reason}"))
    if result.skipped:
        console.print()
    _summary(result, console, ascii_only)


def _finding(finding: Finding, console: Console, ascii_only: bool) -> None:
    location = finding.location
    rule = RULES[finding.rule]
    color = _SEVERITY_COLORS[rule.severity]
    title = Text()
    title.append(f"{rule.severity} ", f"bold {color}")
    title.append(f"{finding.rule} ", "bold")
    title.append(f"{clean(location.path)}:{location.start_line}", "bold")
    console.print(title)
    console.print(Text(finding.message))

    if finding.snippet:
        console.print()
        code = _code(finding.snippet, location.start_line, color, ascii_only)
        console.print(code)
        console.print()

    fix = Text()
    fix.append("Fix: ", f"bold {_TEAL}")
    fix.append(rule.fix, _TEAL)
    console.print(fix)
    # Not wrapped by Rich, so the link stays in one piece.
    console.print(Text(f"Docs: {docs_url(finding.rule)}", "dim"), soft_wrap=True)
    console.print()


def _code(snippet: Snippet, problem_line: int, color: str, ascii_only: bool) -> Table:
    bar, cut = ("|", "...") if ascii_only else ("│", "…")
    width = len(str(snippet.start_line + len(snippet.lines) - 1))
    grid = Table.grid()
    grid.add_column(no_wrap=True)
    grid.add_column(overflow="fold")
    # Indentation that every line shares only pushes the code to the right.
    lines = dedent("\n".join(line.expandtabs(4) for line in snippet.lines))
    for number, line in enumerate(lines.split("\n"), snippet.start_line):
        problem = number == problem_line
        # The ">" marks the line where color cannot.
        style = f"bold {color}" if problem else "dim"
        gutter = f"{'>' if problem else ' '} {number:>{width}} {bar} "
        code = escape(line)
        if len(code) > _MAX_LINE:
            code = code[:_MAX_LINE] + cut
        grid.add_row(Text(gutter, style), Text(code, style if problem else ""))
    return grid


def _summary(result: ScanResult, console: Console, ascii_only: bool) -> None:
    findings = result.findings
    summary = Text()
    if findings:
        mark = "x " if ascii_only else "✗ "
        files = len({f.location.path for f in findings})
        rules = sorted(Counter(f.rule for f in findings).items())
        severities = Counter(RULES[f.rule].severity for f in findings)
        worst = Severity.ERROR if severities[Severity.ERROR] else Severity.WARNING
        color = _SEVERITY_COLORS[worst]
        summary.append(mark + _count(len(findings), "finding"), f"bold {color}")
        summary.append(f" in {_count(files, 'file')}: ")
        summary.append(
            ", ".join(_count(severities[s], s) for s in Severity if severities[s])
        )
        summary.append(f" ({', '.join(f'{rule}: {n}' for rule, n in rules)}).")
    else:
        mark = "" if ascii_only else "✓ "
        summary.append(f"{mark}0 findings.", f"bold {_TEAL}")
    unparsed = f" ({result.unparsed} not parsed)" if result.unparsed else ""
    summary.append(
        f" {result.ignored} ignored."
        f" Scanned {_count(result.scanned, 'Python file')}{unparsed},"
        f" skipped {len(result.skipped)}."
    )
    console.print(summary)


def _count(number: int, noun: str) -> str:
    return f"{number} {noun}{'' if number == 1 else 's'}"
