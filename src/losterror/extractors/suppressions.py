"""Find ``# losterror: ignore`` comments."""

import re

from losterror.parsers.parser import ParsedFile, walk

# "ignore" or "ignore[LE001, LE003]". A broken form such as "ignore[" or
# "ignore-file" silences nothing.
_MARKER = re.compile(
    r"#\s*losterror:\s*ignore(?:\s*\[([^\]]{0,200})\]|(?![\w-])(?!\s*\[))"
)


def extract_suppressions(parsed: ParsedFile) -> dict[int, frozenset[str] | None]:
    """The rules each comment silences, by line. None means every rule."""
    suppressions: dict[int, frozenset[str] | None] = {}
    for node in walk(parsed.tree.root_node):
        if node.type != "comment" or node.text is None:
            continue
        match = _MARKER.search(node.text.decode("utf-8", errors="replace"))
        if match:
            rules = match[1]
            suppressions[node.start_point.row + 1] = (
                None
                if rules is None
                else frozenset(rule.strip() for rule in rules.split(","))
            )
    return suppressions
