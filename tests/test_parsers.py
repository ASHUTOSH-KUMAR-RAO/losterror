import os
from pathlib import Path

import pytest

from losterror.core.config import Config
from losterror.core.models import (
    Language,
    Location,
    SkippedFile,
    SkipReason,
    SourceFile,
)
from losterror.engine.discovery import discover
from losterror.parsers import ParsedFile, parse_file, walk


def source(tmp_path: Path, content: bytes, name: str = "a.py") -> SourceFile:
    (tmp_path / name).write_bytes(content)
    (file,) = discover(tmp_path / name, Config()).files
    return file


def parse(tmp_path: Path, content: bytes, name: str = "a.py") -> ParsedFile:
    result = parse_file(source(tmp_path, content, name), Config())
    assert isinstance(result, ParsedFile)
    return result


def find(parsed: ParsedFile, text: str) -> Location:
    """The location of the first node whose source is exactly ``text``."""
    for node in walk(parsed.tree.root_node):
        if node.text == text.encode():
            return parsed.location(node)
    raise AssertionError(f"no node for {text!r}")


@pytest.mark.parametrize(
    ("name", "code"),
    [
        ("a.py", "def f() -> int:\n    return 1\n"),
        ("a.ts", "const a = <number>b;\n"),
        ("a.mts", "let a: string = '';\n"),
        ("a.tsx", "const a: A = <div>{b}</div>;\n"),
        ("a.js", "const a = <div>{b}</div>;\n"),
        ("a.cjs", "module.exports = () => 1;\n"),
        ("a.jsx", "export default () => <p/>;\n"),
    ],
)
def test_each_language_parses(tmp_path: Path, name: str, code: str) -> None:
    parsed = parse(tmp_path, code.encode(), name)

    assert not parsed.has_errors
    assert parsed.tree.root_node.text == code.encode()


@pytest.mark.parametrize("newline", ["\n", "\r\n", "\r"], ids=["lf", "crlf", "cr"])
@pytest.mark.parametrize("bom", [b"", b"\xef\xbb\xbf"], ids=["no bom", "bom"])
def test_locations_count_characters(tmp_path: Path, newline: str, bom: bytes) -> None:
    code = newline.join(
        ["x = '😀'; y = 1", "s = 'नमस्ते'; z = 2", "if y:", "\tw = 3", ""]
    )

    parsed = parse(tmp_path, bom + code.encode())

    assert not parsed.has_errors
    assert find(parsed, "x") == Location("a.py", 1, 1, 1, 2)
    assert find(parsed, "y") == Location("a.py", 1, 10, 1, 11)
    assert find(parsed, "'नमस्ते'") == Location("a.py", 2, 5, 2, 13)
    assert find(parsed, "z") == Location("a.py", 2, 15, 2, 16)
    assert find(parsed, "w = 3") == Location("a.py", 4, 2, 4, 7)


def test_multiline_location(tmp_path: Path) -> None:
    parsed = parse(tmp_path, "f(\r\n  'é')\r\n".encode())

    assert find(parsed, "f(\n  'é')") == Location("a.py", 1, 1, 2, 7)


def test_text_longer_than_one_chunk(tmp_path: Path) -> None:
    # Multi-byte characters straddle the boundaries the parser reads in.
    code = ("s = '" + "😀é" * 40_000 + "'\nlast = 1\n").encode()

    parsed = parse(tmp_path, code)

    assert not parsed.has_errors
    assert parsed.tree.root_node.text == code
    assert find(parsed, "last") == Location("a.py", 2, 1, 2, 5)


def test_python_encoding_declaration(tmp_path: Path) -> None:
    parsed = parse(tmp_path, b"# -*- coding: latin-1 -*-\ns = '\xe9'; t = 1\n")

    assert find(parsed, "t") == Location("a.py", 2, 10, 2, 11)


