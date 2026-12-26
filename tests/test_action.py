"""The GitHub Action and the reporters made for it."""

import json
import re
from pathlib import Path
from typing import Any

import pytest
from typer.testing import CliRunner

import losterror_action
from losterror.cli.main import app
from losterror.core.models import (
    Finding,
    Location,
    ScanResult,
    SkippedFile,
    SkipReason,
    Snippet,
)
from losterror.reporters import markdown
from losterror.reporters.annotations import annotate

REPO = "me/demo"
KEY = "sk-proj-" + "Ab3dEf6hIj9lMn2pQr5tUv8x"
CUT_OFF = """\
def generate():
    for chunk in client.chat.completions.create(model="m", stream=True):
        yield chunk.choices[0].delta.content
"""
SWALLOWED = """\
from fastapi.responses import StreamingResponse
from openai import OpenAI

client = OpenAI()


def generate():
    try:
        for chunk in client.chat.completions.create(model="m", stream=True):
            yield chunk.choices[0].delta.content
            if chunk.choices[0].finish_reason == "length":
                yield "cut off"
    except Exception as e:
        print(e)


def chat():
    return StreamingResponse(generate())
"""


class GitHub:
    """A stand-in for ``gh api``."""

    def __init__(self, *changed: str, comments: list[dict[str, Any]] | None = None):
        self.files = [{"filename": name, "status": "modified"} for name in changed]
        self.comments = comments or []
        self.writes: list[tuple[str, str, str]] = []
        self.refuse_writes = False

    def __call__(self, arguments: list[str], body: object) -> Any:
        url = arguments[-1]
        if arguments[0] == "--paginate":
            return [self.files if "/pulls/" in url else self.comments]
        if self.refuse_writes:
            raise losterror_action.ActionError("GitHub API: HTTP 403")
        assert isinstance(body, dict)
        self.writes.append((arguments[1], url, body["body"]))
        return {}


def env(
    tmp_path: Path, *, head: str | None = REPO, event: str = "pull_request", **more: str
) -> dict[str, str]:
    payload = tmp_path / "event.json"
    repo = None if head is None else {"full_name": head}
    payload.write_text(
        json.dumps({"pull_request": {"number": 7, "head": {"repo": repo}}})
    )
    return {
        "GITHUB_EVENT_NAME": event,
        "GITHUB_EVENT_PATH": str(payload),
        "GITHUB_REPOSITORY": REPO,
        "GITHUB_WORKSPACE": str(tmp_path / "work"),
        "GITHUB_STEP_SUMMARY": str(tmp_path / "summary.md"),
        **more,
    }


def write(tmp_path: Path, name: str, text: str) -> None:
    path = tmp_path / "work" / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def ours(comment_id: int = 5, login: str = "github-actions[bot]") -> dict[str, Any]:
    body = f"{losterror_action.MARKER}\nold"
    return {"id": comment_id, "user": {"login": login}, "body": body}


