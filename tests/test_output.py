import io
import json
import re
import time
from pathlib import Path

import pytest
from rich.console import Console
from typer.testing import CliRunner

from losterror.cli import main
from losterror.cli.main import app
from losterror.core.config import Config
from losterror.core.models import (
    RULES,
    Language,
    ScanResult,
    SkippedFile,
    SkipReason,
    SourceFile,
)
from losterror.engine.scan import _masked_lines, scan
from losterror.parsers.parser import ParsedFile, parse_file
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
        ("    # losterror: ignore[LE003, LE999]", ""),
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
        "    x = 1  # losterror: ignore",  # covers its own line only
    ],
)
def test_what_does_not_ignore(tmp_path: Path, before: str) -> None:
    app_file(tmp_path, before)

    result = scan(tmp_path)

    assert (len(result.findings), result.ignored) == (1, 0)


def test_a_very_long_ignore_comment_does_not_stall(tmp_path: Path) -> None:
    app_file(tmp_path, "    " + "# losterror: ignore[" * 40_000)

    assert len(scan(tmp_path).findings) == 1


def test_stacked_comments_of_both_kinds(tmp_path: Path) -> None:
    app_file(
        tmp_path,
        "    # losterror: ignore[LE003]",
        loop=LOOP + "  # losterror: ignore[LE001]",
    )

    assert scan(tmp_path).ignored == 1


@pytest.mark.parametrize("form", ["text", "json"])
def test_unknown_rule_in_a_comment_warns(tmp_path: Path, form: str) -> None:
    # The second file has no findings and is still checked.
    app_file(tmp_path, "    # losterror: ignore[LE999]")
    (tmp_path / "other.py").write_text(f"x = 1  # losterror: ignore[{KEY}, LE003]\n")

    result = runner.invoke(app, ["scan", str(tmp_path), "--format", form])

    assert result.exit_code == 1
    assert "warning: app.py:2: unknown rule 'LE999' in ignore comment" in result.stderr
    assert "other.py:1: unknown rule '****'" in result.stderr
    assert KEY not in result.output
    assert "unknown rule" not in result.stdout


def test_severity(tmp_path: Path) -> None:
    assert {rule: r.severity for rule, r in RULES.items()} == {
        "LE001": "error",
        "LE003": "warning",
    }
    app_file(tmp_path)

    result = runner.invoke(app, ["scan", str(tmp_path), "--format", "json"])

    assert result.exit_code == 1  # a warning still fails the scan
    assert json.loads(result.stdout)["findings"][0]["severity"] == "warning"
    colored = printed(
        scan(tmp_path), width=100, force_terminal=True, color_system="truecolor"
    )
    assert "38;2;255;168;197mwarning" in colored


def masked(root: Path, code: str) -> str:
    """The whole file as snippets are cut from it."""
    path = root / "code.py"
    path.write_text(code + "\n", encoding="utf-8")
    parsed = parse_file(SourceFile("code.py", path, Language.PYTHON), Config())
    assert isinstance(parsed, ParsedFile)
    return "\n".join(_masked_lines(parsed))


@pytest.mark.parametrize(
    "value",
    [
        'api_key = "abc111" + "def222"',
        'api_key = "abc111" "def222"',
        'api_key = (\n        "abc111"\n        # why\n        + "def222"\n    )',
        'api_key = prefix + "def222" + suffix + "abc111"',
        'api_key += "def222"',
        'self.api_key: str = str(x) + "def222"',
        'api_key = "".join(["abc111", "def222"])',
        'api_key = "{}{}".format("abc111", "def222")',
        'api_key = os.getenv("K", default="abc111") or "def222"',
        'api_key = "abc111" if x else "def222"',
        'f(api_key=base + "def222")',
        'd = {"api_key": base + "def222"}',
        'headers["Authorization"] = scheme + "def222"',
        'user, password = "abc111", "def222"',
        'if password == base + "def222": pass',
        'x = "sk-" + "abc111def222"',
    ],
)
def test_every_part_of_a_joined_secret_is_masked(tmp_path: Path, value: str) -> None:
    shown = masked(tmp_path, value)

    assert "abc111" not in shown
    assert "def222" not in shown
    assert "****" in shown
    assert shown.count("\n") == value.count("\n") + 1


@pytest.mark.parametrize(
    "value",
    [
        'token = event["text"] if event["type"] == "delta" else None',
        'token = chunk.get("content")',
        'token_stream = create(model="model-name", prompt="Say " + name)',
        'greeting = "hello " + "world"',
    ],
)
def test_joined_code_that_is_no_secret_stays(tmp_path: Path, value: str) -> None:
    assert masked(tmp_path, value) == value + "\n"


def test_long_chains_do_not_stall(tmp_path: Path) -> None:
    code = "token = " + "'a' + " * 40_000 + "'a'\n" + "token = " * 20_000 + "'a'"
    start = time.monotonic()

    masked(tmp_path, code)

    assert time.monotonic() - start < 20


def test_snippet_is_one_line_before_and_four_after(tmp_path: Path) -> None:
    body = "\n".join(f"    line{n} = {n}" for n in range(10))
    app_file(tmp_path, body, after=body)

    (finding,) = scan(tmp_path).findings

    assert finding.snippet
    assert finding.snippet.start_line == finding.location.start_line - 1
    assert len(finding.snippet.lines) == 6


def test_shared_indentation_is_removed_on_screen_only(tmp_path: Path) -> None:
    path = tmp_path / "app.py"
    path.write_text(
        f"class A:\n    def generate(self):\n        x = 1\n    {LOOP}\n    {YIELD}\n",
        encoding="utf-8",
    )
    result = scan(tmp_path)

    assert f"> 4 │ {LOOP.lstrip()}\n" in printed(result, width=120).replace(" \n", "\n")
    assert result.findings[0].snippet
    assert result.findings[0].snippet.lines[1] == f"    {LOOP}"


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
    (tmp_path / "bad.py").write_text("def (:  # delta yield\n")
    (tmp_path / "plain.py").write_text("x = 1\n")

    result = runner.invoke(app, ["scan", str(tmp_path), "--format", "json"])

    assert result.exit_code == 1
    document = json.loads(result.stdout)
    assert document["schema_version"] == 1
    assert document["summary"] == {
        "findings": 1,
        "ignored": 0,
        "scanned_files": 2,
        "unparsed_files": 1,
        "skipped_files": 1,
    }
    assert document["skipped"] == [{"path": "bad.py", "reason": "syntax error"}]
    (finding,) = document["findings"]
    assert finding["rule"] == "LE003"
    assert (finding["path"], finding["start_line"]) == ("app.py", 2)
    assert finding["fix"] == RULES["LE003"].fix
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
    assert "warning LE003 app.py:2\n" in output
    assert "\n\n  1 │ def generate():" in output  # a blank line above the code
    assert f"> 2 │ {LOOP}" in output
    assert f"{YIELD}".rstrip() in output
    assert f"Fix: {RULES['LE003'].fix}" in output
    assert "/docs/rules/LE003.md\n" in output
    assert "✗ 1 finding in 1 file: 1 warning (LE003: 1). 0 ignored." in output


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