@pytest.mark.parametrize(
    ("content", "name"),
    [
        (b"x = '\xff'\n", "a.py"),
        (b"# coding: no-such-codec\n", "a.py"),
        (b"# coding: hex\n", "a.py"),
        (b"# coding: punycode\n", "a.py"),
        (b"\xef\xbb\xbf# coding: latin-1\n", "a.py"),
        ("x".encode("utf-16"), "a.ts"),
        (b"// coding: latin-1\n'\xe9'", "a.js"),
    ],
)
def test_undecodable_file_is_skipped(tmp_path: Path, content: bytes, name: str) -> None:
    result = parse_file(source(tmp_path, content, name), Config())

    assert result == SkippedFile(name, SkipReason.NOT_DECODABLE)


def test_syntax_errors_give_a_partial_tree(tmp_path: Path) -> None:
    parsed = parse(tmp_path, b"good = 1\ndef (:\n")

    assert parsed.has_errors
    assert find(parsed, "good") == Location("a.py", 1, 1, 1, 5)


def test_empty_file(tmp_path: Path) -> None:
    parsed = parse(tmp_path, b"")

    assert not parsed.has_errors
    assert parsed.location(parsed.tree.root_node) == Location("a.py", 1, 1, 1, 1)


@pytest.mark.parametrize("name", ["a.py", "a.ts"])
def test_deep_nesting(tmp_path: Path, name: str) -> None:
    depth = 5_000
    code = b"x = " + b"[" * depth + b"]" * depth + b"\n"

    parsed = parse(tmp_path, code, name)
    nodes = list(walk(parsed.tree.root_node))

    assert not parsed.has_errors
    assert len(nodes) == parsed.tree.root_node.descendant_count
    assert len(nodes) > depth


def test_walk_stays_inside_the_node_in_source_order(tmp_path: Path) -> None:
    parsed = parse(tmp_path, b"a = 1\nb = 2\n")
    first = parsed.tree.root_node.children[0]

    texts = [node.text for node in walk(first)]

    assert texts == [b"a = 1", b"a = 1", b"a", b"=", b"1"]


def test_timeout(tmp_path: Path) -> None:
    file = source(tmp_path, b"x = f(1)\n" * 20_000)

    result = parse_file(file, Config(parse_timeout_seconds=1e-9))

    assert result == SkippedFile("a.py", SkipReason.TIMED_OUT)


def test_file_that_grew_after_discovery(tmp_path: Path) -> None:
    file = source(tmp_path, b"x = 1\n")

    result = parse_file(file, Config(max_file_size=3))

    assert result == SkippedFile("a.py", SkipReason.TOO_LARGE)


def test_deleted_file(tmp_path: Path) -> None:
    file = source(tmp_path, b"")
    file.absolute_path.unlink()

    result = parse_file(file, Config())

    assert result == SkippedFile("a.py", SkipReason.UNREADABLE)


def test_file_that_cannot_be_opened(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    file = source(tmp_path, b"")

    def fail(*_: object) -> None:
        raise PermissionError

    monkeypatch.setattr(Path, "open", fail)

    assert parse_file(file, Config()) == SkippedFile("a.py", SkipReason.UNREADABLE)


def test_file_swapped_for_a_symlink(tmp_path: Path) -> None:
    file = source(tmp_path, b"")
    file.absolute_path.unlink()
    try:
        os.symlink(tmp_path / "elsewhere.py", file.absolute_path)
    except OSError:
        pytest.skip("this OS account cannot create symlinks")

    result = parse_file(file, Config())

    assert result == SkippedFile("a.py", SkipReason.SYMLINK)


def test_scanned_code_is_never_executed(tmp_path: Path) -> None:
    marker = tmp_path / "executed"
    root = tmp_path / "project"
    root.mkdir()
    python = f"open({str(marker)!r}, 'w').close()\n".encode()
    script = f"require('fs').writeFileSync({str(marker)!r}, '');\n".encode()
    for name in ["setup.py", "conftest.py", "__init__.py"]:
        (root / name).write_bytes(python)
    (root / "index.js").write_bytes(script)

    files = discover(root, Config()).files
    results = [parse_file(file, Config()) for file in files]

    assert len(results) == 4
    assert all(isinstance(result, ParsedFile) for result in results)
    assert not marker.exists()
    assert Language.JAVASCRIPT in {file.language for file in files}
