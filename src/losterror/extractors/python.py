"""Facts about Python code: how FastAPI streams handle OpenAI/Anthropic errors.

Everything is resolved inside one file. Whatever cannot be resolved produces no
fact.
"""

import re
from collections.abc import Iterator

from tree_sitter import Node

from losterror.core.deadline import tick
from losterror.core.models import StreamHandler
from losterror.parsers import ParsedFile, walk

_RESPONSES = frozenset(
    {
        "fastapi.responses.StreamingResponse",
        "starlette.responses.StreamingResponse",
        "sse_starlette.EventSourceResponse",
        "sse_starlette.sse.EventSourceResponse",
    }
)
_CLIENTS = frozenset(
    f"{sdk}.{prefix}{name}"
    for sdk, name in (("openai", "OpenAI"), ("anthropic", "Anthropic"))
    for prefix in ("", "Async")
) | {"openai.AzureOpenAI", "openai.AsyncAzureOpenAI"}
_SDK_METHODS = frozenset(
    {
        "chat.completions.create",
        "chat.completions.parse",
        "chat.completions.stream",
        "beta.chat.completions.parse",
        "beta.chat.completions.stream",
        "completions.create",
        "responses.create",
        "responses.parse",
        "responses.stream",
        "messages.create",
        "messages.stream",
        "beta.messages.create",
        "beta.messages.stream",
    }
)
_LOG_METHODS = frozenset(
    {"debug", "info", "warning", "warn", "error", "exception", "critical", "log"}
)
_LOGGERS = frozenset({"logging", "logger", "log", "_logger", "_log", "LOGGER"})
_END_MARKER = re.compile(rb"\[DONE\]|\b(done|end|stop|complete)\b", re.IGNORECASE)
_BAD_NEWS = re.compile(rb"error|fail", re.IGNORECASE)
_SCOPES = ("function_definition", "class_definition", "lambda")


def might_have_handlers(text: bytes) -> bool:
    """Whether ``text`` spells all that an LE001 handler is made of."""
    # A generator, a streaming response around it and an SDK.
    return (
        b"yield" in text
        and (b"StreamingResponse" in text or b"EventSourceResponse" in text)
        and (b"openai" in text or b"anthropic" in text)
    )


def extract_stream_handlers(parsed: ParsedFile) -> list[StreamHandler]:
    """The LLM error handlers of every client stream in ``parsed``."""
    nodes = list(walk(parsed.tree.root_node))
    names = _imports(nodes)
    clients = _clients(nodes, names)
    handlers: list[StreamHandler] = []
    for function in _streams(nodes, names):
        body = list(_own(function))
        results = _results(body, names, clients)
        for node in body:
            if node.type == "try_statement":
                handlers += _handlers(parsed, node, names, clients, results)
    return handlers


def _text(node: Node | None) -> str:
    tick()  # nearly every step of a loop over names reads one
    return "" if node is None or node.text is None else node.text.decode()


def _own(node: Node) -> Iterator[Node]:
    """Descendants of ``node`` in its own scope: no nested function or class."""
    pending = list(reversed(node.named_children))
    while pending:
        tick()
        child = pending.pop()
        yield child
        if child.type not in _SCOPES:
            pending += reversed(child.named_children)


def _imports(nodes: list[Node]) -> dict[str, str]:
    """Local name to the dotted name it was imported as."""
    names: dict[str, str] = {}
    for node in nodes:
        if node.type not in ("import_statement", "import_from_statement"):
            continue
        module = _text(node.child_by_field_name("module_name"))
        for item in node.children_by_field_name("name"):
            alias = item.child_by_field_name("alias")
            name = _text(item.child_by_field_name("name") if alias else item)
            if module:
                names[_text(alias) or name] = f"{module}.{name}"
            elif alias:
                names[_text(alias)] = name
            else:
                first = name.split(".")[0]
                names[first] = first
    return names


def _resolve(node: Node | None, names: dict[str, str]) -> str:
    first, dot, rest = _text(node).partition(".")
    return names.get(first, first) + dot + rest


