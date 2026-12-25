"""Terminal output. Nothing here is read as Rich markup."""

from collections import Counter

from rich.console import Console
from rich.table import Table
from rich.text import Text

from losterror.core.models import RULES, Finding, ScanResult, Snippet, docs_url
from losterror.core.secrets import clean, escape

_ROSE = "#FFA8C5"
_ORANGE = "#FF6A3D"
_TEAL = "#7CC7C9"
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
    title = Text()
    title.append("error ", f"bold {_ORANGE}")
    title.append(f"{finding.rule} ", f"bold {_ROSE}")
    title.append(f"{clean(location.path)}:{location.start_line}", "bold")
    console.print(title)
    console.print(Text(finding.message))

    if finding.snippet:
        console.print(_code(finding.snippet, location.start_line, ascii_only))

    fix = Text()
    fix.append("Fix: ", f"bold {_TEAL}")
    fix.append(RULES[finding.rule], _TEAL)
    console.print(fix)
    # Not wrapped by Rich, so the link stays in one piece.
    console.print(Text(f"Docs: {docs_url(finding.rule)}", "dim"), soft_wrap=True)
    console.print()


def _code(snippet: Snippet, problem_line: int, ascii_only: bool) -> Table:
    bar, cut = ("|", "...") if ascii_only else ("│", "…")
    width = len(str(snippet.start_line + len(snippet.lines) - 1))
    grid = Table.grid()
    grid.add_column(no_wrap=True)
    grid.add_column(overflow="fold")
    for number, line in enumerate(snippet.lines, snippet.start_line):
        problem = number == problem_line
        # The ">" marks the line where color cannot.
        style = f"bold {_ORANGE}" if problem else "dim"
        gutter = f"{'>' if problem else ' '} {number:>{width}} {bar} "
        code = escape(line.expandtabs(4))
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
        summary.append(mark + _count(len(findings), "finding"), f"bold {_ORANGE}")
        summary.append(f" in {_count(files, 'file')}")
        summary.append(f" ({', '.join(f'{rule}: {n}' for rule, n in rules)}).")
    else:
        mark = "" if ascii_only else "✓ "
        summary.append(f"{mark}0 findings.", f"bold {_TEAL}")
    summary.append(
        f" {result.ignored} ignored."
        f" Scanned {_count(result.scanned, 'Python file')},"
        f" skipped {len(result.skipped)}."
    )
    console.print(summary)


def _count(number: int, noun: str) -> str:
    return f"{number} {noun}{'' if number == 1 else 's'}"
