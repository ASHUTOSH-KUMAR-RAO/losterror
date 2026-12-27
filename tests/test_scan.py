import socket
import textwrap
from pathlib import Path

import pytest
from typer.testing import CliRunner

from losterror.cli import main
from losterror.cli.main import app
from losterror.engine.scan import scan

runner = CliRunner()

HEADER = """\
import json
import logging

import openai
from anthropic import AsyncAnthropic
from fastapi.responses import StreamingResponse
from openai import AsyncOpenAI

logger = logging.getLogger(__name__)
client = AsyncOpenAI()
claude = AsyncAnthropic()
"""

ROUTE = """
def route():
    return StreamingResponse(generate())
"""

STREAM = """
async def generate():
    try:
        stream = await client.chat.completions.create(model="m", stream=True)
        async for chunk in stream:
            yield chunk
"""


def findings(tmp_path: Path, code: str) -> list[int]:
    path = tmp_path / "app.py"
    path.write_text(HEADER + textwrap.dedent(code), encoding="utf-8")
    found = scan(tmp_path).findings
    return [f.location.start_line for f in found if f.rule == "LE001"]


@pytest.mark.parametrize(
    "handler",
    [
        "except Exception as e:\n        logger.error(e)",
        "except Exception:\n        pass",
        "except:\n        print('x')",
        "except:  # why\n        pass",
        "except Exception:  # why\n        pass\n        # trailing",
        "except openai.APIError:\n        logger.exception('x')\n        return",
        "except (ValueError, openai.RateLimitError):\n        ...",
        "except Exception:\n        pass\n    yield 'data: [DONE]\\n\\n'",
        "except Exception:\n        pass\n    yield json.dumps({'done': True})",
    ],
)
def test_silent_handler_is_reported(tmp_path: Path, handler: str) -> None:
    assert len(findings(tmp_path, f"{STREAM}    {handler}\n{ROUTE}")) == 1


@pytest.mark.parametrize(
    "handler",
    [
        "except Exception as e:\n        yield f'data: {e}'",
        "except Exception:\n        logger.error('x')\n        raise",
        "except Exception:\n        failed = True",
        "except Exception:\n        await notify()",
        "except Exception:\n        metrics.error('x')",
        "except ValueError:\n        pass",
        "except openai.APIError:\n        yield 'error'\n"
        "    except Exception:\n        pass",
        "except Exception:\n        pass\n    yield 'data: sorry'",
        "except Exception:\n        pass\n    yield json.dumps({'error': 'done'})",
        "except Exception:\n        pass\n    if not chunk:\n        raise ValueError",
        "except Exception:\n        pass\n    finally:\n        yield status()",
    ],
)
def test_handler_that_may_tell_is_not_reported(tmp_path: Path, handler: str) -> None:
    assert findings(tmp_path, f"{STREAM}    {handler}\n{ROUTE}") == []


def test_reports_the_line_of_the_except_clause(tmp_path: Path) -> None:
    code = f"{STREAM}    except Exception:\n        pass\n{ROUTE}"
    expected = (HEADER + code).split("\n").index("    except Exception:") + 1

    assert findings(tmp_path, code) == [expected]


@pytest.mark.parametrize(
    "route",
    [
        "",
        "def route():\n    body = generate()\n    return JSONResponse(body)\n",
    ],
)
def test_generator_that_is_not_streamed(tmp_path: Path, route: str) -> None:
    code = f"{STREAM}    except Exception:\n        pass\n{route}"

    assert findings(tmp_path, code) == []


@pytest.mark.parametrize(
    "route",
    [
        "def route():\n    body = generate()\n    return StreamingResponse(body)\n",
        "def route():\n    return StreamingResponse(content=generate())\n",
    ],
)
def test_other_ways_to_stream(tmp_path: Path, route: str) -> None:
    code = f"{STREAM}    except Exception:\n        pass\n{route}"

    assert len(findings(tmp_path, code)) == 1


def test_anthropic_stream_in_a_method(tmp_path: Path) -> None:
    code = """
    class Chat:
        def __init__(self):
            self.client = AsyncAnthropic()

        async def generate(self):
            try:
                async with self.client.messages.stream(model="m") as stream:
                    async for text in stream.text_stream:
                        yield text
            except Exception:
                logger.exception("x")

        def route(self):
            return StreamingResponse(self.generate())
    """

    assert len(findings(tmp_path, code)) == 1


