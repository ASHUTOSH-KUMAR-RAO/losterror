"""Run the pipeline: discover, parse, extract, apply rules."""

from dataclasses import dataclass
from pathlib import Path

from losterror.core.config import load_config
from losterror.core.models import Finding, Language, SkippedFile, SkipReason
from losterror.engine.discovery import discover
from losterror.extractors.python import extract_stream_handlers
from losterror.extractors.text_streams import extract_text_streams
from losterror.parsers import parse_file
from losterror.rules.le001 import le001
from losterror.rules.le003 import le003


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
            found = le001(extract_stream_handlers(parsed))
            found += le003(extract_text_streams(parsed))
            findings += sorted(found, key=lambda f: f.location.start_line)
    skipped.sort(key=lambda file: file.path)
    return ScanResult(tuple(findings), tuple(skipped), scanned)
