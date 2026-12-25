"""Find ``# losterror: ignore`` comments."""

import re
from dataclasses import dataclass

from losterror.core.models import RULES
from losterror.parsers.parser import ParsedFile, walk

# "ignore" or "ignore[LE001, LE003]". A broken form such as "ignore[" or
# "ignore-file" silences nothing.
_MARKER = re.compile(
    r"#\s*losterror:\s*ignore(?:\s*\[([^\]]{0,200})\]|(?![\w-])(?!\s*\[))"
)


@dataclass(frozen=True, slots=True)
class Suppressions:
    """``lines``: the rules silenced on each line; None means every rule.

    ``unknown``: the line and text of each rule ID that names no rule.
    """

    lines: dict[int, frozenset[str] | None]
    unknown: tuple[tuple[int, str], ...]


def extract_suppressions(parsed: ParsedFile) -> Suppressions:
    """A comment covers its own line, and the next one if it stands alone."""
    lines: dict[int, frozenset[str] | None] = {}
    unknown: list[tuple[int, str]] = []
    # Most files have no marker and need no second walk of the tree.
    nodes = walk(parsed.tree.root_node) if b"losterror:" in parsed.text else ()
    for node in nodes:
        if node.type != "comment" or node.text is None:
            continue
        match = _MARKER.search(node.text.decode("utf-8", errors="replace"))
        if not match:
            continue
        line, column = node.start_point.row + 1, node.start_point.column
        rules = None
        if match[1] is not None:
            rules = frozenset(rule.strip() for rule in match[1].split(",")) - {""}
            unknown += [(line, rule) for rule in sorted(rules - RULES.keys())]
        before = parsed.text[node.start_byte - column : node.start_byte]
        for covered in (line,) if before.strip() else (line, line + 1):
            current = lines.get(covered, frozenset())
            lines[covered] = (
                None if rules is None or current is None else current | rules
            )
    return Suppressions(lines, tuple(unknown))
