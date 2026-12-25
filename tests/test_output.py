import io
import json
import re
from pathlib import Path

import pytest
from rich.console import Console
from typer.testing import CliRunner

from losterror.cli import main
from losterror.cli.main import app
from losterror.core.models import RULES, ScanResult, SkippedFile, SkipReason
from losterror.engine.scan import scan
from losterror.reporters import text as text_reporter

runner = CliRunner()

KEY = "sk-proj-" + "Ab3dEf6hIj9lMn2pQr5tUv8x"
LOOP = "    for chunk in client.chat.completions.create(model='m', stream=True):"
YIELD = "        yield chunk.choices[0].delta.content"


def app_file(root: Path, *before: str, loop: str = LOOP, after: str = "") -> Path:
    path = root / "app.py"
    lines = ["def generate():", *before, loop, YIELD, after]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path


@pytest.mark.parametrize(
    ("before", "trailing"),
    [
        ("", "  # losterror: ignore"),
        ("", "  # losterror: ignore[LE003]"),
        ("", "  # losterror:ignore[LE001, LE003] - on purpose"),
        ("", "  # noqa  # losterror: ignore"),
        ("    # losterror: ignore", ""),
        ("    # losterror: ignore[LE003]", ""),
    ],
)
def test_ignore_comment(tmp_path: Path, before: str, trailing: str) -> None:
    app_file(tmp_path, before, loop=LOOP + trailing)

    result = scan(tmp_path)

    assert (result.findings, result.ignored) == ((), 1)


@pytest.mark.parametrize(
    "before",
    [
        "    # losterror: ignore[LE001]",
        "    # losterror: ignore[LE999]",
        "    # losterror: ignore[]",
        "    # losterror: ignore[LE003",
        "    # losterror: ignore [LE001]",
        "    # losterror: ignore-file",
        "    # losterror: ignored",
        "    x = '# losterror: ignore'",
        "    # losterror: ignore\n",  # two lines above
    ],
)
def test_what_does_not_ignore(tmp_path: Path, before: str) -> None:
    app_file(tmp_path, before)

    result = scan(tmp_path)

    assert (len(result.findings), result.ignored) == (1, 0)


def test_a_very_long_ignore_comment_does_not_stall(tmp_path: Path) -> None:
    app_file(tmp_path, "    " + "# losterror: ignore[" * 40_000)

    assert len(scan(tmp_path).findings) == 1


def test_disable(tmp_path: Path) -> None:
    app_file(tmp_path)
    (tmp_path / "losterror.toml").write_text('disable = ["LE003"]\n')

    result = scan(tmp_path)

    assert (result.findings, result.ignored) == ((), 0)


@pytest.mark.parametrize("value", ['["LE999"]', '["le003"]', '"LE003"', "[1]"])
def test_bad_disable_is_an_error(tmp_path: Path, value: str) -> None:
    (tmp_path / "losterror.toml").write_text(f"disable = {value}\n")

    result = runner.invoke(app, ["scan", str(tmp_path), "--format", "json"])

    assert result.exit_code == 2
    assert result.stdout == ""
    assert "disable" in result.stderr


def test_json(tmp_path: Path) -> None:
    app_file(tmp_path)
    (tmp_path / "bad.py").write_text("def (:\n")

    result = runner.invoke(app, ["scan", str(tmp_path), "--format", "json"])

    assert result.exit_code == 1
    document = json.loads(result.stdout)
    assert document["schema_version"] == 1
    assert document["summary"] == {
        "findings": 1,
        "ignored": 0,
        "scanned_files": 1,
        "skipped_files": 1,
    }
    assert document["skipped"] == [{"path": "bad.py", "reason": "syntax error"}]
    (finding,) = document["findings"]
    assert finding["rule"] == "LE003"
    assert (finding["path"], finding["start_line"]) == ("app.py", 2)
    assert finding["fix"] == RULES["LE003"]
    assert finding["snippet"]["start_line"] == 1
    assert finding["snippet"]["lines"][1] == LOOP

    # Every key is documented.
    doc = Path(__file__).parent.parent / "docs" / "json-output.md"
    described = set(re.findall(r"`(\w+)`", doc.read_text(encoding="utf-8")))
    keys = set(document) | set(finding) | set(finding["snippet"])
    keys |= set(document["summary"]) | set(document["skipped"][0])
    assert keys <= described


