"""Facts about Python loops over a streamed LLM answer.

A stream is recognised by the shape of the code that reads it, not by where the
client comes from, which is often another file:

* OpenAI: ``chunk.choices[0].delta.content``
* Anthropic events: ``event.delta.text``, in a loop that names the event type
* Anthropic helper: ``for text in stream.text_stream``
"""

from tree_sitter import Node

from losterror.core.deadline import tick
from losterror.core.models import TextStream
from losterror.extractors.python import _LOG_METHODS, _LOGGERS, _own, _text
from losterror.parsers import ParsedFile, walk

# An expression as the names that lead to it: ("chunk", "choices", "0").
_Path = tuple[str, ...]
# No answer is this deep. Without a limit, a long chain costs quadratic time.
_MAX_PATH = 64

_REASONS = frozenset({"finish_reason", "stop_reason"})
_ANTHROPIC_EVENTS = frozenset(
    {"content_block_delta", "text_delta", "ContentBlockDeltaEvent", "TextDelta"}
)
# Methods that give the same item in another form.
_COPIES = frozenset({"dict", "model_dump"})
# Calls that look at a value without keeping it or sending it anywhere.
_INSPECTORS = frozenset({"isinstance", "hasattr", "getattr", "len", "type", "print"})
_TESTS = frozenset(
    {
        "if_statement",
        "elif_clause",
        "while_statement",
        "not_operator",
        "comparison_operator",
        "boolean_operator",
    }
)


# Each node's parent by ID. Node.parent searches down from the root every time,
# which is quadratic over a deeply nested expression.
_Parents = dict[int, Node]


def might_have_text_streams(text: bytes) -> bool:
    """Whether ``text`` spells all that a yielding stream loop is made of."""
    return b"yield" in text and (b"delta" in text or b"text_stream" in text)


def extract_text_streams(parsed: ParsedFile) -> list[TextStream]:
    """Every loop in ``parsed`` that reads text from an LLM stream."""
    # Every shape spells one of these, so most files need no walk at all.
    if b"delta" not in parsed.text and b"text_stream" not in parsed.text:
        return []
    streams = []
    parents: _Parents = {}
    nodes = []
    for node in walk(parsed.tree.root_node):
        nodes.append(node)
        for child in node.children:
            parents[child.id] = node
    reasons: dict[int, bool] = {}  # by outermost function, asked once each
    for function in nodes:
        if function.type != "function_definition":
            continue
        body = list(_own(function))
        # ponytail: each loop reads the whole body again, so thousands of loops in
        # one function run into the time limit. Index the body once if real code
        # ever has that many.
        for loop in body:
            if loop.type != "for_statement":
                continue
            stream = _read(parsed, parents, reasons, function, body, loop)
            if stream is not None:
                streams.append(stream)
    return streams


def _read(
    parsed: ParsedFile,
    parents: _Parents,
    reasons: dict[int, bool],
    function: Node,
    body: list[Node],
    loop: Node,
) -> TextStream | None:
    variable = _loop_variable(loop)
    iterated = loop.child_by_field_name("right")
    block = loop.child_by_field_name("body")
    if not variable or iterated is None or block is None:
        return None
    inside = list(walk(block))
    over = _path(iterated, {})
    helper = over is not None and over[-1] == "text_stream"

    wanted: set[_Path] = set()
    carriers: set[_Path] = set()
    held_by: _Path | None = None  # the stream, if it can say why it ended
    if helper:
        assert over is not None  # noqa: S101 - implied by ``helper``
        wanted.add((variable,))
        held_by = over[:-1]
    else:
        wanted.add((variable, "choices", "0", "delta", "content"))
        carriers |= {(variable,), (variable, "choices"), (variable, "choices", "0")}
        if any(_word(node) in _ANTHROPIC_EVENTS for node in inside):
            wanted.add((variable, "delta", "text"))
            carriers.add((variable, "delta"))

    sources, paths = _follow(inside, wanted)
    if helper:
        sources |= {
            n.id for n in inside if n.type == "identifier" and _text(n) == variable
        }
    if not sources:
        return None

    outer = _outermost(function, parents)
    if outer.id not in reasons:
        reasons[outer.id] = _reads_reason(outer, parents)
    return TextStream(
        parsed.location(loop),
        yields_text=_yields(parents, body, sources),
        reads_stop_reason=reasons[outer.id],
        passes_response_on=_passes_on(
            parsed, parents, body, inside, paths, carriers, held_by
        ),
    )


