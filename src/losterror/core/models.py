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
class Finding:
    location: Location
    rule: str
    message: str
