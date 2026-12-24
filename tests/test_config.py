import os
from pathlib import Path

import pytest

from losterror.core.config import Config, ConfigError, load_config


def write(root: Path, name: str, text: str) -> None:
    (root / name).write_text(text, encoding="utf-8")


def test_defaults_without_config(tmp_path: Path) -> None:
    write(tmp_path, "pyproject.toml", '[project]\nname = "x"\n')

    assert load_config(tmp_path) == Config((), 1024 * 1024, 5)


def test_losterror_toml(tmp_path: Path) -> None:
    write(
        tmp_path,
        "losterror.toml",
        'exclude = ["gen/"]\nmax_file_size = 10\nparse_timeout_seconds = 0.5\n',
    )

    assert load_config(tmp_path) == Config(("gen/",), 10, 0.5)


def test_pyproject_table(tmp_path: Path) -> None:
    write(tmp_path, "pyproject.toml", "[tool.losterror]\nmax_file_size = 7\n")

    assert load_config(tmp_path).max_file_size == 7


def test_losterror_toml_wins(tmp_path: Path) -> None:
    write(tmp_path, "losterror.toml", "max_file_size = 1\n")
    write(tmp_path, "pyproject.toml", "[tool.losterror]\nmax_file_size = 2\n")

    assert load_config(tmp_path).max_file_size == 1


def test_single_file_root_reads_config_beside_it(tmp_path: Path) -> None:
    write(tmp_path, "losterror.toml", "max_file_size = 3\n")
    write(tmp_path, "app.py", "")

    assert load_config(tmp_path / "app.py").max_file_size == 3


@pytest.mark.parametrize(
    ("text", "key"),
    [
        ("nope = 1", "nope"),
        ('exclude = "a"', "exclude"),
        ("exclude = [1]", "exclude"),
        ('exclude = ["!"]', "exclude"),
        ('exclude = ["[z-a]"]', "exclude"),
        ('exclude = ["[[:alpha:]].py"]', "exclude"),
        ('exclude = ["ok", "!a/x[![:digit:][:space:]]"]', "exclude"),
        ('max_file_size = "1"', "max_file_size"),
        ("max_file_size = 1.5", "max_file_size"),
        ("max_file_size = true", "max_file_size"),
        ("max_file_size = 0", "max_file_size"),
        ('parse_timeout_seconds = "5"', "parse_timeout_seconds"),
        ("parse_timeout_seconds = false", "parse_timeout_seconds"),
        ("parse_timeout_seconds = -1", "parse_timeout_seconds"),
        ("parse_timeout_seconds = inf", "parse_timeout_seconds"),
        ("parse_timeout_seconds = nan", "parse_timeout_seconds"),
        ("parse_timeout_seconds = 1" + "0" * 400, "parse_timeout_seconds"),
        ("max_file_size = 1" + "0" * 30, "max_file_size"),
    ],
)
def test_bad_value_names_file_and_key(tmp_path: Path, text: str, key: str) -> None:
    write(tmp_path, "losterror.toml", text)

    with pytest.raises(ConfigError, match=rf"^losterror\.toml: .*'{key}'"):
        load_config(tmp_path)


def test_bad_pyproject_key_is_fully_named(tmp_path: Path) -> None:
    write(tmp_path, "pyproject.toml", "[tool.losterror]\nnope = 1\n")

    with pytest.raises(
        ConfigError, match=r"pyproject\.toml: .*'tool\.losterror\.nope'"
    ):
        load_config(tmp_path)


def test_pyproject_entry_must_be_a_table(tmp_path: Path) -> None:
    write(tmp_path, "pyproject.toml", "[tool]\nlosterror = 1\n")

    with pytest.raises(ConfigError, match=r"tool\.losterror must be a table"):
        load_config(tmp_path)


@pytest.mark.parametrize(
    "content",
    [b"= nonsense", b"\xff\xfe", b"a = " + b"[" * 100_000, b"#" * (1024 * 1024 + 1)],
    ids=["syntax", "encoding", "deeply nested", "oversized"],
)
def test_unusable_file(tmp_path: Path, content: bytes) -> None:
    (tmp_path / "losterror.toml").write_bytes(content)

    with pytest.raises(ConfigError, match=r"^losterror\.toml: "):
        load_config(tmp_path)


def test_config_that_is_a_directory(tmp_path: Path) -> None:
    (tmp_path / "losterror.toml").mkdir()

    with pytest.raises(ConfigError, match="not a regular file"):
        load_config(tmp_path)


def test_symlink_outside_root_is_not_read(tmp_path: Path) -> None:
    root = tmp_path / "root"
    root.mkdir()
    write(tmp_path, "secret.toml", "max_file_size = 1\n")
    try:
        os.symlink(tmp_path / "secret.toml", root / "losterror.toml")
    except OSError:
        pytest.skip("this OS account cannot create symlinks")

    with pytest.raises(ConfigError, match="outside the scan root"):
        load_config(root)
