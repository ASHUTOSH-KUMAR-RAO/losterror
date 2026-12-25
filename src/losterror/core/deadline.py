"""A time limit for the work on one file.

Cooperative: every loop over scanned content calls ``tick()``. One call into C
(a regex, a tree-sitter lookup) is not interrupted, so those must stay linear.
"""

import math
import time
from collections.abc import Iterator
from contextlib import contextmanager
from contextvars import ContextVar

_DEADLINE: ContextVar[float] = ContextVar("deadline", default=math.inf)


class FileTimeoutError(Exception):
    """The file being analyzed has used up its time."""


@contextmanager
def time_limit(seconds: float) -> Iterator[None]:
    token = _DEADLINE.set(time.monotonic() + seconds)
    try:
        yield
    finally:
        _DEADLINE.reset(token)


def tick() -> None:
    """Raise FileTimeoutError if the time limit has passed."""
    if time.monotonic() > _DEADLINE.get():
        raise FileTimeoutError
