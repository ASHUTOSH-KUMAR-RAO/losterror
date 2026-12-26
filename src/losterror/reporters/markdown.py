"""Markdown for a pull request comment and a job summary.

Paths and source lines come from the scanned project and are hostile. They are
only ever put inside a code span or a code block, where GitHub reads no HTML,
links or mentions.
"""

import re
from dataclasses import dataclass
from textwrap import dedent

from losterror.core.models import RULES, Finding, ScanResult, Severity, docs_url
from losterror.core.secrets import clean, escape

# A comment holds 65536 characters; the rest of the room is for the framing.
_LIMIT = 55_000
_MAX_LINE = 200
_MAX_SKIPPED = 20
_MAX_PATH = 300


@dataclass(frozen=True, slots=True)
class _Story:
    cause: str
    lost: str
    seen: str
    example: str


_STORIES = {
    "LE001": _Story(
        "API error",
        "swallowed",
        "user sees half an answer or none",
        """\
except Exception as e:
    logger.error(e)
    yield 'event: error\\ndata: {"message": "the answer was interrupted"}\\n\\n'""",
    ),
    "LE003": _Story(
        "token limit",
        "reason dropped",
        "user sees half an answer",
        """\
# OpenAI: after yielding the text of each chunk
if chunk.choices[0].finish_reason == "length":
    yield "\\n\\n[cut off at the token limit]"

# Anthropic: after the loop over stream.text_stream
if stream.get_final_message().stop_reason == "max_tokens":
    yield "\\n\\n[cut off at the token limit]\"""",
    ),
}


def render(result: ScanResult, *, pull_request: bool = True) -> str:
    """For a pull request, ``result`` holds only what concerns it."""
    findings = sorted(
        result.findings,
        key=lambda f: (
            RULES[f.rule].severity is not Severity.ERROR,
            f.location.path,
            f.location.start_line,
        ),
    )
    where = "this pull request" if pull_request else "the scanned path"
    parts = [f"### {_headline(result, where)}"]
    size = 0
    # An example is the same for every finding of a rule, so it is shown once.
    explained: set[str] = set()
    for shown, finding in enumerate(findings):
        block = _finding(finding, example=finding.rule not in explained)
        explained.add(finding.rule)
        size += len(block)
        if size > _LIMIT:
            parts.append(
                f"…and {len(findings) - shown} more. Run `losterror scan` to see all."
            )
            break
        parts.append(block)
    if result.skipped:
        lines = [
            f"- {_span(_path(s.path))}: {s.reason}"
            for s in result.skipped[:_MAX_SKIPPED]
        ]
        if len(result.skipped) > _MAX_SKIPPED:
            lines.append(f"- …and {len(result.skipped) - _MAX_SKIPPED} more")
        parts.append(
            "**Not checked**, so these may hide problems:\n" + "\n".join(lines)
        )
    ignored = (
        f" {result.ignored} silenced by ignore comments in the whole project."
        if result.ignored
        else ""
    )
    checked = (
        "the Python files this pull request changes" if pull_request else "Python files"
    )
    parts.append(f"<sub>LostError checks {checked}, one file at a time.{ignored}</sub>")
    return "\n\n".join(parts) + "\n"


def _headline(result: ScanResult, where: str) -> str:
    count = len(result.findings)
    if count:
        noun = "silent failure" if count == 1 else "silent failures"
        # Warnings alone pass the check by default, so they get no red cross.
        errors = any(RULES[f.rule].severity is Severity.ERROR for f in result.findings)
        return f"{'❌' if errors else '⚠️'} LostError: {count} {noun} in {where}"
    if result.skipped:
        return "⚠️ LostError: nothing found, but some files were not checked"
    return f"✅ LostError: no silent failures found in {where}"


def _finding(finding: Finding, *, example: bool) -> str:
    rule, story = RULES[finding.rule], _STORIES[finding.rule]
    where = _span(f"{_path(finding.location.path)}:{finding.location.start_line}")
    code = []
    if finding.snippet:
        lines = [escape(line.expandtabs(4)) for line in finding.snippet.lines]
        source = dedent("\n".join(line[:_MAX_LINE] for line in lines))
        code += [f"Your code, from line {finding.snippet.start_line}:", _block(source)]
    if example:
        code += ["One way to fix it:", _block(story.example)]
    if code:
        code = ["<details>\n<summary>Show code</summary>", *code, "</details>"]
    return "\n\n".join(
        [
            f"**{story.cause}** → {where} → **{story.lost}** → {story.seen}",
            f"**Fix:** {rule.fix} ([{finding.rule}]({docs_url(finding.rule)}), "
            f"{rule.severity})",
            *code,
        ]
    )


def _path(path: str) -> str:
    """Cleaned, and cut from the front so that the file name stays."""
    path = clean(path)
    return path if len(path) <= _MAX_PATH else "…" + path[-_MAX_PATH:]


def _fence(text: str, at_least: int) -> str:
    """Backticks that nothing in ``text`` can close."""
    longest = max(map(len, re.findall("`+", text)), default=0)
    return "`" * max(at_least, longest + 1)


def _span(text: str) -> str:
    fence = _fence(text, 1)
    pad = " " if text.startswith("`") or text.endswith("`") else ""
    return f"{fence}{pad}{text}{pad}{fence}"


def _block(code: str) -> str:
    fence = _fence(code, 3)
    return f"{fence}python\n{code}\n{fence}"