def _loop_variable(loop: Node) -> str:
    """The name each item is bound to, also as ``for i, x in enumerate(...)``."""
    left = loop.child_by_field_name("left")
    right = loop.child_by_field_name("right")
    if left is not None and left.type == "identifier":
        return _text(left)
    if (
        left is not None
        and right is not None
        and left.type == "pattern_list"
        and right.type == "call"
        and _text(right.child_by_field_name("function")) == "enumerate"
    ):
        return _text(left.named_children[-1])
    return ""


def _word(node: Node) -> str:
    """The text of a name or of a string without its quotes."""
    if node.type == "identifier":
        return _text(node)
    return _literal(node) if node.type == "string" else ""


def _literal(node: Node | None) -> str:
    """The value of a plain string or integer, "" for anything else."""
    if node is None:
        return ""
    if node.type == "integer":
        return _text(node)
    if node.type != "string" or any(c.type == "interpolation" for c in node.children):
        return ""
    return "".join(_text(c) for c in node.children if c.type == "string_content")


def _path(node: Node | None, names: dict[str, _Path]) -> _Path | None:
    """``node`` as a path: ``a.b``, ``a["b"]``, ``a.get("b")``, ``getattr(a, "b")``."""
    keys: list[str] = []
    for _ in range(_MAX_PATH):
        tick()
        if node is None:
            break
        if node.type == "identifier":
            name = _text(node)
            path = (*names.get(name, (name,)), *reversed(keys))
            return path if len(path) <= _MAX_PATH else None
        if node.type == "attribute":
            keys.append(_text(node.child_by_field_name("attribute")))
            node = node.child_by_field_name("object")
        elif node.type == "subscript":
            key = _literal(node.child_by_field_name("subscript"))
            if not key:
                return None
            keys.append(key)
            node = node.child_by_field_name("value")
        elif node.type == "call":
            copied = _copied(node)
            if copied is not None:
                node = copied
                continue
            node, key = _lookup(node)
            if not key:
                return None
            keys.append(key)
        elif node.type in ("await", "parenthesized_expression") and node.named_children:
            node = node.named_children[0]
        else:
            return None
    return None


def _copied(call: Node) -> Node | None:
    """For ``a.dict()`` or ``a.model_dump()``, ``a``."""
    function = call.child_by_field_name("function")
    if (
        function is not None
        and function.type == "attribute"
        and _text(function.child_by_field_name("attribute")) in _COPIES
    ):
        return function.child_by_field_name("object")
    return None


def _lookup(call: Node) -> tuple[Node | None, str]:
    """For ``getattr(a, "b")`` or ``a.get("b")``, ``a`` and ``"b"``."""
    function = call.child_by_field_name("function")
    arguments = call.child_by_field_name("arguments")
    values = arguments.named_children if arguments else []
    if function is None or not values:
        return None, ""
    if function.type == "identifier" and _text(function) == "getattr":
        return (values[0], _literal(values[1])) if len(values) > 1 else (None, "")
    if (
        function.type == "attribute"
        and _text(function.child_by_field_name("attribute")) == "get"
    ):
        return function.child_by_field_name("object"), _literal(values[0])
    return None, ""


