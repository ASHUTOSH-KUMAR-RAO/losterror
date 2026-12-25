"""SARIF 2.1.0 output, for code scanning tools."""

import json
from typing import Any
from urllib.parse import quote

from losterror.core.models import RULES, Finding, ScanResult, docs_url
from losterror.core.secrets import clean

_SCHEMA = "https://json.schemastore.org/sarif-2.1.0.json"


def render(result: ScanResult, version: str) -> str:
    """Paths are relative to the scan root."""
    messages = {finding.rule: finding.message for finding in result.findings}
    run = {
        "tool": {
            "driver": {
                "name": "LostError",
                "version": version,
                "informationUri": "https://github.com/ASHUTOSH-KUMAR-RAO/losterror",
                "rules": [
                    {
                        "id": rule,
                        "shortDescription": {"text": messages.get(rule, info.fix)},
                        "help": {"text": info.fix},
                        "helpUri": docs_url(rule),
                        "defaultConfiguration": {"level": str(info.severity)},
                    }
                    for rule, info in RULES.items()
                ],
            }
        },
        "columnKind": "unicodeCodePoints",
        "results": [_result(finding) for finding in result.findings],
        # A file that was not analyzed must not pass for a clean one.
        "invocations": [
            {
                "executionSuccessful": True,
                "toolExecutionNotifications": [
                    {
                        "level": "warning",
                        "message": {"text": f"Not analyzed: {s.reason}"},
                        "locations": [_location(s.path)],
                    }
                    for s in result.skipped
                ],
            }
        ],
    }
    document = {"$schema": _SCHEMA, "version": "2.1.0", "runs": [run]}
    return json.dumps(document, indent=2)


def _location(path: str) -> dict[str, Any]:
    return {"physicalLocation": {"artifactLocation": {"uri": quote(clean(path))}}}


def _result(finding: Finding) -> dict[str, Any]:
    at = finding.location
    location = _location(at.path)
    location["physicalLocation"]["region"] = {
        "startLine": at.start_line,
        "startColumn": at.start_column,
        "endLine": at.end_line,
        "endColumn": at.end_column,
    }
    return {
        "ruleId": finding.rule,
        "level": str(RULES[finding.rule].severity),
        "message": {"text": f"{finding.message}. {RULES[finding.rule].fix}"},
        "locations": [location],
    }
