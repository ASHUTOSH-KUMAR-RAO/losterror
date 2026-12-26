"""Run LostError in GitHub Actions. Used by ../action.yml.

This is the only part of LostError that talks to a network: it asks GitHub which
files a pull request changes and writes one comment, both through ``gh``.
"""

import json
import os
import subprocess
import sys
from collections.abc import Callable, Mapping
from dataclasses import replace
from importlib.metadata import version
from pathlib import Path
from typing import Any

from losterror.core.config import ConfigError
from losterror.core.models import RULES, ScanResult, Severity
from losterror.core.secrets import clean
from losterror.engine.scan import scan
from losterror.reporters import markdown
from losterror.reporters.annotations import annotate, command

# Finds our comment again. Only the workflow's own bot is trusted to have it.
MARKER = "<!-- losterror-action -->"
_BOT = "github-actions[bot]"
# GitHub lists no more files than this for one pull request.
_MAX_FILES = 3000

# (arguments of ``gh api``, JSON body to send) -> parsed JSON answer
Api = Callable[[list[str], object], Any]


class ActionError(Exception):
    """The scan could not be done."""


def gh_api(arguments: list[str], body: object = None) -> Any:
    extra = [] if body is None else ["--input", "-"]
    done = subprocess.run(  # noqa: S603 - no shell, and no scanned text in the arguments
        ["gh", "api", *arguments, *extra],  # noqa: S607
        input=None if body is None else json.dumps(body),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="surrogateescape",
        timeout=60,
    )
    if done.returncode:
        raise ActionError(f"GitHub API: {done.stderr.strip()}")
    return json.loads(done.stdout)


def _pages(api: Api, url: str) -> list[dict[str, Any]]:
    pages = api(["--paginate", "--slurp", url], None)
    return [item for page in pages for item in page]


def run(env: Mapping[str, str], api: Api = gh_api) -> int:
    name = env.get("GITHUB_EVENT_NAME", "")
    if name == "pull_request_target":
        raise ActionError(
            "pull_request_target is not supported: it gives code from a fork a "
            "write token. Use pull_request."
        )
    comment = env.get("INPUT_COMMENT", "true").strip().lower()
    fail_on = env.get("INPUT_FAIL_ON", "error").strip().lower()
    if comment not in ("true", "false"):
        raise ActionError("comment must be true or false")
    if fail_on not in ("error", "warning", "never"):
        raise ActionError("fail-on must be error, warning or never")

    workspace = Path(env["GITHUB_WORKSPACE"]).resolve()
    root = (workspace / env.get("INPUT_PATH", ".")).resolve()
    # A symlink in a pull request must not lead the scan out of the checkout.
    if not root.is_relative_to(workspace):
        raise ActionError("path must be inside the workspace")
    if not root.exists():
        raise ActionError("path does not exist. Did you run actions/checkout first?")
    base = root if root.is_dir() else root.parent

    event = json.loads(Path(env["GITHUB_EVENT_PATH"]).read_text(encoding="utf-8"))
    pull = event.get("pull_request") if name == "pull_request" else None
    repository = env["GITHUB_REPOSITORY"]

    def in_repo(path: str) -> str:
        return (base / path).relative_to(workspace).as_posix()

    result = scan(root)
    if pull:
        files = _pages(
            api, f"repos/{repository}/pulls/{pull['number']}/files?per_page=100"
        )
        if len(files) >= _MAX_FILES:
            print(
                command(
                    "warning",
                    f"GitHub lists only {_MAX_FILES} changed files; the rest of "
                    "this pull request was not checked.",
                )
            )
        changed = {f["filename"] for f in files if f["status"] != "removed"}
        # Without a checkout every file is missing and the result looks clean.
        for path in changed:
            file = workspace / path
            under = file == root or root in file.parents
            if under and path.endswith(".py") and not os.path.lexists(file):
                raise ActionError(
                    f"{clean(path)} is changed but not checked out. "
                    "Run actions/checkout first."
                )
        result = replace(
            result,
            findings=tuple(
                f for f in result.findings if in_repo(f.location.path) in changed
            ),
            skipped=tuple(s for s in result.skipped if in_repo(s.path) in changed),
        )

    for warning in result.warnings:
        print(command("warning", clean(warning)))
    for finding in result.findings:
        print(annotate(finding, in_repo(finding.location.path)))
    for skipped in result.skipped:
        print(
            command(
                "warning",
                f"Not checked: {clean(in_repo(skipped.path))} ({skipped.reason})",
            )
        )
    print(
        f"LostError {version('losterror')}: {len(result.findings)} finding(s), "
        f"{len(result.skipped)} file(s) not checked."
    )

    body = markdown.render(_in_repo_paths(result, in_repo), pull_request=bool(pull))
    if summary := env.get("GITHUB_STEP_SUMMARY"):
        with open(summary, "a", encoding="utf-8") as file_:
            file_.write(body)

    if pull and comment == "true":
        head = (pull["head"].get("repo") or {}).get("full_name")
        if head != repository:
            print(
                command(
                    "notice",
                    "Pull request from a fork: the token is read-only, so no "
                    "comment. See the job summary.",
                )
            )
        else:
            _comment(api, repository, pull["number"], result, body)

    failing = {
        "error": {Severity.ERROR},
        "warning": set(Severity),
        "never": set(),
    }[fail_on]
    return int(any(RULES[f.rule].severity in failing for f in result.findings))


def _in_repo_paths(result: ScanResult, in_repo: Callable[[str], str]) -> ScanResult:
    """Name files as the pull request does, not relative to ``path``."""
    return replace(
        result,
        findings=tuple(
            replace(f, location=replace(f.location, path=in_repo(f.location.path)))
            for f in result.findings
        ),
        skipped=tuple(replace(s, path=in_repo(s.path)) for s in result.skipped),
    )


def _comment(
    api: Api, repository: str, number: int, result: ScanResult, body: str
) -> None:
    """Create or update the one comment. A failure here never fails the job."""
    issues = f"repos/{repository}/issues"
    try:
        ours = next(
            (
                c
                for c in _pages(api, f"{issues}/{number}/comments?per_page=100")
                if (c.get("user") or {}).get("login") == _BOT
                and (c.get("body") or "").startswith(MARKER)
            ),
            None,
        )
        text = {"body": f"{MARKER}\n{body}"}
        if ours:
            api(["--method", "PATCH", f"{issues}/comments/{ours['id']}"], text)
        elif result.findings or result.skipped:
            # A pull request that never had a problem gets no comment.
            api(["--method", "POST", f"{issues}/{number}/comments"], text)
    except (ActionError, OSError, subprocess.TimeoutExpired) as error:
        print(
            command(
                "warning",
                "Could not write the pull request comment. It needs the "
                f"pull-requests: write permission. {clean(str(error))}",
            )
        )


def main() -> None:
    try:
        code = run(os.environ)
    except (ActionError, ConfigError, OSError, subprocess.TimeoutExpired) as error:
        print(command("error", clean(str(error)), title="LostError"))
        code = 2
    except Exception as error:
        # An uncaught error would exit 1, which means "findings".
        message = f"internal error: {clean(repr(error))}"
        print(command("error", message, title="LostError"))
        code = 2
    sys.exit(code)


if __name__ == "__main__":
    main()
