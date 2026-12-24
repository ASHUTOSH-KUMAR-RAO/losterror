"""Plain text output. No source code is printed."""

from collections.abc import Sequence

from losterror.core.models import Finding, SkippedFile


def render(
    findings: Sequence[Finding], skipped: Sequence[SkippedFile], scanned: int
) -> str:
    lines = [
        f"{_safe(f.location.path)}:{f.location.start_line}: {f.rule} {f.message}"
        for f in findings
    ]
    if findings:
        lines.append("")
    lines += [f"Skipped {_safe(s.path)}: {s.reason}" for s in skipped]
    lines.append(
        f"{_count(len(findings), 'finding')}. "
        f"Scanned {_count(scanned, 'Python file')}, skipped {len(skipped)}."
    )
    return "\n".join(lines)


def _count(number: int, noun: str) -> str:
    return f"{number} {noun}{'' if number == 1 else 's'}"


def _safe(path: str) -> str:
    """A file name can carry newlines or terminal escapes: show them escaped."""
    return "".join(c if c.isprintable() else repr(c)[1:-1] for c in path)
