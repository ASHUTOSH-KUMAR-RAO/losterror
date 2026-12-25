"""The text pre-check, the time limit and inputs built to stall a scan."""

import time
from pathlib import Path

import pytest

from losterror.core.config import Config
from losterror.core.models import Language, SkippedFile, SkipReason, SourceFile
from losterror.engine import scan as engine
from losterror.engine.scan import scan
from losterror.extractors.text_streams import extract_text_streams
from losterror.parsers import ParsedFile, parse_file

HEAD = """\
import openai
from fastapi.responses import StreamingResponse

client = openai.OpenAI()


def route():
    return StreamingResponse(g())


def g():
    for chunk in s:
        """
TAIL = """
        yield chunk.choices[0].delta.content
"""


def write(tmp_path: Path, code: str) -> Path:
    (tmp_path / "app.py").write_text(code, encoding="utf-8")
    return tmp_path


@pytest.mark.parametrize(
    "line",
    [
        "x = " + " + ".join(['"a"'] * 40_000),
        "x = " + " + ".join(["a"] * 40_000),
        "x = a" + ".b" * 40_000,
        "x = a" + ".get('k')" * 20_000,
        "x = " + "f(" * 20_000 + "chunk" + ")" * 20_000,
        "x = " + "f(chunk, " * 5_000 + ")" * 5_000,
        "\n        ".join(f"x{i} = x{i + 1}" for i in range(5_000)),
    ],
    ids=["strings", "names", "attributes", "methods", "calls", "carriers", "flow"],
)
def test_deep_expression_is_not_quadratic(tmp_path: Path, line: str) -> None:
    root = write(tmp_path, HEAD + line + TAIL)
    start = time.perf_counter()

    result = scan(root)

    # The quadratic code took from half a minute to many minutes.
    assert time.perf_counter() - start < 20
    assert [s.reason for s in result.skipped] in ([], [SkipReason.TIMED_OUT])


@pytest.mark.parametrize("part", ['"a"', "a"], ids=["strings", "names"])
def test_text_streams_over_a_long_concatenation(tmp_path: Path, part: str) -> None:
    # Without a time limit, which would hide a detector that got slow again.
    write(tmp_path, HEAD + "x = " + " + ".join([part] * 40_000) + TAIL)
    source = SourceFile("app.py", tmp_path / "app.py", Language.PYTHON)
    parsed = parse_file(source, Config(parse_timeout_seconds=60))
    assert isinstance(parsed, ParsedFile)
    start = time.perf_counter()

    (stream,) = extract_text_streams(parsed)

    assert time.perf_counter() - start < 30
    assert stream.yields_text


@pytest.mark.parametrize(
    "stage",
    ["extract_stream_handlers", "extract_text_streams", "extract_suppressions"],
)
def test_time_limit_covers_analysis(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, stage: str
) -> None:
    real = getattr(engine, stage)

    def slow(parsed: object) -> object:
        time.sleep(0.6)
        return real(parsed)

    monkeypatch.setattr(engine, stage, slow)
    monkeypatch.setattr(
        engine, "load_config", lambda _: Config(parse_timeout_seconds=0.5)
    )

    result = scan(write(tmp_path, HEAD + "pass" + TAIL))

    assert result.skipped == (SkippedFile("app.py", SkipReason.TIMED_OUT),)
    assert (result.findings, result.scanned) == ((), 0)


def test_only_files_a_rule_could_match_are_parsed(tmp_path: Path) -> None:
    write(tmp_path, HEAD + "pass" + TAIL)
    (tmp_path / "other.py").write_text("def (:\n", encoding="utf-8")
    (tmp_path / "marker.py").write_text("# losterror: ignore[NOPE]\n", encoding="utf-8")

    result = scan(tmp_path)

    assert (result.scanned, result.unparsed, result.skipped) == (3, 1, ())
    assert result.warnings == ("marker.py:1: unknown rule 'NOPE' in ignore comment",)


def test_undecodable_file_is_still_reported(tmp_path: Path) -> None:
    (tmp_path / "a.py").write_bytes(b"x = '\xff'\n")

    assert scan(tmp_path).skipped == (SkippedFile("a.py", SkipReason.NOT_DECODABLE),)
