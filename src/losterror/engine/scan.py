"""Run the pipeline: discover, parse, extract, apply rules."""

from collections.abc import Mapping
from dataclasses import replace
from pathlib import Path

from losterror.core.config import load_config
from losterror.core.models import (
    Finding,
    Language,
    ScanResult,
    SkippedFile,
    SkipReason,
    Snippet,
)
from losterror.core.secrets import mask
from losterror.engine.discovery import discover
from losterror.extractors.python import extract_stream_handlers
from losterror.extractors.suppressions import extract_suppressions
from losterror.extractors.text_streams import extract_text_streams
from losterror.parsers import parse_file
from losterror.rules.le001 import le001
from losterror.rules.le003 import le003

_CONTEXT_LINES = 2


def scan(root: Path) -> ScanResult:
    """Scan the Python files under ``root``."""
    config = load_config(root)
    discovery = discover(root, config)
    findings: list[Finding] = []
    skipped = list(discovery.skipped)
    scanned = ignored = 0
    for source in discovery.files:
        if source.language is not Language.PYTHON:
            continue
        parsed = parse_file(source, config)
        if isinstance(parsed, SkippedFile):
            skipped.append(parsed)
        elif parsed.has_errors:
            # A partial tree could hide the code that does tell the client.
            skipped.append(SkippedFile(source.path, SkipReason.SYNTAX_ERROR))
        else:
            scanned += 1
            found = le001(extract_stream_handlers(parsed))
            found += le003(extract_text_streams(parsed))
            found = [f for f in found if f.rule not in config.disable]
            if not found:
                continue
            suppressions = extract_suppressions(parsed)
            kept = [f for f in found if not _is_ignored(f, suppressions)]
            ignored += len(found) - len(kept)
            # Masked as a whole: a secret can span more lines than a snippet.
            lines = mask(parsed.text.decode("utf-8", errors="replace")).split("\n")
            findings += [
                replace(f, snippet=_snippet(lines, f.location.start_line))
                for f in sorted(kept, key=lambda f: f.location.start_line)
            ]
    skipped.sort(key=lambda file: file.path)
    return ScanResult(tuple(findings), tuple(skipped), scanned, ignored)


def _is_ignored(
    finding: Finding, suppressions: Mapping[int, frozenset[str] | None]
) -> bool:
    line = finding.location.start_line
    for number in (line, line - 1):
        if number in suppressions:
            rules = suppressions[number]
            if rules is None or finding.rule in rules:
                return True
    return False


def _snippet(lines: list[str], line: int) -> Snippet:
    first = max(1, line - _CONTEXT_LINES)
    window = lines[first - 1 : line + _CONTEXT_LINES]
    # A file that ends in a newline has an empty last "line".
    while window and first + len(window) - 1 > line and not window[-1].strip():
        window.pop()
    return Snippet(first, tuple(window))
