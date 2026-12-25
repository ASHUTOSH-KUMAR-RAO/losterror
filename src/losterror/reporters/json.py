"""JSON output, described in docs/json-output.md."""

import json
from typing import Any

from losterror.core.models import RULES, Finding, ScanResult, docs_url
from losterror.core.secrets import clean, escape

# Raised when a key is removed or renamed, or its meaning changes.
SCHEMA_VERSION = 1


def render(result: ScanResult, version: str) -> str:
    document = {
        "schema_version": SCHEMA_VERSION,
        "tool_version": version,
        "summary": {
            "findings": len(result.findings),
            "ignored": result.ignored,
            "scanned_files": result.scanned,
            "unparsed_files": result.unparsed,
            "skipped_files": len(result.skipped),
        },
        "findings": [_finding(finding) for finding in result.findings],
        "skipped": [
            {"path": clean(s.path), "reason": str(s.reason)} for s in result.skipped
        ],
    }
    # ensure_ascii (the default) keeps the output safe for any pipe encoding.
    return json.dumps(document, indent=2)


def _finding(finding: Finding) -> dict[str, Any]:
    location, snippet = finding.location, finding.snippet
    return {
        "rule": finding.rule,
        "severity": str(RULES[finding.rule].severity),
        "message": finding.message,
        "path": clean(location.path),
        "start_line": location.start_line,
        "start_column": location.start_column,
        "end_line": location.end_line,
        "end_column": location.end_column,
        "fix": RULES[finding.rule].fix,
        "docs_url": docs_url(finding.rule),
        "snippet": None
        if snippet is None
        else {
            "start_line": snippet.start_line,
            "lines": [escape(line.expandtabs(4)) for line in snippet.lines],
        },
    }