def _call_name(node: Node | None, names: dict[str, str]) -> str:
    """The resolved name of what ``node`` calls, "" if it is not a call."""
    if node is not None and node.type == "await":
        node = node.named_children[0]
    if node is None or node.type != "call":
        return ""
    return _resolve(node.child_by_field_name("function"), names)


def _clients(nodes: list[Node], names: dict[str, str]) -> set[str]:
    """Names that only ever hold an OpenAI or Anthropic client."""
    clients = {"openai", "anthropic"} & set(names.values())
    others: set[str] = set()
    for node in nodes:
        if node.type == "assignment":
            target = _text(node.child_by_field_name("left"))
            value = node.child_by_field_name("right")
            if _call_name(value, names) in _CLIENTS:
                clients.add(target)
            elif value is not None and value.type != "none":
                others.add(target)
        elif node.type in ("typed_parameter", "typed_default_parameter") and (
            _resolve(node.child_by_field_name("type"), names) in _CLIENTS
        ):
            name = node.child_by_field_name("name") or node.named_children[0]
            clients.add(_text(name))
    return clients - others


def _is_sdk_call(node: Node, names: dict[str, str], clients: set[str]) -> bool:
    called = _call_name(node, names)
    return any(
        called.startswith(f"{client}.") and called[len(client) + 1 :] in _SDK_METHODS
        for client in clients
    )


def _results(body: list[Node], names: dict[str, str], clients: set[str]) -> set[str]:
    """Names bound to what an SDK call returned: the stream to iterate over."""
    results = set()
    for node in body:
        if node.type == "assignment":
            value = node.child_by_field_name("right")
            if value is not None and value.type == "await":
                value = value.named_children[0]
            if value is not None and _is_sdk_call(value, names, clients):
                results.add(_text(node.child_by_field_name("left")))
        elif node.type == "as_pattern" and _is_sdk_call(
            node.named_children[0], names, clients
        ):
            results.add(_text(node.child_by_field_name("alias")))
    return results


def _streams(nodes: list[Node], names: dict[str, str]) -> list[Node]:
    """Generators of this file that are handed to a streaming response."""
    functions: dict[str, list[Node]] = {}
    for node in nodes:
        if node.type == "function_definition":
            name = _text(node.child_by_field_name("name"))
            functions.setdefault(name, []).append(node)

    found: dict[int, Node] = {}
    for node in nodes:
        if node.type != "call" or _call_name(node, names) not in _RESPONSES:
            continue
        content = _content(node)
        if content is not None and content.type == "identifier":
            content = _assigned(node, _text(content))
        if content is None or content.type != "call":
            continue
        called = _text(content.child_by_field_name("function"))
        # An ambiguous name could be any of its definitions, so none is used.
        matches = functions.get(called.removeprefix("self."), [])
        if len(matches) == 1 and any(n.type == "yield" for n in _own(matches[0])):
            found[matches[0].id] = matches[0]
    return list(found.values())


def _content(response: Node) -> Node | None:
    arguments = response.child_by_field_name("arguments")
    for index, argument in enumerate(arguments.named_children if arguments else []):
        if argument.type == "keyword_argument":
            if _text(argument.child_by_field_name("name")) == "content":
                return argument.child_by_field_name("value")
        elif index == 0:
            return argument
    return None


def _assigned(node: Node, name: str) -> Node | None:
    """The value assigned to ``name`` in the function around ``node``."""
    scope = node
    while scope.parent is not None and scope.type != "function_definition":
        tick()
        scope = scope.parent
    values = [
        child.child_by_field_name("right")
        for child in _own(scope)
        if child.type == "assignment"
        and _text(child.child_by_field_name("left")) == name
    ]
    return values[0] if len(values) == 1 else None


