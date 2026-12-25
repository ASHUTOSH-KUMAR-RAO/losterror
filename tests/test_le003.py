import textwrap
from pathlib import Path

import pytest

from losterror.engine.scan import scan


def lines(tmp_path: Path, code: str) -> list[int]:
    (tmp_path / "app.py").write_text(textwrap.dedent(code), encoding="utf-8")
    found = scan(tmp_path).findings
    return [f.location.start_line for f in found if f.rule == "LE003"]


def function(body: str, define: str = "def") -> str:
    return f"{define} generate(stream, client):\n" + textwrap.indent(
        textwrap.dedent(body), "    "
    )


OPENAI = """
for chunk in stream:
    yield chunk.choices[0].delta.content or ""
"""
ANTHROPIC = """
for event in stream:
    if event.type == "content_block_delta":
        yield event.delta.text
"""
HELPER = """
with client.messages.stream(model="m") as answer:
    for text in answer.text_stream:
        yield text
"""
ASYNC = [
    OPENAI.replace("for ", "async for "),
    ANTHROPIC.replace("for ", "async for "),
    """
async with client.messages.stream(model="m") as answer:
    async for text in answer.text_stream:
        yield text
""",
]


@pytest.mark.parametrize("body", [OPENAI, ANTHROPIC, HELPER])
def test_sync_stream_without_reason(tmp_path: Path, body: str) -> None:
    assert len(lines(tmp_path, function(body))) == 1


@pytest.mark.parametrize("body", ASYNC)
def test_async_stream_without_reason(tmp_path: Path, body: str) -> None:
    assert len(lines(tmp_path, function(body, "async def"))) == 1


@pytest.mark.parametrize(
    "body",
    [
        # Accumulated, then wrapped.
        """
        text = ""
        for i, chunk in enumerate(stream):
            if len(chunk.choices) > 0:
                text += chunk.choices[0].delta.content or ""
                if i == 0:
                    model = chunk.choices[0].delta.model
                yield {"text": text, "finish_reason": "stop"}
        """,
        # Through other names.
        """
        for chunk in stream:
            choices = getattr(chunk, "choices", None)
            if choices and choices[0].delta is not None:
                yield choices[0].delta.content
        """,
        """
        for chunk in stream:
            delta = chunk.choices[0].delta
            if delta.content:
                piece = Reply(text=delta.content)
                yield piece
        """,
        """
        for chunk in stream:
            if content := chunk["choices"][0]["delta"].get("content"):
                yield content
        """,
        """
        for chunk in stream:
            for choice in chunk.choices:
                yield choice.delta.content
        """,
        """
        for item in stream:
            chunk = item.model_dump()
            yield chunk["choices"][0]["delta"]["content"]
        """,
        """
        parts = []
        for chunk in stream:
            parts.append(chunk.choices[0].delta.content)
        yield "".join(parts)
        """,
        # The last chunk is kept, but only for its usage.
        """
        for chunk in stream:
            logger.debug(f"got {chunk}")
            if chunk.usage:
                last = chunk
            yield chunk.choices[0].delta.content
        record(last.usage if last and hasattr(last, "usage") else None)
        """,
        # The final message is fetched, but only for its usage.
        """
        with client.messages.stream(model="m") as answer:
            for text in answer.text_stream:
                yield text
            final = answer.get_final_message()
        record(final.usage, final.content)
        """,
    ],
)
def test_buggy_variants(tmp_path: Path, body: str) -> None:
    assert len(lines(tmp_path, function(body))) == 1


@pytest.mark.parametrize(
    "body",
    [
        # The reason is read.
        OPENAI + '    if chunk.choices[0].finish_reason == "length":\n'
        '        yield "cut"\n',
        OPENAI + '    reason = chunk.choices[0].get("finish_reason")\n',
        OPENAI + '    reason = getattr(chunk.choices[0], "finish_reason")\n',
        ANTHROPIC + '    if event.type == "message_delta":\n'
        "        yield event.delta.stop_reason\n",
        HELPER + "    if answer.get_final_message().stop_reason:\n        pass\n",
        # Something that holds the reason goes elsewhere.
        OPENAI + "    yield chunk\n",
        OPENAI + "    check(chunk)\n",
        OPENAI + "    check(chunk.choices[0])\n",
        OPENAI + "    yield chunk.model_dump_json()\n",
        OPENAI + "    check(chunk.model_dump())\n",
        OPENAI + "    data = chunk.dict()\n    yield data\n",
        OPENAI + "    last = chunk\ncheck(last)\n",
        ANTHROPIC + "    yield event\n",
        ANTHROPIC + '    if event.type == "message_delta":\n'
        "        yield event.delta\n",
        HELPER + "    yield answer.get_final_message()\n",
        HELPER + "    final = answer.get_final_message()\n    check(final)\n",
        HELPER + "    check(answer)\n",
        # Nothing is streamed to the caller.
        """
        for chunk in stream:
            print(chunk.choices[0].delta.content)
        """,
        """
        text = ""
        for chunk in stream:
            text += chunk.choices[0].delta.content
        return text
        """,
        """
        for chunk in stream:
            text = chunk.choices[0].delta.content
            yield "tick"
        """,
        # Not one of the two stream shapes.
        """
        for chunk in stream:
            yield chunk.data.choices[0].delta.content
        """,
        """
        for event in stream:
            yield event.delta.text
        """,
    ],
)
def test_correct_or_unsure(tmp_path: Path, body: str) -> None:
    assert lines(tmp_path, function(body)) == []


def test_reason_read_around_a_nested_generator(tmp_path: Path) -> None:
    code = """
    def respond(stream):
        seen = {}
        def generate():
            for chunk in stream:
                seen.update(chunk.choices[0])
                yield chunk.choices[0].delta.content
        yield from generate()
        yield seen["finish_reason"]
    """

    assert lines(tmp_path, code) == []


@pytest.mark.parametrize(
    "name", ["tests/helpers.py", "a/test/x.py", "test_x.py", "x_test.py", "conftest.py"]
)
def test_test_files_are_left_alone(tmp_path: Path, name: str) -> None:
    path = tmp_path / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(function(OPENAI), encoding="utf-8")

    assert scan(tmp_path).findings == ()


def test_reports_the_line_of_the_loop(tmp_path: Path) -> None:
    assert lines(tmp_path, function(OPENAI)) == [3]