def test_comments_on_changed_files_only(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    write(tmp_path, "api/app.py", CUT_OFF)
    write(tmp_path, "api/old.py", CUT_OFF)
    github = GitHub("api/app.py")

    code = losterror_action.run(env(tmp_path, INPUT_PATH="api"), github)

    ((method, url, body),) = github.writes
    assert (code, method, url) == (0, "POST", f"repos/{REPO}/issues/7/comments")
    assert body.startswith(losterror_action.MARKER)
    assert "1 silent failure in" in body
    assert (
        "**token limit** → `api/app.py:2` → **reason dropped** → "
        "user sees half an answer" in body
    )
    assert "<details>" in body
    assert "old.py" not in body
    out = capsys.readouterr().out
    assert "::warning file=api/app.py,title=LostError LE003,line=2" in out
    assert "old.py" not in out
    assert "api/app.py:2" in (tmp_path / "summary.md").read_text(encoding="utf-8")


def test_updates_its_comment_when_fixed(tmp_path: Path) -> None:
    write(tmp_path, "app.py", "x = 1\n")
    github = GitHub("app.py", comments=[ours()])

    assert losterror_action.run(env(tmp_path), github) == 0

    ((method, url, body),) = github.writes
    assert (method, url) == ("PATCH", f"repos/{REPO}/issues/comments/5")
    assert "✅ LostError: no silent failures found in this pull request" in body


def test_no_comment_when_there_never_was_a_problem(tmp_path: Path) -> None:
    write(tmp_path, "app.py", "x = 1\n")
    github = GitHub("app.py")

    losterror_action.run(env(tmp_path), github)

    assert github.writes == []


def test_a_marker_posted_by_someone_else_is_left_alone(tmp_path: Path) -> None:
    write(tmp_path, "app.py", CUT_OFF)
    github = GitHub("app.py", comments=[ours(login="mallory")])

    losterror_action.run(env(tmp_path), github)

    assert [w[0] for w in github.writes] == ["POST"]


def test_a_changed_file_that_cannot_be_checked_is_not_called_clean(
    tmp_path: Path,
) -> None:
    write(tmp_path, "app.py", "yield delta(\n")
    github = GitHub("app.py", comments=[ours()])

    losterror_action.run(env(tmp_path), github)

    body = github.writes[0][2]
    assert "some files were not checked" in body
    assert "`app.py`: syntax error" in body
    assert "✅" not in body


@pytest.mark.parametrize("head", ["stranger/demo", None])
def test_fork_gets_summary_and_annotations_but_no_comment(
    tmp_path: Path, head: str | None, capsys: pytest.CaptureFixture[str]
) -> None:
    write(tmp_path, "app.py", CUT_OFF)
    github = GitHub("app.py")

    assert losterror_action.run(env(tmp_path, head=head), github) == 0

    assert github.writes == []
    out = capsys.readouterr().out
    assert "::warning file=app.py" in out
    assert "::notice::" in out
    assert "app.py:2" in (tmp_path / "summary.md").read_text(encoding="utf-8")


def test_a_refused_comment_does_not_fail_the_job(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    write(tmp_path, "app.py", CUT_OFF)
    github = GitHub("app.py")
    github.refuse_writes = True

    assert losterror_action.run(env(tmp_path), github) == 0

    assert "pull-requests: write" in capsys.readouterr().out


@pytest.mark.parametrize(
    ("source", "fail_on", "code"),
    [
        (CUT_OFF, "error", 0),
        (CUT_OFF, "warning", 1),
        (CUT_OFF, "never", 0),
        (SWALLOWED, "error", 1),
        (SWALLOWED, "warning", 1),
        (SWALLOWED, "never", 0),
    ],
)
def test_fail_on(tmp_path: Path, source: str, fail_on: str, code: int) -> None:
    write(tmp_path, "app.py", source)
    settings = env(tmp_path, INPUT_FAIL_ON=fail_on, INPUT_COMMENT="false")
    github = GitHub("app.py")

    assert losterror_action.run(settings, github) == code
    assert github.writes == []


def test_a_push_reports_everything_and_asks_github_nothing(tmp_path: Path) -> None:
    write(tmp_path, "app.py", SWALLOWED)
    github = GitHub()

    assert losterror_action.run(env(tmp_path, event="push"), github) == 1

    assert github.writes == []
    summary = (tmp_path / "summary.md").read_text(encoding="utf-8")
    assert "**API error** → `app.py:13`" in summary
    assert "pull request" not in summary


@pytest.mark.parametrize(
    ("settings", "message"),
    [
        ({"event": "pull_request_target"}, "pull_request_target"),
        ({"INPUT_COMMENT": "yes"}, "comment must be"),
        ({"INPUT_FAIL_ON": "errors"}, "fail-on must be"),
        ({"INPUT_PATH": ".."}, "inside the workspace"),
        ({"INPUT_PATH": "nowhere"}, "does not exist"),
    ],
)
def test_refuses(tmp_path: Path, settings: dict[str, str], message: str) -> None:
    write(tmp_path, "app.py", CUT_OFF)

    with pytest.raises(losterror_action.ActionError, match=message):
        losterror_action.run(env(tmp_path, **settings), GitHub("app.py"))


def test_a_missing_checkout_is_an_error_not_a_clean_result(tmp_path: Path) -> None:
    (tmp_path / "work").mkdir()

    with pytest.raises(losterror_action.ActionError, match="actions/checkout"):
        losterror_action.run(env(tmp_path), GitHub("app.py"))


def test_main_exits_2_and_escapes_the_reason(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    for name, value in env(tmp_path, event="pull_request_target").items():
        monkeypatch.setenv(name, value)

    with pytest.raises(SystemExit) as stopped:
        losterror_action.main()

    assert stopped.value.code == 2
    assert capsys.readouterr().out.startswith("::error title=LostError::")


def finding(path: str, *lines: str) -> Finding:
    return Finding(Location(path, 1, 1, 1, 2), "LE003", "m", Snippet(1, lines))


HOSTILE_PATH = "a`b\n::stop-commands::x, <img src=x> @octocat " + KEY + ".py"


def test_the_example_is_shown_once_per_rule() -> None:
    other = Finding(Location("s.py", 1, 1, 1, 2), "LE001", "m", Snippet(1, ("s",)))
    two = (finding("a.py", "first"), finding("b.py", "second"), other)

    body = markdown.render(ScanResult(two, (), 3))

    assert body.count("One way to fix it:") == 2  # LE001 and LE003
    assert body.count("Your code, from line 1:") == 3
    assert "first" in body
    assert "second" in body
    assert body.count("<details>") == body.count("</details>") == 3


def test_a_later_finding_without_code_has_no_empty_section() -> None:
    bare = Finding(Location("b.py", 1, 1, 1, 2), "LE003", "m")

    body = markdown.render(ScanResult((finding("a.py", "x"), bare), (), 2))

    assert body.count("<details>") == 1


@pytest.mark.parametrize(
    ("rules", "mark"),
    [(["LE003"], "⚠️"), (["LE003", "LE003"], "⚠️"), (["LE003", "LE001"], "❌")],
)
def test_the_headline_is_a_cross_only_with_an_error(
    rules: list[str], mark: str
) -> None:
    found = tuple(Finding(Location("a.py", 1, 1, 1, 2), r, "m") for r in rules)

    body = markdown.render(ScanResult(found, (), 1))

    assert body.startswith(f"### {mark} LostError: {len(rules)} silent failure")


def test_hostile_text_stays_inside_code_in_markdown() -> None:
    hostile = finding(
        HOSTILE_PATH,
        "```",
        "</details> @octocat <script>",
        "````` \u202e \x1b[31m",
    )

    body = markdown.render(ScanResult((hostile,), (), 1))

    assert KEY not in body
    assert "\u202e" not in body
    assert "\x1b" not in body
    # The snippet's fence is longer than any run of backticks in it.
    fence = "`" * 6
    start = body.index(f"{fence}python\n")
    end = body.index(f"\n{fence}\n", start)
    assert "</details> @octocat <script>" in body[start:end]
    # The path is one code span: a longer run of backticks around it.
    assert re.search(r"→ ``a`b\\n::stop-commands::x, <img [^\n]*:1`` →", body)


def test_hostile_text_cannot_add_a_workflow_command() -> None:
    line = annotate(finding(HOSTILE_PATH), HOSTILE_PATH + "\r\n::error::x%0A")

    assert "\n" not in line
    assert "\r" not in line
    assert KEY not in line
    properties = line.removeprefix("::warning ").split("::")[0]
    assert [p.split("=")[0] for p in properties.split(",")] == [
        "file",
        "title",
        "line",
        "endLine",
        "col",
        "endColumn",
    ]


def test_a_long_report_fits_in_a_comment() -> None:
    many = tuple(finding(f"{n}.py", "x" * 500) for n in range(500))

    long = "d/" * 2000 + "x.py"
    skipped = tuple(SkippedFile(long, SkipReason.TOO_LARGE) for _ in range(50))

    body = markdown.render(ScanResult(many, skipped, 500))

    assert len(body) < 65_000
    assert "d/x.py`: too large" in body
    assert "more." in body


def test_sarif(tmp_path: Path) -> None:
    (tmp_path / "my app.py").write_text(CUT_OFF, encoding="utf-8")
    (tmp_path / "bad.py").write_text("yield delta(\n", encoding="utf-8")

    done = CliRunner().invoke(app, ["scan", str(tmp_path), "--format", "sarif"])

    assert done.exit_code == 1
    document = json.loads(done.stdout)
    assert document["version"] == "2.1.0"
    (run,) = document["runs"]
    assert [r["id"] for r in run["tool"]["driver"]["rules"]] == ["LE001", "LE003"]
    (result,) = run["results"]
    assert (result["ruleId"], result["level"]) == ("LE003", "warning")
    place = result["locations"][0]["physicalLocation"]
    assert place["artifactLocation"]["uri"] == "my%20app.py"
    assert place["region"]["startLine"] == 2
    (skipped,) = run["invocations"][0]["toolExecutionNotifications"]
    assert skipped["message"]["text"] == "Not analyzed: syntax error"
