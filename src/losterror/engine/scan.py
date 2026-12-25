"""Run the pipeline: discover, parse, extract, apply rules."""

from collections.abc import Mapping
from dataclasses import dataclass, replace
from pathlib import Path

from losterror.core.config import Config, load_config
from losterror.core.deadline import FileTimeoutError, tick, time_limit
from losterror.core.models import (
    Finding,
    Language,
    ScanResult,
    SkippedFile,
    SkipReason,
    Snippet,
    SourceFile,
)
from losterror.core.secrets import mask
from losterror.engine.discovery import discover
from losterror.extractors.python import extract_stream_handlers, might_have_handlers
from losterror.extractors.secrets import extract_secret_strings
from losterror.extractors.suppressions import extract_suppressions
from losterror.extractors.text_streams import (
    extract_text_streams,
    might_have_text_streams,
)
from losterror.parsers.parser import ParsedFile, parse_file
from losterror.rules.le001 import le001
from losterror.rules.le003 import le003

_LINES_BEFORE, _LINES_AFTER = 1, 4


def scan(root: Path) -> ScanResult:
    """Scan the Python files under ``root``."""
    config = load_config(root)
    discovery = discover(root, config)
    findings: list[Finding] = []
    skipped = list(discovery.skipped)
    scanned = unparsed = ignored = 0
    warnings: list[str] = []
    for source in discovery.files:
        if source.language is not Language.PYTHON:
            continue
        try:
            with time_limit(config.parse_timeout_seconds):
                checked = _check(source, config)
                tick()
        except FileTimeoutError:
            checked = SkippedFile(source.path, SkipReason.TIMED_OUT)
        if isinstance(checked, SkippedFile):
            skipped.append(checked)
            continue
        scanned += 1
        if checked is None:
            unparsed += 1
            continue
        findings += checked.findings
        ignored += checked.ignored
        warnings += checked.warnings
    skipped.sort(key=lambda file: file.path)
    return ScanResult(
        tuple(findings),
        tuple(skipped),
        scanned,
        ignored,
        tuple(warnings),
        unparsed,
    )


@dataclass(frozen=True, slots=True)
class _Checked:
    findings: list[Finding]
    ignored: int
    warnings: list[str]


def _might_matter(text: bytes) -> bool:
    """Whether parsing could change the result of the scan."""
    return (
        might_have_handlers(text)
        or might_have_text_streams(text)
        or b"losterror:" in text  # an unknown rule in a comment is warned about
    )


def _check(source: SourceFile, config: Config) -> _Checked | SkippedFile | None:
    """Analyze one file. None: nothing in it could match, so it was not parsed."""
    parsed = parse_file(source, config, _might_matter)
    if parsed is None or isinstance(parsed, SkippedFile):
        return parsed
    if parsed.has_errors:
        # A partial tree could hide the code that does tell the client.
        return SkippedFile(source.path, SkipReason.SYNTAX_ERROR)
    found: list[Finding] = []
    if might_have_handlers(parsed.text):
        found += le001(extract_stream_handlers(parsed))
    if might_have_text_streams(parsed.text):
        found += le003(extract_text_streams(parsed))
    found = [f for f in found if f.rule not in config.disable]
    suppressions = extract_suppressions(parsed)
    warnings = [
        f"{source.path}:{line}: unknown rule '{rule}' in ignore comment"
        for line, rule in suppressions.unknown
    ]
    if not found:
        return _Checked([], 0, warnings)
    kept = [f for f in found if not _is_ignored(f, suppressions.lines)]
    lines = _masked_lines(parsed)
    findings = [
        replace(f, snippet=_snippet(lines, f.location.start_line))
        for f in sorted(kept, key=lambda f: f.location.start_line)
    ]
    return _Checked(findings, len(found) - len(kept), warnings)


def _is_ignored(
    finding: Finding, suppressions: Mapping[int, frozenset[str] | None]
) -> bool:
    rules = suppressions.get(finding.location.start_line, frozenset())
    return rules is None or finding.rule in rules


def _masked_lines(parsed: ParsedFile) -> list[str]:
    # Masked as a whole: a secret can span more lines than a snippet.
    pieces, done = [], 0
    for start, end in extract_secret_strings(parsed):
        newlines = b"\n" * parsed.text.count(b"\n", start, end)
        pieces += [parsed.text[done:start], b'"****"', newlines]
        done = end
    pieces.append(parsed.text[done:])
    return mask(b"".join(pieces).decode("utf-8", errors="replace")).split("\n")


def _snippet(lines: list[str], line: int) -> Snippet:
    first = max(1, line - _LINES_BEFORE)
    window = lines[first - 1 : line + _LINES_AFTER]
    # A file that ends in a newline has an empty last "line".
    while window and first + len(window) - 1 > line and not window[-1].strip():
        window.pop()
    return Snippet(first, tuple(window))
