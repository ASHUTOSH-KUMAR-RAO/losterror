"""LE001: an LLM error in a client stream that the client never hears about."""

from collections.abc import Iterable

from losterror.core.models import Finding, StreamHandler

_MESSAGE = "OpenAI/Anthropic error is swallowed in a stream; the client is not told"


def le001(handlers: Iterable[StreamHandler]) -> list[Finding]:
    # A handler around a side task (a title, a log entry) falls through with no
    # output of the stream at risk, so it is left alone.
    return [
        Finding(h.location, "LE001", _MESSAGE)
        for h in handlers
        if h.only_logs and h.guards_output and not h.may_tell_later
    ]
