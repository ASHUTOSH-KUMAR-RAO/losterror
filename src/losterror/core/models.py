"""Data shared by every layer."""

from dataclasses import dataclass
from enum import StrEnum
from pathlib import Path


class Language(StrEnum):
    PYTHON = "python"
    TYPESCRIPT = "typescript"
    TSX = "tsx"
    JAVASCRIPT = "javascript"
    JSX = "jsx"


class SkipReason(StrEnum):
    TOO_LARGE = "too large"
    NOT_DECODABLE = "not decodable"
    SYMLINK = "symlink"
    UNREADABLE = "unreadable"
    TIMED_OUT = "timed out"
    SYNTAX_ERROR = "syntax error"


@dataclass(frozen=True, slots=True)
class SourceFile:
    """A file to parse. ``path`` is POSIX and relative to the scan root."""

    path: str
    absolute_path: Path
    language: Language


@dataclass(frozen=True, slots=True)
class SkippedFile:
    """A path that was not analyzed. ``path`` is POSIX, relative to the root."""

    path: str
    reason: SkipReason


@dataclass(frozen=True, slots=True)
class Location:
    """A span of source text.

    ``path`` is POSIX and relative to the scan root. Lines and columns are
    1-based. Columns count characters (Unicode code points), not bytes, so a
    tab and an emoji are one column each. The end is exclusive: ``end_column``
    is the column just after the last character. A byte order mark is not
    counted.
    """

    path: str
    start_line: int
    start_column: int
    end_line: int
    end_column: int


@dataclass(frozen=True, slots=True)
class StreamHandler:
    """A handler of an LLM SDK error inside a stream that feeds the client.

    ``only_logs``: the handler just logs or ignores. ``guards_output``: the
    ``try`` body yields, or the handler returns. ``may_tell_later``: something
    that runs afterwards could still reach the client.
    """

    location: Location
    only_logs: bool
    guards_output: bool
    may_tell_later: bool


@dataclass(frozen=True, slots=True)
class TextStream:
    """A loop that reads answer text from a stream of an LLM.

    ``reads_stop_reason`` is true if a finish or stop reason is read anywhere in
    the function around the loop. ``passes_response_on`` is true if something
    holding that reason is used as a value, such as a whole chunk.
    """

    location: Location
    yields_text: bool
    reads_stop_reason: bool
    passes_response_on: bool


@dataclass(frozen=True, slots=True)
class Snippet:
    """Source lines around a finding, with secrets masked."""

    start_line: int
    lines: tuple[str, ...]


class Severity(StrEnum):
    ERROR = "error"
    WARNING = "warning"


@dataclass(frozen=True, slots=True)
class Rule:
    severity: Severity
    fix: str  # one line


@dataclass(frozen=True, slots=True)
class Finding:
    location: Location
    rule: str
    message: str
    snippet: Snippet | None = None


@dataclass(frozen=True, slots=True)
class ScanResult:
    findings: tuple[Finding, ...]
    skipped: tuple[SkippedFile, ...]
    scanned: int
    ignored: int = 0
    warnings: tuple[str, ...] = ()
    # Of ``scanned``: files with nothing a rule could match, so never parsed.
    unparsed: int = 0


# Every rule by its ID.
RULES = {
    "LE001": Rule(
        Severity.ERROR,
        "Send the client an error event from the handler, or re-raise.",
    ),
    "LE003": Rule(
        Severity.WARNING,
        "Check finish_reason or stop_reason and tell the caller it was cut off.",
    ),
}


def docs_url(rule: str) -> str:
    repository = "https://github.com/ASHUTOSH-KUMAR-RAO/losterror"
    return f"{repository}/blob/main/docs/rules/{rule}.md"
