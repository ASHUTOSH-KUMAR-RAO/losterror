"""Find the source files under a scan root. Symlinks are never followed."""

import os
import re
import stat
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

from pathspec import GitIgnoreSpec
from pathspec.pattern import RegexPattern

from losterror.core.config import Config, is_unsupported_pattern
from losterror.core.models import Language, SkippedFile, SkipReason, SourceFile

_LANGUAGES = {
    ".py": Language.PYTHON,
    ".ts": Language.TYPESCRIPT,
    ".mts": Language.TYPESCRIPT,
    ".cts": Language.TYPESCRIPT,
    ".tsx": Language.TSX,
    ".js": Language.JAVASCRIPT,
    ".mjs": Language.JAVASCRIPT,
    ".cjs": Language.JAVASCRIPT,
    ".jsx": Language.JSX,
}
_DECLARATIONS = (".d.ts", ".d.mts", ".d.cts")
_ALWAYS_IGNORED = frozenset(
    {".git", "node_modules", ".venv", "venv", "__pycache__", "dist", "build", ".next"}
)
# A Windows junction is a link that is_symlink() does not report.
_JUNCTION_TAG = 0xA0000003


@dataclass(frozen=True, slots=True)
class _Pattern:
    """One ignore pattern, taken apart once rather than for every path."""

    include: bool
    directory_only: bool
    everything: bool  # "**", "/**" and "**/**" match every entry
    anywhere: bool  # no slash: about the name, at any depth
    inside: bool  # "a/**"
    regex: re.Pattern[str] | None
    anchored: bool


# The directory a .gitignore is in ("" or "a/b/") and its patterns, last first.
_Patterns = tuple[_Pattern, ...]
_Rules = tuple[tuple[str, _Patterns], ...]


@dataclass(frozen=True, slots=True)
class Discovery:
    """Files to parse and files passed over, both sorted by path."""

    files: tuple[SourceFile, ...]
    skipped: tuple[SkippedFile, ...]


def discover(root: Path, config: Config) -> Discovery:
    """Find source files under ``root``, a directory or a single file.

    Ignored paths are left out of the result. Every other file that will not be
    analyzed is listed in ``skipped`` with the reason. A single file given as
    the root is taken as asked for: ignore rules do not apply to it. A link to
    a directory given as the root is followed; no link below it is.
    ``.gitignore`` files above the root are not read. Patterns with a POSIX
    class such as ``[[:alpha:]]`` are unsupported: a ``.gitignore`` line that
    has one is dropped without a warning.
    """
    files: list[SourceFile] = []
    skipped: list[SkippedFile] = []

    def add(path: Path, relative: str, info: os.stat_result) -> None:
        language = _language(path.name)
        if language is None:
            return
        if not stat.S_ISREG(info.st_mode):
            # Opening a pipe or a device could block forever.
            skipped.append(SkippedFile(relative, SkipReason.UNREADABLE))
        elif info.st_size > config.max_file_size:
            skipped.append(SkippedFile(relative, SkipReason.TOO_LARGE))
        else:
            files.append(SourceFile(relative, path.absolute(), language))

    if not root.is_dir():
        info = root.lstat()  # raises FileNotFoundError for a missing root
        if _is_link(info):
            skipped.append(SkippedFile(root.name, SkipReason.SYMLINK))
        else:
            add(root, root.name, info)
        return Discovery(tuple(files), tuple(skipped))

    excludes = _compile(GitIgnoreSpec.from_lines(config.exclude))
    pending: list[tuple[Path, str, _Rules]] = [(root, "", ())]
    while pending:
        directory, prefix, rules = pending.pop()
        try:
            with os.scandir(directory) as scan:
                entries = list(scan)
        except OSError:
            path = prefix.rstrip("/") or "."
            skipped.append(SkippedFile(path, SkipReason.UNREADABLE))
            continue

        for entry in entries:
            if entry.name == ".gitignore":
                patterns = _read_gitignore(entry, prefix, config, skipped)
                if patterns is not None:
                    rules = (*rules, (prefix, patterns))

        for entry in entries:
            # Most files are not source code. Whether such a file is ignored or
            # not makes no difference, so it is left before any of that work.
            if _language(entry.name) is None and entry.is_file(follow_symlinks=False):
                continue
            relative = prefix + entry.name
            try:
                # Not entry.stat(): on Windows it is cached from the listing.
                info = os.lstat(entry.path)
            except OSError:
                skipped.append(SkippedFile(relative, SkipReason.UNREADABLE))
                continue
            is_dir = stat.S_ISDIR(info.st_mode) and not _is_link(info)
            if entry.name in _ALWAYS_IGNORED and (is_dir or _is_link(info)):
                continue
            # A trailing slash is how patterns such as "logs/" tell a directory.
            match_path = f"{relative}/" if is_dir else relative
            if _is_git_ignored(match_path, rules) or _decide(excludes, match_path):
                continue
            if _is_link(info):
                skipped.append(SkippedFile(relative, SkipReason.SYMLINK))
            elif is_dir:
                pending.append((Path(entry.path), match_path, rules))
            else:
                add(Path(entry.path), relative, info)

    files.sort(key=lambda file: file.path)
    skipped.sort(key=lambda file: file.path)
    return Discovery(tuple(files), tuple(skipped))


