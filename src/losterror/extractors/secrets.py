"""Find the string literals that the syntax tree shows to be secret.

Patterns over text cannot follow a value that is joined together from parts, as
in ``api_key = prefix + "abc" + "def"``. The tree can.
"""

from collections.abc import Iterator

from tree_sitter import Node

from losterror.core.deadline import tick
from losterror.core.secrets import is_secret_name, mask
from losterror.parsers.parser import ParsedFile, walk

# The field that holds the name and the field that holds what it is given.
_BINDINGS = {
    "assignment": ("left", "right"),
    "augmented_assignment": ("left", "right"),
    "keyword_argument": ("name", "value"),
    "default_parameter": ("name", "value"),
    "typed_default_parameter": ("name", "value"),
    "named_expression": ("name", "value"),
    "pair": ("key", "value"),
}
# Their first argument says what to look up and is not the secret.
_LOOKUPS = {"get", "getenv", "getattr", "pop", "setdefault"}
_JOINS = {"binary_operator", "concatenated_string"}


def extract_secret_strings(parsed: ParsedFile) -> list[tuple[int, int]]:
    """Byte ranges of secret string literals, in order and not overlapping."""
    ranges: set[tuple[int, int]] = set()
    # Nodes already looked at, so that nested expressions stay linear.
    named: set[int] = set()
    joined: set[int] = set()
    for node in walk(parsed.tree.root_node):
        for value in _secret_values(node):
            ranges.update(_span(s) for s in _strings(value, named))
        if node.type in _JOINS and node.id not in joined:
            # "sk-" + "..." has the shape of a key only when put together.
            strings = list(_strings(node, joined))
            whole = "".join(_content(s) for s in strings)
            if mask(whole) != whole:
                ranges.update(_span(s) for s in strings)
    result: list[tuple[int, int]] = []
    for start, end in sorted(ranges):
        if not result or start >= result[-1][1]:
            result.append((start, end))
    return result


def _secret_values(node: Node) -> list[Node]:
    """What ``node`` gives to, or compares with, a secret name."""
    if node.type == "comparison_operator":
        operands = node.named_children
        if any(_is_secret(operand) for operand in operands):
            return operands
        return []
    if node.type not in _BINDINGS:
        return []
    name_field, value_field = _BINDINGS[node.type]
    # A typed default names its parameter "name", a typed assignment "left".
    name = node.child_by_field_name(name_field)
    value = node.child_by_field_name(value_field)
    return [value] if value and name and _is_secret(name) else []


def _is_secret(target: Node) -> bool:
    pending = [target]
    while pending:
        tick()
        node = pending.pop()
        if node.type == "identifier":
            if is_secret_name(_text(node)):
                return True
        elif node.type == "string":
            if is_secret_name(_content(node)):
                return True
        elif node.type == "attribute":
            pending += filter(None, [node.child_by_field_name("attribute")])
        elif node.type in ("subscript", "pattern_list", "tuple_pattern"):
            pending += node.named_children
    return False


def _strings(value: Node, seen: set[int]) -> Iterator[Node]:
    """The string literals that make up ``value``, leaving out lookup keys."""
    pending = [value]
    while pending:
        tick()
        node = pending.pop()
        if node.id in seen:
            continue
        seen.add(node.id)
        if node.type == "string":
            if _content(node):
                yield node
            continue
        children = node.named_children
        if node.type == "subscript":
            children = children[:1]
        elif node.type == "comparison_operator":
            continue
        elif node.type == "pair":
            children = children[1:]
        elif node.type == "call":
            children = _call_parts(node)
        # Reversed, so that the strings come out in the order they are read.
        pending += reversed(children)


def _call_parts(call: Node) -> list[Node]:
    function = call.child_by_field_name("function")
    arguments = call.child_by_field_name("arguments")
    if function is None or arguments is None:
        return []
    name = function.child_by_field_name("attribute") or function
    values = arguments.named_children
    if _text(name) in _LOOKUPS:
        values = values[1:]
    else:
        # A keyword argument is judged by its own name: a prompt or a model
        # passed to a call whose result is called "token" is not a secret.
        values = [v for v in values if v.type != "keyword_argument"]
    # The function holds the string in "abc".format() and "".join().
    return [function, *values]


def _span(node: Node) -> tuple[int, int]:
    return node.start_byte, node.end_byte


def _text(node: Node) -> str:
    return (node.text or b"").decode("utf-8", errors="replace")


def _content(string: Node) -> str:
    return "".join(_text(c) for c in string.children if c.type == "string_content")
