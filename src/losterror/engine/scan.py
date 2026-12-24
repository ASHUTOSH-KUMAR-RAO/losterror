"""Run the pipeline: discover, parse, extract, apply rules."""

from dataclasses import dataclass
from pathlib import Path

from losterror.core.config import load_config
from losterror.core.models import Finding, Language, SkippedFile, SkipReason
from losterror.engine.discovery import discover
from losterror.extractors.python import extract_stream_handlers
from losterror.parsers import parse_file
from losterror.rules.le001 import le001


@dataclass(frozen=True, slots=True)
class ScanResult:
    findings: tuple[Finding, ...]
    skipped: tuple[SkippedFile, ...]
    scanned: int


def scan(root: Path) -> ScanResult:
    """Scan the Python files under ``root``."""
    config = load_config(root)
    discovery = discover(root, config)
    findings: list[Finding] = []
    skipped = list(discovery.skipped)
    scanned = 0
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
            findings += le001(extract_stream_handlers(parsed))
    skipped.sort(key=lambda file: file.path)
    return ScanResult(tuple(findings), tuple(skipped), scanned)
