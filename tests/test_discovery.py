import os
import subprocess
import sys
from pathlib import Path

import pytest

from losterror.core.config import Config
from losterror.core.models import Language, SkippedFile, SkipReason
from losterror.engine.discovery import discover


def make(root: Path, files: dict[str, str]) -> Path:
    for name, text in files.items():
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    return root


def paths(root: Path, config: Config | None = None) -> list[str]:
    return [file.path for file in discover(root, config or Config()).files]


def symlink(target: Path, link: Path) -> None:
    try:
        os.symlink(target, link, target_is_directory=target.is_dir())
    except OSError:
        pytest.skip("this OS account cannot create symlinks")


@pytest.mark.parametrize(
    ("name", "language"),
    [
        ("a.py", Language.PYTHON),
        ("a.ts", Language.TYPESCRIPT),
        ("a.mts", Language.TYPESCRIPT),
        ("a.cts", Language.TYPESCRIPT),
        ("a.tsx", Language.TSX),
        ("a.js", Language.JAVASCRIPT),
        ("a.mjs", Language.JAVASCRIPT),
        ("a.cjs", Language.JAVASCRIPT),
        ("a.jsx", Language.JSX),
        ("A.PY", Language.PYTHON),
    ],
)
def test_extension_maps_to_language(
    tmp_path: Path, name: str, language: Language
) -> None:
    make(tmp_path, {name: ""})

    (file,) = discover(tmp_path, Config()).files

    assert (file.path, file.language) == (name, language)
    assert file.absolute_path == tmp_path / name


def test_other_files_and_declarations_are_left_out(tmp_path: Path) -> None:
    make(tmp_path, dict.fromkeys(["a.d.ts", "a.d.mts", "a.d.cts", "a.md", "py"], ""))

    result = discover(tmp_path, Config())

    assert (result.files, result.skipped) == ((), ())


def test_order_is_by_posix_path(tmp_path: Path) -> None:
    names = ["b.py", "a/z.py", "a.py", "C.py", "a/b/c.py", "a-b.py"]
    make(tmp_path, dict.fromkeys(names, ""))

    assert paths(tmp_path) == sorted(names)


def test_always_ignored_directories(tmp_path: Path) -> None:
    ignored = [
        ".git",
        "node_modules",
        ".venv",
        "venv",
        "__pycache__",
        "dist",
        "build",
        ".next",
    ]
    make(tmp_path, {f"sub/{name}/a.py": "" for name in ignored})
    make(tmp_path, {".gitignore": "!node_modules/\n", "sub/build.py": ""})

    assert paths(tmp_path) == ["sub/build.py"]


def test_nested_gitignore_and_negation(tmp_path: Path) -> None:
    make(
        tmp_path,
        {
            ".gitignore": "*.py\n!keep.py\nlogs/\n/top.ts\n",
            "drop.py": "",
            "keep.py": "",
            "top.ts": "",
            "logs/a.ts": "",
            "sub/.gitignore": "!special.py\nkeep.py\n",
            "sub/special.py": "",
            "sub/keep.py": "",
            "sub/top.ts": "",
            "sub/deeper/special.py": "",
            "other/special.py": "",
        },
    )

    assert paths(tmp_path) == [
        "keep.py",
        "sub/deeper/special.py",
        "sub/special.py",
        "sub/top.ts",
    ]


def test_negation_cannot_revive_a_pruned_directory(tmp_path: Path) -> None:
    make(tmp_path, {".gitignore": "out/\n!out/a.py\n", "out/a.py": ""})

    assert paths(tmp_path) == []


def test_allow_list_gitignore(tmp_path: Path) -> None:
    make(tmp_path, {".gitignore": "*\n!*/\n!*.py\n", "a/b.py": "", "a/c.ts": ""})

    assert paths(tmp_path) == ["a/b.py"]


@pytest.mark.parametrize(
    ("ignore", "expected"),
    [
        ("*\n!*/\n!*.py", ["a/a/b.py", "a/b.py", "b.py"]),
        ("a\n!a/", ["a/a/b.py", "a/b.py", "b.py"]),
        ("/**\n!*/\n!b.py", ["a/a/b.py", "a/b.py", "b.py"]),
        ("**/*\n!*/\n!b.py", ["a/a/b.py", "a/b.py", "b.py"]),
        ("a/*\n!a/a/", ["a/a/b.py", "b.py"]),
        ("a/**", ["b.py"]),
        ("**/a/b.py", ["b.py"]),
        ("/a/*.py", ["a/a/b.py", "b.py"]),
    ],
)
def test_patterns_match_as_git_does(
    tmp_path: Path, ignore: str, expected: list[str]
) -> None:
    make(tmp_path, {".gitignore": ignore, "b.py": "", "a/b.py": "", "a/a/b.py": ""})

    assert paths(tmp_path) == expected


def test_bad_gitignore_lines_are_ignored(tmp_path: Path) -> None:
    make(tmp_path, {".gitignore": "!\n[z-a]\n\\\n\r\nx.py\r\n", "x.py": "", "y.py": ""})

    assert paths(tmp_path) == ["y.py"]


