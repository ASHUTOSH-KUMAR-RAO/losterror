"""Turn a source file into a syntax tree with tree-sitter."""

import io
import stat
import time
import tokenize
from collections.abc import Callable, Iterator
from dataclasses import dataclass

import tree_sitter_python
import tree_sitter_typescript
from tree_sitter import Language as Grammar
from tree_sitter import Node, Parser, Point, Tree

from losterror.core.config import Config
from losterror.core.deadline import tick
from losterror.core.models import (
    Language,
    Location,
    SkippedFile,
    SkipReason,
    SourceFile,
)

_TSX = Grammar(tree_sitter_typescript.language_tsx())
_GRAMMARS = {
    Language.PYTHON: Grammar(tree_sitter_python.language()),
    Language.TYPESCRIPT: Grammar(tree_sitter_typescript.language_typescript()),
    Language.TSX: _TSX,
    Language.JAVASCRIPT: _TSX,
    Language.JSX: _TSX,
}
# Must be at least 4, the longest UTF-8 character.
_CHUNK_BYTES = 4096
# Codecs that decode in quadratic time, so a small file could stall a scan.
_SLOW_CODECS = frozenset({"idna", "punycode"})


@dataclass(frozen=True, slots=True)
class ParsedFile:
    """A syntax tree and the text it was built from.

    ``text`` is what was parsed: UTF-8 without a byte order mark, with every
    newline as ``\\n``. Node byte offsets refer to it, not to the file on disk.
    ``has_errors`` means the file has syntax errors and the tree is partial.
    """

    source: SourceFile
    text: bytes
    tree: Tree
    has_errors: bool

    def location(self, node: Node) -> Location:
        """Where ``node`` is in the file, in lines and character columns."""
        start_line, start_column = self._position(node.start_byte, node.start_point)
        end_line, end_column = self._position(node.end_byte, node.end_point)
        return Location(
            self.source.path, start_line, start_column, end_line, end_column
        )

    def _position(self, offset: int, point: Point) -> tuple[int, int]:
        tick()
        # Decodes the line up to the node on every call, which adds up
        # on minified files. Cache per-line offsets if profiling shows it.
        before = self.text[offset - point.column : offset]
        return point.row + 1, len(before.decode("utf-8", errors="replace")) + 1


def parse_file(
    source: SourceFile,
    config: Config,
    wanted: Callable[[bytes], bool] | None = None,
) -> ParsedFile | SkippedFile | None:
    """Read and parse one file, or say why it was skipped.

    None means ``wanted`` turned the decoded text down, so it was not parsed.

    The parse timeout is best effort. tree-sitter reports progress while it
    reads, not while it assembles the tree at the end, so a hostile file can
    run past the limit before it is rejected. ``max_file_size`` bounds that.
    """

    def skip(reason: SkipReason) -> SkippedFile:
        return SkippedFile(source.path, reason)

    path = source.absolute_path
    try:
        # Checked again here in case the file changed after discovery.
        mode = path.lstat().st_mode
        if stat.S_ISLNK(mode):
            return skip(SkipReason.SYMLINK)
        if not stat.S_ISREG(mode):
            return skip(SkipReason.UNREADABLE)
        with path.open("rb") as file:
            raw = file.read(config.max_file_size + 1)
    except OSError:
        return skip(SkipReason.UNREADABLE)
    if len(raw) > config.max_file_size:
        return skip(SkipReason.TOO_LARGE)

    try:
        text = _normalize(raw, source.language)
    except (SyntaxError, LookupError, UnicodeError):
        return skip(SkipReason.NOT_DECODABLE)
    if wanted and not wanted(text):
        return None

    tree = _parse(text, _GRAMMARS[source.language], config.parse_timeout_seconds)
    if tree is None:
        return skip(SkipReason.TIMED_OUT)
    return ParsedFile(source, text, tree, tree.root_node.has_error)


def walk(node: Node) -> Iterator[Node]:
    """Yield ``node`` and its descendants in source order, without recursion."""
    cursor = node.walk()
    while True:
        tick()
        if cursor.node is not None:
            yield cursor.node
        if cursor.goto_first_child():
            continue
        while not cursor.goto_next_sibling():
            if not cursor.goto_parent():
                return


def _normalize(raw: bytes, language: Language) -> bytes:
    """Decode a file and re-encode it as UTF-8 with ``\\n`` newlines.

    Python files may declare an encoding; everything else must be UTF-8.
    """
    encoding = "utf-8-sig"
    if language is Language.PYTHON:
        encoding, _ = tokenize.detect_encoding(io.BytesIO(raw).readline)
        if encoding in _SLOW_CODECS:
            raise LookupError(encoding)
    text = raw.decode(encoding)
    # tree-sitter does not count a lone "\r" as a line break.
    return text.replace("\r\n", "\n").replace("\r", "\n").encode("utf-8")


def _parse(text: bytes, grammar: Grammar, timeout_seconds: float) -> Tree | None:
    """Parse ``text``, or return None if it took longer than the timeout."""
    start = time.monotonic()
    deadline = start + timeout_seconds

    # Only the callback form of parse() accepts a progress callback.
    def read(offset: int, _point: Point) -> bytes:
        return text[offset : offset + _CHUNK_BYTES]

    def cancel(_offset: int, _has_error: bool) -> bool:
        return time.monotonic() > deadline

    parser = Parser(grammar)
    try:
        tree = parser.parse(read, progress_callback=cancel)
    except ValueError:  # how py-tree-sitter reports a cancelled parse
        return None
    now = time.monotonic()
    if now > deadline:
        return None
    # A tree parsed through a callback calls it again for every Node.text, which
    # is over ten times slower than slicing bytes. Parsing the bytes with the
    # first tree as the old one reuses it and usually costs next to nothing. Some
    # of it can be parsed again, though, and this form has no time limit. So not
    # for a partial tree, and not for one that was slow to build.
    if tree.root_node.has_error or now - start > timeout_seconds / 2:
        return tree
    return parser.parse(text, tree)
