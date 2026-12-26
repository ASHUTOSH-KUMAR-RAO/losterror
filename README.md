# LostError

Find the LLM errors your users never see.

## The problem

LLM apps often fail quietly. An API error is caught and ignored, a stream stops
halfway, or a response is cut off at the token limit, and the user sees an empty
or partial answer as if nothing went wrong.

## Status

**Early development.** `losterror scan` works, with two rules for Python. A [GitHub Action](https://github.com/ASHUTOSH-KUMAR-RAO/losterror#github-action) runs it on pull
requests.

## Install

With [uv](https://docs.astral.sh/uv/), from version 0.1.0 on, with no install
step:

```sh
uvx losterror scan .
```

Or install it with `pipx install losterror` or `pip install losterror`. It needs
Python 3.11 or newer. If [PyPI](https://pypi.org/project/losterror/) has no
release yet, run it from a clone as shown under
[Development](https://github.com/ASHUTOSH-KUMAR-RAO/losterror#development). What changed in each version is in the
[changelog](https://github.com/ASHUTOSH-KUMAR-RAO/losterror/blob/main/CHANGELOG.md).

## Usage

```sh
losterror scan path/to/project
```

```
warning LE003 app/chat.py:9
If the model hits its token limit, your user gets half an answer that looks complete

   8 │ stream = await client.chat.completions.create(model=MODEL, stream=True)
>  9 │ async for chunk in stream:
  10 │     yield chunk.choices[0].delta.content or ""

Fix: Check finish_reason or stop_reason and tell the caller it was cut off.
Docs: https://github.com/ASHUTOSH-KUMAR-RAO/losterror/blob/main/docs/rules/LE003.md

✗ 1 finding in 1 file: 1 warning (LE003: 1). 0 ignored. Scanned 12 Python files (9 not parsed), skipped 0.
```

Colour is used on a terminal and left out in pipes or when `NO_COLOR` is set.
For scripts, `--format json` prints [a versioned JSON document](https://github.com/ASHUTOSH-KUMAR-RAO/losterror/blob/main/docs/json-output.md).
`--format sarif` prints SARIF 2.1.0 with paths relative to the scanned directory,
so scan the repository root if you upload it to GitHub code scanning.

| Rule | Severity | Finds |
| ---- | -------- | ----- |
| [LE001](https://github.com/ASHUTOSH-KUMAR-RAO/losterror/blob/main/docs/rules/LE001.md) | error | An OpenAI or Anthropic error swallowed inside a FastAPI stream |
| [LE003](https://github.com/ASHUTOSH-KUMAR-RAO/losterror/blob/main/docs/rules/LE003.md) | warning | LLM text streamed to the caller without checking why it stopped, so a cut-off answer looks complete |

Exit codes: `0` no findings, `1` findings of either severity, `2` the scan could
not run.

### Silencing a finding

Put a comment at the end of the reported line, or on a line of its own just
above it. A comment at the end of a line of code covers that line only. The
summary counts what was ignored, and an unknown rule ID in a comment is warned
about on standard error.

```python
# losterror: ignore
# losterror: ignore[LE003]
```

To turn a rule off for a project, set it in `losterror.toml`, or under
`[tool.losterror]` in `pyproject.toml`. An unknown rule ID is an error.

```toml
disable = ["LE001"]
```

### Secrets

Source lines are shown with secrets replaced by `****`: keys with a known shape
(OpenAI, Anthropic, AWS, Google, GitHub, GitLab, Slack, Stripe and others),
JWTs, private key blocks, `Bearer` and `Basic` values, passwords in URLs, and
values given to names such as `password`, `token` or `api_key`, including every
part of a value that is joined together. Masking works on
patterns, so a secret of an unknown shape under an ordinary name is not found.
Check the output before you share it.

LostError only parses your code. It never runs or imports it, and the
`losterror` command makes no network calls.

Each rule reports only what it can prove from a single file, so a clean result
does not mean there are no silent failures. See what
[LE001](https://github.com/ASHUTOSH-KUMAR-RAO/losterror/blob/main/docs/rules/LE001.md#not-found-yet) and
[LE003](https://github.com/ASHUTOSH-KUMAR-RAO/losterror/blob/main/docs/rules/LE003.md#not-found-yet) do not find yet. Files that
cannot be parsed are listed as skipped and do not change the exit code.

A file is parsed only if its text spells what a rule needs, such as `yield` and
`delta`. The rest count as scanned and are shown as "not parsed": no rule could
match them, and a syntax error in one is not reported. Each file has a time
limit of 5 seconds for its whole analysis, after which it is listed as timed
out. To change it, set `parse_timeout_seconds` (the name predates the wider
limit).

## GitHub Action

Add `.github/workflows/losterror.yml`:

```yaml
name: LostError
on: pull_request

permissions:
  contents: read
  pull-requests: write

concurrency:
  group: losterror-${{ github.event.pull_request.number }}
  cancel-in-progress: true

jobs:
  losterror:
    runs-on: ubuntu-latest
    timeout-minutes: 5
    steps:
      - uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1 # v7.0.1
        with:
          persist-credentials: false
      - uses: ASHUTOSH-KUMAR-RAO/losterror@v0
```

Until the `v0` tag is published, use a full commit SHA in its place. The action
does not check out your code, so keep the `actions/checkout` step.

| Input | Default | Meaning |
| ----- | ------- | ------- |
| `path` | `.` | Directory or file to scan, inside the repository |
| `comment` | `true` | Keep a comment on the pull request |
| `fail-on` | `error` | Fail the job on `error` findings, on `warning` or worse, or `never` |

A scan that cannot run fails the job whatever `fail-on` says.

### What you see

On a pull request, only findings in files it changes are reported, as line
annotations, a job summary and one comment. The comment is updated on every
push and says so when nothing is left. A pull request that never had a finding
gets no comment. A changed file that could not be checked, such as one with a
syntax error, is listed, and the comment does not call the result clean.

On other events, such as `push`, the whole `path` is reported and there is no
comment. GitHub shows at most 10 error and 10 warning annotations for a step;
the job summary and comment hold many more, and say how many did not fit.

### Permissions

| Permission | Why |
| ---------- | --- |
| `contents: read` | Check out the code |
| `pull-requests: write` | List the changed files and write the comment |

With `comment: false`, `pull-requests: read` is enough.

A pull request from a fork gets a read-only token, so there is no comment: read
the annotations and the job summary. Do not switch to `pull_request_target` to
get one. It gives code from a stranger a write token, and the action refuses to
run on it. If the comment cannot be written for another reason, the job warns
and does not fail for it.

LostError uses the token to list the changed files and to write the comment,
and `astral-sh/setup-uv` uses it to download uv. Secrets are masked and scanned text is escaped there, as in the
command's output.

A pull request can silence the check, with an ignore comment or by changing
`losterror.toml` or `[tool.losterror]`. Review those changes like any other.

## Planned

None of this exists yet:

- More rules
- Support for React/Next.js frontends

## Development

Needs Python 3.11 or newer and [uv](https://docs.astral.sh/uv/).

```sh
git clone https://github.com/ASHUTOSH-KUMAR-RAO/losterror
cd losterror
uv sync
uv run pre-commit install
uv run losterror --version
uv run losterror scan path/to/project
```

The commands for checking your changes are in [CLAUDE.md](https://github.com/ASHUTOSH-KUMAR-RAO/losterror/blob/main/CLAUDE.md).

## License

[MIT](https://github.com/ASHUTOSH-KUMAR-RAO/losterror/blob/main/LICENSE)