@pytest.mark.parametrize(
    "pattern", ["[[:alpha:]].py", "[![:digit:]].py", "[a[:punct:]].py"]
)
def test_posix_class_lines_are_dropped_quietly(tmp_path: Path, pattern: str) -> None:
    # Warnings are errors under pytest, so this also checks that none is raised.
    make(tmp_path, {".gitignore": f"{pattern}\nb.py\n", "a.py": "", "b.py": ""})

    assert paths(tmp_path) == ["a.py"]


def test_config_exclude_applies_on_top_of_gitignore(tmp_path: Path) -> None:
    make(
        tmp_path,
        {".gitignore": "a.py\n", "a.py": "", "gen/b.py": "", "c.py": "", "d.py": ""},
    )

    assert paths(tmp_path, Config(exclude=("gen/", "c.py", "!a.py"))) == ["d.py"]


def test_oversized_file_is_recorded(tmp_path: Path) -> None:
    make(tmp_path, {"big.py": "x" * 11, "ok.py": "x" * 10})

    result = discover(tmp_path, Config(max_file_size=10))

    assert [file.path for file in result.files] == ["ok.py"]
    assert result.skipped == (SkippedFile("big.py", SkipReason.TOO_LARGE),)


def test_oversized_gitignore_is_recorded(tmp_path: Path) -> None:
    make(tmp_path, {".gitignore": "a.py\n" * 3, "a.py": ""})

    result = discover(tmp_path, Config(max_file_size=4))

    assert [file.path for file in result.files] == ["a.py"]
    assert result.skipped == (SkippedFile(".gitignore", SkipReason.TOO_LARGE),)


def test_symlinks_are_recorded_and_not_followed(tmp_path: Path) -> None:
    root = make(tmp_path / "root", {"real.py": "", ".gitignore": "hidden*\n"})
    outside = make(tmp_path / "outside", {"secret.py": ""})
    symlink(outside / "secret.py", root / "file.py")
    symlink(outside, root / "dir")
    symlink(root, root / "loop")
    symlink(outside, root / "node_modules")
    symlink(outside, root / "hidden")

    result = discover(root, Config())

    assert [file.path for file in result.files] == ["real.py"]
    assert result.skipped == tuple(
        SkippedFile(name, SkipReason.SYMLINK) for name in ["dir", "file.py", "loop"]
    )


@pytest.mark.skipif(sys.platform != "win32", reason="junctions exist only on Windows")
def test_junctions_are_not_followed(tmp_path: Path) -> None:
    root = make(tmp_path / "root", {"real.py": ""})
    make(tmp_path / "outside", {"secret.py": ""})
    for name, target in [("out", tmp_path / "outside"), ("loop", root)]:
        subprocess.run(  # noqa: S603 - fixed command, paths from tmp_path
            ["cmd", "/c", "mklink", "/J", str(root / name), str(target)],  # noqa: S607
            check=True,
            capture_output=True,
        )

    result = discover(root, Config())

    assert [file.path for file in result.files] == ["real.py"]
    assert result.skipped == (
        SkippedFile("loop", SkipReason.SYMLINK),
        SkippedFile("out", SkipReason.SYMLINK),
    )


@pytest.mark.skipif(
    not hasattr(os, "geteuid") or os.geteuid() == 0,
    reason="needs POSIX permissions and a non-root user",
)
def test_unreadable_directory_and_gitignore_are_recorded(tmp_path: Path) -> None:
    make(tmp_path, {"locked/a.py": "", ".gitignore": "b.py", "b.py": ""})
    (tmp_path / "locked").chmod(0)
    (tmp_path / ".gitignore").chmod(0)
    try:
        result = discover(tmp_path, Config())
    finally:
        (tmp_path / "locked").chmod(0o700)

    assert [file.path for file in result.files] == ["b.py"]
    assert result.skipped == (
        SkippedFile(".gitignore", SkipReason.UNREADABLE),
        SkippedFile("locked", SkipReason.UNREADABLE),
    )


def test_listing_failure_is_recorded(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def fail(path: Path) -> None:
        raise PermissionError(path)

    monkeypatch.setattr(os, "scandir", fail)

    result = discover(tmp_path, Config())

    assert result.skipped == (SkippedFile(".", SkipReason.UNREADABLE),)


@pytest.mark.skipif(not hasattr(os, "mkfifo"), reason="no named pipes on this OS")
def test_named_pipe_is_not_opened(tmp_path: Path) -> None:
    subprocess.run(["mkfifo", str(tmp_path / "pipe.py")], check=True)  # noqa: S603, S607

    result = discover(tmp_path, Config())

    assert result.skipped == (SkippedFile("pipe.py", SkipReason.UNREADABLE),)


def test_single_file_root(tmp_path: Path) -> None:
    make(tmp_path, {".gitignore": "a.py\n", "a.py": "", "note.txt": ""})

    assert paths(tmp_path / "a.py") == ["a.py"]
    assert paths(tmp_path / "note.txt") == []


def test_single_file_symlink_root(tmp_path: Path) -> None:
    make(tmp_path, {"a.py": ""})
    symlink(tmp_path / "a.py", tmp_path / "link.py")

    result = discover(tmp_path / "link.py", Config())

    assert result.skipped == (SkippedFile("link.py", SkipReason.SYMLINK),)


def test_missing_root(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError):
        discover(tmp_path / "nope", Config())