def _binding(node: Node) -> tuple[Node | None, Node | None]:
    """Target and value of ``a = b``, ``a += b`` or ``a := b``."""
    if node.type in ("assignment", "augmented_assignment"):
        return node.child_by_field_name("left"), node.child_by_field_name("right")
    if node.type == "named_expression":
        return node.child_by_field_name("name"), node.child_by_field_name("value")
    return None, None


def _follow(
    inside: list[Node], wanted: set[_Path]
) -> tuple[set[int], dict[int, _Path]]:
    """Walk a loop body in order, following the names given to parts of an item.

    Returns the expressions that are answer text, and the path of each one.
    """
    names: dict[str, _Path] = {}
    pending: list[tuple[int, str, _Path | None]] = []
    sources: set[int] = set()
    paths: dict[int, _Path] = {}
    for node in inside:
        # A name changes only after its whole assignment has been read.
        while pending and pending[-1][0] <= node.start_byte:
            _, name, path = pending.pop()
            if path is None:
                names.pop(name, None)
            else:
                names[name] = path

        if node.type == "for_statement":
            # "for choice in chunk.choices" names each choice.
            over = _path(node.child_by_field_name("right"), names)
            if over is not None and over[-1] == "choices":
                names[_loop_variable(node)] = (*over, "0")

        target, value = _binding(node)
        if target is not None and target.type == "identifier":
            path = _path(value, names) if node.type != "augmented_assignment" else None
            pending.append((node.end_byte, _text(target), path))

        path = _path(node, names)
        if path is not None:
            paths[node.id] = path
            if path in wanted:
                sources.add(node.id)
    return sources, paths


def _yields(parents: _Parents, body: list[Node], sources: set[int]) -> bool:
    """Whether the answer text, or something built from it, is yielded."""

    def read(expression: Node) -> tuple[bool, set[str]]:
        """Whether it holds answer text itself, and the names it reads."""
        holds, names = False, set()
        for node in walk(expression):
            holds = holds or node.id in sources
            if node.type in ("identifier", "attribute") and _is_use(node, parents):
                names.add(_text(node))
        return holds, names

    names: set[str] = set()  # built from answer text
    fed: dict[str, list[str]] = {}  # a name to the names built from it
    for node in body:
        target, value = _binding(node)
        if node.type == "call":
            function = node.child_by_field_name("function")
            if (
                function is not None
                and function.type == "attribute"
                and _text(function.child_by_field_name("attribute"))
                in ("append", "extend", "write")
            ):
                target = function.child_by_field_name("object")
                value = node.child_by_field_name("arguments")
        if target is None or value is None:
            continue
        while target.type == "subscript":
            target = target.child_by_field_name("value") or target.children[0]
        holds, used = read(value)
        if holds:
            names.add(_text(target))
        for name in used:
            fed.setdefault(name, []).append(_text(target))

    pending = list(names)
    while pending:
        for name in fed.pop(pending.pop(), ()):
            tick()
            if name not in names:
                names.add(name)
                pending.append(name)

    for node in body:
        if node.type == "yield":
            holds, used = read(node)
            if holds or used & names:
                return True
    return False


def _is_use(node: Node, parents: _Parents) -> bool:
    """Whether ``node`` reads a name, not just spells it."""
    parent = parents.get(node.id)
    if parent is not None:
        if parent.type == "attribute" and node == parent.child_by_field_name(
            "attribute"
        ):
            return False
        if parent.type == "keyword_argument" and node == parent.child_by_field_name(
            "name"
        ):
            return False
    return True


def _outermost(function: Node, parents: _Parents) -> Node:
    node = function
    while node.id in parents:
        tick()
        node = parents[node.id]
        if node.type == "function_definition":
            function = node
    return function