@pytest.mark.parametrize("form", ["text", "json"])
def test_secrets_and_controls_in_snippets(tmp_path: Path, form: str) -> None:
    app_file(
        tmp_path,
        f'    client = OpenAI(api_key="{KEY}")  # \x1b[2J‮',
        loop=LOOP + '  # password="hunter2"',
        after='    token = """\nhunter3\n"""',
    )

    result = runner.invoke(app, ["scan", str(tmp_path), "--format", form])

    assert result.exit_code == 1
    for leaked in (KEY, "Ab3dEf", "hunter2", "hunter3", "\x1b", "‮"):
        assert leaked not in result.stdout
    assert "****" in result.stdout
    assert "x1b[2J" in result.stdout


@pytest.mark.parametrize("form", ["text", "json"])
def test_secrets_in_a_path_and_in_errors(
    tmp_path: Path, form: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    (tmp_path / f"{KEY}.py").write_text("def (:\n")

    result = runner.invoke(app, ["scan", str(tmp_path), "--format", form])
    assert KEY not in result.output

    (tmp_path / "losterror.toml").write_text(f'disable = ["{KEY}"]\n')
    result = runner.invoke(app, ["scan", str(tmp_path), "--format", form])
    assert result.exit_code == 2
    assert KEY not in result.output

    def crash(root: Path) -> None:
        raise RuntimeError(f"bad line: {KEY}")

    monkeypatch.setattr(main, "run_scan", crash)
    result = runner.invoke(app, ["scan", str(tmp_path), "--format", form])
    assert KEY not in result.output


def printed(result: ScanResult, encoding: str = "utf-8", **options: object) -> str:
    raw = io.BytesIO()
    stream = io.TextIOWrapper(
        raw, encoding=encoding, errors="backslashreplace", newline="\n"
    )
    console = Console(file=stream, highlight=False, **options)  # type: ignore[arg-type]
    text_reporter.render(result, console)
    stream.flush()
    return raw.getvalue().decode(encoding)


def test_terminal_output(tmp_path: Path) -> None:
    app_file(tmp_path)

    output = printed(scan(tmp_path), width=100)

    assert "\x1b" not in output  # not a terminal, so no color codes
    assert "error LE003 app.py:2\n" in output
    assert f"> 2 │ {LOOP}" in output
    assert "  3 │ " in output
    assert f"Fix: {RULES['LE003']}" in output
    assert "/docs/rules/LE003.md\n" in output
    assert "✗ 1 finding in 1 file (LE003: 1). 0 ignored." in output


def test_narrow_and_without_unicode(tmp_path: Path) -> None:
    app_file(tmp_path, "    note = '[bold]:smile: é 🎉'")
    result = scan(tmp_path)

    narrow = printed(result, width=30)
    assert max(len(line) for line in narrow.splitlines() if "http" not in line) <= 30
    assert "stream=True" in re.sub(r"\n\s*│ ", "", narrow)  # folded, not cut
    assert "[bold]" in printed(result, width=100)  # not read as markup

    plain = printed(ScanResult(result.findings, (), 1), "ascii", width=100)
    assert "> 3 | " in plain
    assert "x 1 finding" in plain


@pytest.mark.parametrize(("no_color", "colored"), [("", True), ("1", False)])
def test_no_color(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, no_color: str, colored: bool
) -> None:
    monkeypatch.setenv("NO_COLOR", no_color)
    app_file(tmp_path)

    output = printed(
        scan(tmp_path), width=100, force_terminal=True, color_system="truecolor"
    )

    assert ("38;2;" in output) is colored
    assert "> 2 " in re.sub(r"\x1b\[[0-9;]*m", "", output)


def test_long_line_is_cut(tmp_path: Path) -> None:
    app_file(tmp_path, "    x = '" + "a " * 5000 + "'")

    output = printed(scan(tmp_path), width=100)

    assert "…" in output
    assert len(output) < 2000


def test_skipped_files_are_listed() -> None:
    skipped = (SkippedFile("a\x1b.py", SkipReason.TIMED_OUT),)

    output = printed(ScanResult((), skipped, 0), width=80)

    assert "Skipped a\\x1b.py: timed out" in output


def test_cli_survives_a_legacy_code_page(tmp_path: Path) -> None:
    app_file(tmp_path, "    note = '🎉'")

    result = CliRunner(charset="cp1252").invoke(app, ["scan", str(tmp_path)])

    assert result.exit_code == 1
    assert "\\U0001f389" in result.output