def _language(name: str) -> Language | None:
    lower = name.lower()
    if lower.endswith(_DECLARATIONS):
        return None
    return _LANGUAGES.get(os.path.splitext(lower)[1])


def _is_link(info: os.stat_result) -> bool:
    return stat.S_ISLNK(info.st_mode) or (
        getattr(info, "st_reparse_tag", 0) == _JUNCTION_TAG
    )


def _compile(spec: GitIgnoreSpec) -> _Patterns:
    return tuple(
        _take_apart(pattern, pattern.include)
        for pattern in reversed(spec.patterns)
        if pattern.include is not None
    )


def _take_apart(pattern: RegexPattern, include: bool) -> _Pattern:
    line = str(pattern.pattern).rstrip().removeprefix("!")
    body = line.removesuffix("/")
    regex = pattern.regex
    return _Pattern(
        include,
        directory_only=line != body,
        everything=all(part in ("", "**") for part in body.split("/")),
        anywhere="/" not in body,
        inside=body.endswith("/**"),
        regex=regex,
        anchored=regex is not None and regex.pattern.startswith("^"),
    )


def _is_git_ignored(path: str, rules: _Rules) -> bool:
    # The deepest .gitignore with a matching pattern decides, as in git.
    for prefix, patterns in reversed(rules):
        ignored = _decide(patterns, path[len(prefix) :])
        if ignored is not None:
            return ignored
    return False


def _decide(patterns: _Patterns, path: str) -> bool | None:
    """The verdict of the last pattern that matches, or None if none does.

    GitIgnoreSpec.check_file() is not used: it judges a path together with its
    parent directories, and so ignores "a/" under "*" + "!*/". The walk has
    already pruned ignored parents, so only the entry itself is in question.
    """
    if not patterns:
        return None
    is_dir = path.endswith("/")
    start = _name_start(path)
    name, parents = path[start:], path[:start]
    for pattern in patterns:
        if pattern.directory_only and not is_dir:
            continue
        if pattern.everything:
            return pattern.include
        if pattern.regex is None:
            continue
        if pattern.anywhere:
            if pattern.regex.search(name):
                return pattern.include
        # "a/**" is everything inside "a": ask whether "a" matches the parents.
        elif pattern.inside:
            if pattern.regex.search(parents):
                return pattern.include
        else:
            match = pattern.regex.search(path)
            # An anchored regex must use up the path, so that matching a parent
            # does not count. An unanchored one means "any entry", as "**/*".
            if match and (not pattern.anchored or match.end() == len(path)):
                return pattern.include
    return None


def _name_start(path: str) -> int:
    return path.rfind("/", 0, -1) + 1


def _read_gitignore(
    entry: os.DirEntry[str],
    prefix: str,
    config: Config,
    skipped: list[SkippedFile],
) -> _Patterns | None:
    try:
        # A linked .gitignore is not read; the walk records it as a symlink.
        if not entry.is_file(follow_symlinks=False):
            return None
        with open(entry.path, "rb") as file:
            raw = file.read(config.max_file_size + 1)
    except OSError:
        skipped.append(SkippedFile(prefix + entry.name, SkipReason.UNREADABLE))
        return None
    if len(raw) > config.max_file_size:
        skipped.append(SkippedFile(prefix + entry.name, SkipReason.TOO_LARGE))
        return None
    lines = raw.decode("utf-8-sig", errors="replace").split("\n")
    return _compile(GitIgnoreSpec.from_lines(_valid_patterns(lines)))


def _valid_patterns(lines: Sequence[str]) -> list[str]:
    """Drop the lines pathspec cannot compile, or would compile wrongly."""
    valid = []
    for line in (line.removesuffix("\r") for line in lines):
        if is_unsupported_pattern(line):
            continue
        try:
            GitIgnoreSpec.from_lines([line])
        except (ValueError, re.error):
            continue
        valid.append(line)
    return valid
