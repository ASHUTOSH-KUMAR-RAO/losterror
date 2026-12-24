"""LE001: an LLM error in a client stream that the client never hears about."""

from collections.abc import Iterable

from losterror.core.models import Finding, StreamHandler

_MESSAGE = "OpenAI/Anthropic error is swallowed in a stream; the client is not told"


def le001(handlers: Iterable[StreamHandler]) -> list[Finding]:
    return [Finding(h.location, "LE001", _MESSAGE) for h in handlers if h.silent]
