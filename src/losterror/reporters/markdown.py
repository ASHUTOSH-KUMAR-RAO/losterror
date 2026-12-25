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
_LIMIT = 60_000
_MAX_LINE = 200
_MAX_SKIPPED = 20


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


def render(result: ScanResult) -> str:
    """``result`` holds only what concerns the pull request."""
    findings = sorted(
        result.findings,
        key=lambda f: (
            RULES[f.rule].severity is not Severity.ERROR,
            f.location.path,
            f.location.start_line,
        ),
    )
    parts = [f"### {_headline(result)}"]
    size = 0
    for shown, finding in enumerate(findings):
        block = _finding(finding)
        size += len(block)
        if size > _LIMIT:
            parts.append(
                f"…and {len(findings) - shown} more. The job log annotations and "
                "`losterror scan` show the rest."
            )
            break
        parts.append(block)
    if result.skipped:
        lines = [
            f"- {_span(clean(s.path))}: {s.reason}"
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
    parts.append(
        "<sub>LostError checks the Python files this pull request changes, "
        f"one file at a time.{ignored}</sub>"
    )
    return "\n\n".join(parts) + "\n"


def _headline(result: ScanResult) -> str:
    count = len(result.findings)
    if count:
        noun = "silent failure" if count == 1 else "silent failures"
        return f"❌ LostError: {count} {noun} in this pull request"
    if result.skipped:
        return "⚠️ LostError: nothing found, but some files were not checked"
    return "✅ LostError: no silent failures in the files this pull request changes"


def _finding(finding: Finding) -> str:
    rule, story = RULES[finding.rule], _STORIES[finding.rule]
    where = _span(f"{clean(finding.location.path)}:{finding.location.start_line}")
    code = []
    if finding.snippet:
        lines = [escape(line.expandtabs(4)) for line in finding.snippet.lines]
        source = dedent("\n".join(line[:_MAX_LINE] for line in lines))
        code += [f"Your code, from line {finding.snippet.start_line}:", _block(source)]
    code += ["One way to fix it:", _block(story.example)]
    return "\n\n".join(
        [
            f"**{story.cause}** → {where} → **{story.lost}** → {story.seen}",
            f"**Fix:** {rule.fix} ([{finding.rule}]({docs_url(finding.rule)}), "
            f"{rule.severity})",
            "<details>\n<summary>Show code</summary>",
            *code,
            "</details>",
        ]
    )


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
