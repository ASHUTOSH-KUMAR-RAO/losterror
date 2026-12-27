"""The documentation shows what the scanner really does."""

import json
import re
import subprocess
import sys
from pathlib import Path

import pytest
import typer
from typer.testing import CliRunner, Result

from losterror.cli.main import app as cli
from losterror.core.config import load_config
from losterror.core.models import RULES, SkipReason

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
    other_ways = blocks(section(page, "Common ways to fix it"), "python")

    assert bad
    assert fixed
    for source in bad:
        assert rules_in(tmp_path, source) == {rule}
        ignored = re.sub(
            rf"^( *)(.*# {rule})$", rf"\1{comment}\n\1\2", source, flags=re.M
        )
        assert ignored != source
        assert rules_in(tmp_path, ignored) == set()
    for source in [*fixed, *other_ways]:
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


@pytest.mark.parametrize(
    ("guide", "rule"), [("fix-cut-off", "LE003"), ("fix-errors", "LE001")]
)
def test_fix_guides(guide: str, rule: str, tmp_path: Path) -> None:
    page = read(f"{guide}.md")
    for sdk in ("OpenAI", "Anthropic"):
        (before,) = blocks(section(page, f"{sdk}: before"), "python")
        (after,) = blocks(section(page, f"{sdk}: after"), "python")
        assert rules_in(tmp_path, before) == {rule}
        assert rules_in(tmp_path, after) == set()


def test_overview_shows_the_real_scan() -> None:
    shown = blocks(read("README.md"), "")

    assert shown == blocks(read("quick-start.md"), "")[:1]


def test_command_reference_names_every_option() -> None:
    page = read("cli.md")
    command = typer.main.get_command(cli)
    scan_command = command.commands["scan"]  # type: ignore[attr-defined]
    real = {
        option
        for each in (command, scan_command)
        for parameter in each.params
        for option in parameter.opts
        if option.startswith("--")
    }

    documented = set(re.findall(r"^\| `(--[a-z]+)` \|", page, re.M))

    assert documented == real | {"--help"}
    assert set(command.commands) == {"scan"}  # type: ignore[attr-defined]


def test_exit_codes(tmp_path: Path) -> None:
    runner = CliRunner()

    assert runner.invoke(cli, []).exit_code == 2
    assert runner.invoke(cli, ["scan", str(tmp_path / "missing")]).exit_code == 2
    assert runner.invoke(cli, ["scan", "--format", "xml"]).exit_code == 2


@pytest.mark.parametrize(("page", "fails"), [("LE001", 1), ("LE003", 0)])
def test_failing_on_errors_only(page: str, fails: int, tmp_path: Path) -> None:
    source = blocks(section(read(f"rules/{page}.md"), "Reported"), "python")[0]
    report = scan(tmp_path, source, "--format", "json").output
    (tmp_path / "losterror.json").write_text(report, encoding="utf-8")
    line = blocks(read("other-ci.md"), "sh")[1].splitlines()[1]
    code = re.fullmatch(r"python -c '(.+)'", line)
    assert code

    command = [sys.executable, "-c", code[1]]
    done = subprocess.run(command, cwd=tmp_path, check=False)  # noqa: S603

    assert done.returncode == fails


def test_troubleshooting_messages(tmp_path: Path) -> None:
    page = read("troubleshooting.md")

    skipped = scan(tmp_path, "def broken(:\n    yield chunk.delta\n").output

    assert "app.py: syntax error" in skipped
    assert "syntax error" in page
    for reason in SkipReason:
        assert f"| `{reason}` |" in page


@pytest.mark.parametrize("rule", ["LE001", "LE003"])
def test_shown_scans_are_real(rule: str, tmp_path: Path) -> None:
    part = section(read("rules/about.md"), "See it run")
    part = part.split(f"### {rule}:")[1].split("### ")[0]
    ((_, source), (_, shown)) = re.findall(r"^```(\w*)\n(.*?)^```$", part, re.S | re.M)

    real = scan(tmp_path, source).output

    # The terminal pads and wraps lines, so only the words are compared.
    assert shown.split() == real.split()


STREAM = """\
import logging

import openai
from fastapi import FastAPI
from fastapi.responses import StreamingResponse
from openai import AsyncOpenAI

app = FastAPI()
client = AsyncOpenAI()


async def answer():
    try:
        stream = await client.chat.completions.create(model="m", stream=True)
        async for chunk in stream:
            yield chunk.choices[0].delta.content
            if chunk.choices[0].finish_reason == "length":
                yield "[cut off]"
    except {error}:
        logging.exception("failed")


@app.post("/chat")
def chat():
    return StreamingResponse(answer())
"""
LOOP = """\
def answer():
    for chunk in client.chat.completions.create(model="m", stream=True):
        {body}
        yield chunk.choices[0].delta.content
"""
# Every row of the table, with code that shows the failure and what reports it.
FAILURES: dict[str, list[tuple[str, str]]] = {
    "The answer hits the token limit": [(LOOP.format(body="pass"), "LE003")],
    "A content filter ends the answer": [(LOOP.format(body="pass"), "LE003")],
    "The provider fails mid-stream": [
        (STREAM.format(error="openai.APIError"), "LE001")
    ],
    "The connection drops or times out": [
        (STREAM.format(error="openai.APIConnectionError"), "LE001"),
        (STREAM.format(error="openai.APITimeoutError"), "LE001"),
    ],
    "The call fails before the first piece": [
        (STREAM.format(error="Exception"), "LE001")
    ],
    "The reason is read and then ignored": [
        (LOOP.format(body="reason = chunk.choices[0].finish_reason"), "")
    ],
    "The answer is not streamed": [
        (
            "def answer():\n    reply = client.chat.completions.create(model='m')\n"
            "    return reply.choices[0].message.content\n",
            "",
        )
    ],
    "`except` only logs, and the SDK call": [
        (
            STREAM.format(error="Exception").replace(
                'await client.chat.completions.create(model="m", stream=True)',
                "await helper()",
            ),
            "",
        )
    ],
    "The error is not caught": [
        (
            "def answer():\n    for text in client.messages.stream().text_stream:\n"
            "        pass\n",
            "",
        )
    ],
    "A stream from the OpenAI Responses API": [
        (
            "def answer():\n    for event in client.responses.create(stream=True):\n"
            "        yield event.delta\n",
            "",
        )
    ],
    "A stream through LangChain": [
        (
            "def answer(llm):\n    for c in llm.stream('hi'):\n"
            "        yield c.content\n",
            "",
        )
    ],
}


def test_every_failure_in_the_table_is_as_it_says(tmp_path: Path) -> None:
    table = section(read("rules/about.md"), "Which failure is caught by what")
    rows = re.findall(r"^\| (.+?) \| (Yes|No) \| (.+?) \|$", table, re.M)

    for what, caught, by in rows:
        if "no client code" in what:
            assert (caught, by) == ("No", "LE002, planned")
            continue
        (start,) = [key for key in FAILURES if what.startswith(key)]
        for source, rule in FAILURES[start]:
            assert rules_in(tmp_path, source) == ({rule} if rule else set()), what
            assert caught == ("Yes" if rule else "No"), what
            assert (rule or "none") in by
    assert len(rows) == len(FAILURES) + 1
