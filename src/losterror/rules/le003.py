"""LE003: LLM text is streamed on, but not why it stopped."""

from collections.abc import Iterable
from pathlib import PurePosixPath

from losterror.core.models import Finding, TextStream

_MESSAGE = (
    "If the model hits its token limit, your user gets half an answer "
    "that looks complete"
)


def le003(streams: Iterable[TextStream]) -> list[Finding]:
    return [
        Finding(s.location, "LE003", _MESSAGE)
        for s in streams
        if s.yields_text
        and not s.reads_stop_reason
        and not s.passes_response_on
        and not _is_test(s.location.path)
    ]


def _is_test(path: str) -> bool:
    """Whether a file holds tests, which collect text to check it, for no user."""
    *directories, name = PurePosixPath(path).parts
    return (
        not {"tests", "test"}.isdisjoint(directories)
        or name.startswith("test_")
        or name.endswith("_test.py")
        or name == "conftest.py"
    )
