"""The documentation shows what the scanner really does."""

import json
import re
from pathlib import Path

import pytest
from typer.testing import CliRunner, Result

from losterror.cli.main import app as cli
from losterror.core.config import load_config
from losterror.core.models import RULES

ROOT = Path(__file__).parent.parent
DOCS = ROOT / "docs"


def read(name: str) -> str:
    return (DOCS / name).read_text(encoding="utf-8")


def blocks(text: str, language: str) -> list[str]:
    found = re.findall(r"^```(\w*)\n(.*?)^```$", text, re.S | re.M)
    return [body for name, body in found if name == language]


def section(text: str, title: str) -> str:
    return re.split(r"^## ", text.split(f"## {title}\n")[1], flags=re.M)[0]


def scan(directory: Path, source: str, *options: str) -> Result:
    (directory / "app.py").write_text(source, encoding="utf-8")
    return CliRunner().invoke(
        cli, ["scan", *options, str(directory)], env={"COLUMNS": "100"}
    )


def lines(text: str) -> list[str]:
    return [line.rstrip() for line in text.rstrip().splitlines()]


def rules_in(directory: Path, source: str) -> set[str]:
    out = scan(directory, source, "--format", "json").output
    return {finding["rule"] for finding in json.loads(out)["findings"]}


@pytest.mark.parametrize("rule", RULES)
def test_rule_examples(rule: str, tmp_path: Path) -> None:
    page = read(f"rules/{rule}.md")
    bad = blocks(section(page, "Reported"), "python")
    fixed = blocks(section(page, "Fix"), "python")
    comment = blocks(section(page, "Ignore it"), "python")[0].strip()

    assert bad
    assert fixed
    for source in bad:
        assert rules_in(tmp_path, source) == {rule}
        ignored = re.sub(
            rf"^( *)(.*# {rule})$", rf"\1{comment}\n\1\2", source, flags=re.M
        )
        assert ignored != source
        assert rules_in(tmp_path, ignored) == set()
    for source in fixed:
        assert rules_in(tmp_path, source) == set()


def test_quick_start(tmp_path: Path) -> None:
    page = read("quick-start.md")
    source, fix = blocks(page, "python")
    shown, clean = blocks(page, "")

    found = scan(tmp_path, source)
    assert found.exit_code == 1
    assert lines(found.output) == lines(shown)

    fixed = scan(tmp_path, source + fix)
    assert fixed.exit_code == 0
    assert lines(fixed.output) == lines(clean)


def test_json_example(tmp_path: Path) -> None:
    source = blocks(read("quick-start.md"), "python")[0]
    shown = json.loads(blocks(read("json-output.md"), "json")[0])

    real = json.loads(scan(tmp_path, source, "--format", "json").output)

    assert real == shown


def test_messages_shown(tmp_path: Path) -> None:
    source = blocks(read("quick-start.md"), "python")[0]
    unknown = source.replace(
        "    for chunk", "    # losterror: ignore[LE009]\n    for chunk"
    )
    assert "warning: app.py:12: unknown rule 'LE009'" in scan(tmp_path, unknown).output
    assert "warning: app.py:12: unknown rule 'LE009' in ignore comment" in read(
        "ignoring.md"
    )

    (tmp_path / "losterror.toml").write_text("nope = 1\n", encoding="utf-8")
    failed = scan(tmp_path, source)
    assert failed.exit_code == 2
    assert failed.output.strip() in read("configuration.md")


def test_configuration_example(tmp_path: Path) -> None:
    example = blocks(read("configuration.md"), "toml")[0]
    (tmp_path / "losterror.toml").write_text(example, encoding="utf-8")

    config = load_config(tmp_path)

    assert config.disable == ("LE001",)
    assert config.max_file_size == 2 * 1024 * 1024


def test_version_shown() -> None:
    shown = CliRunner().invoke(cli, ["--version"]).output
    assert shown in read("install.md")


def test_one_workflow_everywhere() -> None:
    readme = (ROOT / "README.md").read_text(encoding="utf-8")

    assert blocks(read("github-action.md"), "yaml") == blocks(readme, "yaml")