def _reads_reason(function: Node, parents: _Parents) -> bool:
    for node in walk(function):
        if node.type == "attribute":
            key = _text(node.child_by_field_name("attribute"))
        else:
            key = _literal(node) if node.type == "string" else ""
        if key not in _REASONS:
            continue
        # Writing a reason into an answer is not reading one.
        parent = parents.get(node.id)
        if parent is not None and parent.type in ("pair", "assignment"):
            written = "key" if parent.type == "pair" else "left"
            if node == parent.child_by_field_name(written):
                continue
        return True
    return False


def _passes_on(
    parsed: ParsedFile,
    parents: _Parents,
    body: list[Node],
    inside: list[Node],
    paths: dict[int, _Path],
    carriers: set[_Path],
    stream: _Path | None,
) -> bool:
    """Whether something that holds the stop reason is used as a value.

    Such as ``yield chunk``, ``handle(chunk)`` or ``chunk.model_dump()``. Where
    it goes from there is unknown, so the reason may well be read.
    """
    looped = {node.id for node in inside}
    logged: dict[int, bool] = {}
    kept: set[str] = set()  # names that outlive the loop body
    for node in body:
        target, value = _binding(node)
        if target is None or target.type != "identifier" or value is None:
            continue
        if paths.get(value.id) in carriers or any(
            parsed.text.find(name, value.start_byte, value.end_byte) >= 0
            for name in (b"get_final_message", b"current_message_snapshot")
        ):
            kept.add(_text(target))

    for node in body:
        function = node.child_by_field_name("function") if node.type == "call" else None
        # Looked up in the file: a copy of a long chain per call is quadratic.
        if function is not None and parsed.text.endswith(
            b".get_final_message", function.start_byte, function.end_byte
        ):
            parent = parents.get(node.id)
            held = parent if parent and parent.type == "await" else node
        elif (
            (node.id in looped and paths.get(node.id) in carriers)
            or (
                node.type == "identifier"
                and _is_use(node, parents)
                and _text(node) in kept
            )
            # The stream itself handed on. Its methods are not a way out.
            or (
                stream is not None
                and _path(node, {}) == stream
                and (node.id not in parents or parents[node.id].type != "attribute")
            )
        ):
            held = node
        else:
            continue
        if _is_passed(held, parents, logged):
            return True
    return False


def _is_passed(node: Node, parents: _Parents, logged: dict[int, bool]) -> bool:
    """Whether the value of ``node`` goes somewhere, rather than being looked at."""
    parent = parents.get(node.id)
    if parent is None:
        return False
    if parent.type == "attribute":
        if node != parent.child_by_field_name("object"):
            return False
        call = parents.get(parent.id)
        if call is None or call.type != "call":
            return False
        # A copy is judged by where it goes, as its own expression.
        return _copied(call) is None and not _lookup(call)[1]
    if parent.type == "subscript":
        return node != parent.child_by_field_name("value")
    target, _ = _binding(parent)
    if target is not None and target.type == "identifier":
        return False  # another name for it, followed separately
    if parent.type in _TESTS or parent.type in ("as_pattern_target", "for_statement"):
        return False
    if parent.type == "conditional_expression":
        return node != parent.named_children[1]

    return not _is_logged(parent, parents, logged)


def _is_logged(node: Node, parents: _Parents, logged: dict[int, bool]) -> bool:
    """Whether ``node`` is part of a call that only logs or looks."""
    # Logging an item is not passing it on. ``logged`` keeps the answers, so
    # that many items in one deep expression do not each climb all of it.
    path: list[int] = []
    outer: Node | None = node
    found = False
    while outer is not None and outer.type not in ("block", "module"):
        tick()
        if outer.id in logged:
            found = logged[outer.id]
            break
        path.append(outer.id)
        if outer.type == "call":
            function = _text(outer.child_by_field_name("function"))
            owner, _, method = function.rpartition(".")
            if function in _INSPECTORS or (
                method in _LOG_METHODS and owner.rpartition(".")[2] in _LOGGERS
            ):
                found = True
                break
        outer = parents.get(outer.id)
    logged.update(dict.fromkeys(path, found))
    return found
