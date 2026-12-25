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

    ``silent`` means it is proven that the client is not told about the error.
    """

    location: Location
    silent: bool


@dataclass(frozen=True, slots=True)
class Finding:
    location: Location
    rule: str
    message: str