def _handlers(
    parsed: ParsedFile,
    statement: Node,
    names: dict[str, str],
    clients: set[str],
    results: set[str],
) -> Iterator[StreamHandler]:
    body = statement.child_by_field_name("body")
    if body is None:
        return
    guarded = list(_unguarded(body))
    calls_sdk = any(
        _is_sdk_call(node, names, clients)
        or (
            node.type == "for_statement"
            and _text(node.child_by_field_name("right")).split(".")[0] in results
        )
        for node in guarded
    )
    streams = any(node.type == "yield" for node in _own(body))
    sdk_caught_earlier = False
    for clause in statement.named_children:
        if clause.type != "except_clause":
            continue
        caught = _caught(clause, names)
        is_sdk = any(name.startswith(("openai.", "anthropic.")) for name in caught)
        broad = not caught or bool({"Exception", "BaseException"} & set(caught))
        if is_sdk or (broad and calls_sdk and not sdk_caught_earlier):
            block = _code(clause)[-1]
            returns = any(n.type == "return_statement" for n in block.named_children)
            yield StreamHandler(
                parsed.location(clause),
                only_logs=all(_is_quiet(c, names) for c in block.named_children),
                guards_output=streams or returns,
                may_tell_later=_told_later(statement, returns),
            )
        sdk_caught_earlier = sdk_caught_earlier or is_sdk


def _unguarded(node: Node) -> Iterator[Node]:
    """Nodes whose errors reach the handlers around ``node``."""
    for child in node.named_children:
        tick()
        yield child
        if child.type in _SCOPES:
            continue
        handled = child.type == "try_statement" and any(
            clause.type == "except_clause" for clause in child.named_children
        )
        if not handled:
            yield from _unguarded(child)


def _code(node: Node) -> list[Node]:
    """The named children of ``node`` without the comments."""
    return [child for child in node.named_children if child.type != "comment"]


def _caught(clause: Node, names: dict[str, str]) -> list[str]:
    """The exception names of an ``except`` clause, empty for a bare one."""
    values = _code(clause)[:-1]
    if values and values[0].type == "as_pattern":
        values = values[0].named_children[:1]
    if values and values[0].type == "tuple":
        values = values[0].named_children
    return [_resolve(value, names) for value in values]


def _is_quiet(statement: Node, names: dict[str, str]) -> bool:
    """Whether a statement of a handler only logs or ignores."""
    if statement.type in (
        "pass_statement",
        "continue_statement",
        "break_statement",
        "comment",
    ):
        return True
    if statement.type == "return_statement":
        return not statement.named_children
    if statement.type != "expression_statement":
        return False
    value = statement.named_children[0]
    if value.type in ("string", "ellipsis"):
        return True
    called = _call_name(value, names)
    target, _, method = called.rpartition(".")
    return called in ("print", "traceback.print_exc") or (
        method in _LOG_METHODS and target.rpartition(".")[2] in _LOGGERS
    )


def _told_later(statement: Node, returns: bool) -> bool:
    """Whether code run after the handler might still tell the client."""
    later = [c for c in statement.named_children if c.type == "finally_clause"]
    node = statement
    while node.parent is not None and node.type != "function_definition":
        tick()
        parent = node.parent
        if not returns:
            sibling = node.next_named_sibling
            if parent.type == "block":
                while sibling is not None:
                    tick()
                    later.append(sibling)
                    sibling = sibling.next_named_sibling
            if parent.type in ("for_statement", "while_statement"):
                later += [c for c in parent.named_children if c != node]
                later += [c for c in node.named_children if c != statement]
        if parent.type == "try_statement":
            later += [
                c
                for c in parent.named_children
                if c.type == "finally_clause"
                or (not returns and c.type == "else_clause" and node.type == "block")
            ]
        node = parent
    return any(_might_tell(n) for part in later for n in (part, *_own(part)))


def _might_tell(node: Node) -> bool:
    """A raise, or a yield of anything but a plain end-of-stream marker."""
    if node.type == "raise_statement":
        return True
    if node.type != "yield":
        return False
    text = node.text or b""
    plain = all(
        n.type not in ("identifier", "interpolation") or _text(n) in ("json", "dumps")
        for n in walk(node)
    )
    return not (plain and _END_MARKER.search(text) and not _BAD_NEWS.search(text))