def test_loop_over_a_stream_created_outside_the_try(tmp_path: Path) -> None:
    code = """
    async def generate():
        stream = await client.responses.create(model="m", stream=True)
        try:
            async for event in stream:
                yield event
        except Exception:
            pass
    """

    assert len(findings(tmp_path, code + ROUTE)) == 1


def test_retries_that_give_up_quietly(tmp_path: Path) -> None:
    code = """
    async def generate():
        for attempt in range(3):
            try:
                reply = await claude.messages.create(model="m")
                yield reply
                return
            except Exception:
                logger.warning("retry")
    """

    assert len(findings(tmp_path, code + ROUTE)) == 1


@pytest.mark.parametrize(
    "body",
    [
        # A side task: the stream itself loses nothing.
        """
        try:
            await client.chat.completions.create(model="title")
        except Exception:
            pass
        yield "x"
        """,
        # Not an SDK client.
        """
        try:
            yield await http.chat.completions.create()
        except Exception:
            pass
        """,
        # The SDK call has its own handler, which tells the client.
        """
        try:
            try:
                yield await client.chat.completions.create()
            except Exception as e:
                yield str(e)
        except Exception:
            pass
        """,
    ],
)
def test_unrelated_handlers(tmp_path: Path, body: str) -> None:
    body = textwrap.indent(textwrap.dedent(body), "    ")
    code = f"\nasync def generate():{body}{ROUTE}"

    assert findings(tmp_path, code) == []


def test_name_that_also_holds_something_else(tmp_path: Path) -> None:
    code = f"""
    def other():
        client = make_client()
    {STREAM}    except Exception:
            pass
    {ROUTE}"""

    assert findings(tmp_path, textwrap.dedent(code)) == []


def test_cli_reports_and_exits_1(tmp_path: Path) -> None:
    code = f"{HEADER}{STREAM}    except Exception:\n        pass\n{ROUTE}"
    (tmp_path / "app.py").write_text(code, encoding="utf-8")
    (tmp_path / "broken.py").write_text("def (:  # delta yield\n", encoding="utf-8")

    result = runner.invoke(app, ["scan", str(tmp_path)])

    assert result.exit_code == 1
    assert "error LE001 app.py:18" in result.output
    assert "Skipped broken.py: syntax error" in result.output
    summary = " ".join(result.output.split())  # it wraps at 80 columns
    assert "1 finding in 1 file: 1 error (LE001: 1). 0 ignored." in summary
    assert "Scanned 1 Python file, skipped 1." in summary


def test_cli_clean_exits_0(tmp_path: Path) -> None:
    (tmp_path / "app.py").write_text("x = 1\n", encoding="utf-8")
    (tmp_path / "app.ts").write_text("const x = 1\n", encoding="utf-8")

    result = runner.invoke(app, ["scan", str(tmp_path)])

    assert result.exit_code == 0
    assert result.output.endswith(
        "0 findings. 0 ignored. Scanned 1 Python file (1 not parsed), skipped 0.\n"
    )


def test_cli_errors_exit_2(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    assert runner.invoke(app, ["scan", str(tmp_path / "no")]).exit_code == 2

    (tmp_path / "losterror.toml").write_text("nope = 1\n", encoding="utf-8")
    assert runner.invoke(app, ["scan", str(tmp_path)]).exit_code == 2

    def crash(root: Path) -> None:
        raise RuntimeError("boom")

    monkeypatch.setattr(main, "run_scan", crash)
    assert runner.invoke(app, ["scan", str(tmp_path)]).exit_code == 2


def test_a_scan_makes_no_network_calls(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def refuse(*args: object, **kwargs: object) -> None:
        raise AssertionError("the scanner used the network")

    for name in ("connect", "connect_ex", "sendto"):
        monkeypatch.setattr(socket.socket, name, refuse)
    monkeypatch.setattr(socket, "getaddrinfo", refuse)
    (tmp_path / "app.py").write_text(
        "def answer():\n    for c in client.chat.completions.create(stream=True):\n"
        "        yield c.choices[0].delta.content\n",
        encoding="utf-8",
    )

    result = runner.invoke(app, ["scan", str(tmp_path)])

    assert "LE003" in result.output
