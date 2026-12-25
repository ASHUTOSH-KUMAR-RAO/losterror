"""Configuration, read from ``losterror.toml`` or ``pyproject.toml``."""

import re
import tomllib
from dataclasses import dataclass, fields
from pathlib import Path
from typing import Any

from pathspec import GitIgnoreSpec

from losterror.core.models import RULES

_MAX_CONFIG_BYTES = 1024 * 1024
# The config comes from the scanned project, so its limits have limits.
_MAX_FILE_SIZE_LIMIT = 100 * 1024 * 1024
_MAX_TIMEOUT_SECONDS = 3600
# "[[:alpha:]]" and the like: pathspec compiles them to a wrong regex.
_POSIX_CLASS = re.compile(r"\[[!^]?\]?[^\]]*\[:[a-z]+:\]")


class ConfigError(Exception):
    """The configuration cannot be used. The message names the file."""


@dataclass(frozen=True, slots=True)
class Config:
    exclude: tuple[str, ...] = ()
    max_file_size: int = 1024 * 1024
    parse_timeout_seconds: float = 5
    disable: tuple[str, ...] = ()


def is_unsupported_pattern(pattern: str) -> bool:
    """Whether a gitignore-style pattern uses a POSIX character class."""
    return not pattern.startswith("#") and _POSIX_CLASS.search(pattern) is not None


def load_config(root: Path) -> Config:
    """Load the configuration for a scan root (a directory or a single file).

    ``losterror.toml`` wins over ``[tool.losterror]`` in ``pyproject.toml``.
    """
    directory = root if root.is_dir() else root.parent
    data = _read_toml(directory, "losterror.toml")
    if data is not None:
        return _build(data, "losterror.toml", "")

    data = _read_toml(directory, "pyproject.toml")
    tool = (data or {}).get("tool")
    if not isinstance(tool, dict) or "losterror" not in tool:
        return Config()
    table = tool["losterror"]
    if not isinstance(table, dict):
        raise ConfigError("pyproject.toml: tool.losterror must be a table")
    return _build(table, "pyproject.toml", "tool.losterror.")


def _read_toml(directory: Path, name: str) -> dict[str, Any] | None:
    path = directory / name
    try:
        if not path.is_symlink() and not path.exists():
            return None
        if not path.resolve().is_relative_to(directory.resolve()):
            raise ConfigError(f"{name}: is a symlink to outside the scan root")
        if not path.is_file():
            raise ConfigError(f"{name}: is not a regular file")
        with path.open("rb") as file:
            raw = file.read(_MAX_CONFIG_BYTES + 1)
        if len(raw) > _MAX_CONFIG_BYTES:
            raise ConfigError(f"{name}: is larger than 1 MiB")
        return tomllib.loads(raw.decode("utf-8-sig"))
    except (OSError, UnicodeError, tomllib.TOMLDecodeError, RecursionError) as error:
        raise ConfigError(f"{name}: {error}") from error


def _build(table: dict[str, Any], name: str, prefix: str) -> Config:
    known = {field.name for field in fields(Config)}
    for key in table:
        if key not in known:
            raise ConfigError(f"{name}: unknown key '{prefix}{key}'")

    def fail(key: str, expected: str) -> ConfigError:
        return ConfigError(f"{name}: '{prefix}{key}' must be {expected}")

    default = Config()
    exclude = table.get("exclude", list(default.exclude))
    if not isinstance(exclude, list) or not all(isinstance(p, str) for p in exclude):
        raise fail("exclude", "a list of strings")
    for pattern in exclude:
        if is_unsupported_pattern(pattern):
            raise fail("exclude", f"free of POSIX classes, unsupported: {pattern}")
    try:
        GitIgnoreSpec.from_lines(exclude)
    except (ValueError, re.error) as error:
        raise fail("exclude", f"gitignore-style patterns ({error})") from error

    # type() rather than isinstance(): TOML booleans must not pass as numbers.
    size = table.get("max_file_size", default.max_file_size)
    if type(size) is not int or not 0 < size <= _MAX_FILE_SIZE_LIMIT:
        raise fail("max_file_size", "a number of bytes from 1 to 104857600")

    timeout = table.get("parse_timeout_seconds", default.parse_timeout_seconds)
    if type(timeout) not in (int, float) or not 0 < timeout <= _MAX_TIMEOUT_SECONDS:
        raise fail("parse_timeout_seconds", "a number above 0 and at most 3600")

    disable = table.get("disable", list(default.disable))
    if not isinstance(disable, list) or not all(isinstance(r, str) for r in disable):
        raise fail("disable", "a list of rule IDs")
    for rule in disable:
        if rule not in RULES:
            known_rules = ", ".join(RULES)
            raise fail("disable", f"rule IDs from {known_rules}, not '{rule}'")

    return Config(tuple(exclude), size, timeout, tuple(disable))
