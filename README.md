# LostError

Find the LLM errors your users never see.

[![CI](https://github.com/ASHUTOSH-KUMAR-RAO/losterror/actions/workflows/ci.yml/badge.svg)](https://github.com/ASHUTOSH-KUMAR-RAO/losterror/actions/workflows/ci.yml)
[![PyPI](https://img.shields.io/pypi/v/losterror)](https://pypi.org/project/losterror/)

LLM apps often fail quietly. An API error is caught and ignored, or an answer is
cut off at the token limit, and the user sees an empty or partial reply as if
nothing went wrong. LostError is a static analyzer that finds these in Python
code that uses the OpenAI or Anthropic SDK.

## Status

**Early development:** two rules, Python only.

## Demo

This app has both problems. Save it as `app.py` in an empty directory:

```python
import logging

from fastapi import FastAPI
from fastapi.responses import StreamingResponse
from openai import AsyncOpenAI

app = FastAPI()
client = AsyncOpenAI()
logger = logging.getLogger(__name__)


async def answer(question: str):
    try:
        stream = await client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[{"role": "user", "content": question}],
            stream=True,
        )
        async for chunk in stream:
            yield chunk.choices[0].delta.content or ""
    except Exception as e:
        logger.error(e)


@app.post("/chat")
async def chat(question: str):
    return StreamingResponse(answer(question))
```

```sh
uvx losterror@0.1.0 scan .
```

```
warning LE003 app.py:19
If the model hits its token limit, your user gets half an answer that looks complete

  18 │     )
> 19 │     async for chunk in stream:
  20 │         yield chunk.choices[0].delta.content or ""
  21 │ except Exception as e:
  22 │     logger.error(e)

Fix: Check finish_reason or stop_reason and tell the caller it was cut off.
Docs: https://github.com/ASHUTOSH-KUMAR-RAO/losterror/blob/main/docs/rules/LE003.md

error LE001 app.py:21
OpenAI/Anthropic error is swallowed in a stream; the client is not told

  20 │             yield chunk.choices[0].delta.content or ""
> 21 │     except Exception as e:
  22 │         logger.error(e)
  23 │
  24 │
  25 │ @app.post("/chat")

Fix: Send the client an error event from the handler, or re-raise.
Docs: https://github.com/ASHUTOSH-KUMAR-RAO/losterror/blob/main/docs/rules/LE001.md

✗ 2 findings in 1 file: 1 error, 1 warning (LE001: 1, LE003: 1). 0 ignored. Scanned 1 Python file,
skipped 0.
```

To fix it, check `finish_reason` after the `yield` inside the loop, and tell the
caller from the `except` block:

```python
            yield chunk.choices[0].delta.content or ""
            if chunk.choices[0].finish_reason == "length":
                yield "\n\n[cut off at the token limit]"
    except Exception as e:
        logger.error(e)
        yield "\n\n[the answer was interrupted]"
```

The scan of the fixed file ends with
`0 findings. 0 ignored. Scanned 1 Python file, skipped 0.`

## Quick start

With [uv](https://docs.astral.sh/uv/), from your project's root, with no install
step:

```sh
uvx losterror scan .
```

Or install it with `pipx install losterror` or `pip install losterror`, then run
`losterror scan .`. It needs Python 3.11 or newer. It only parses your code: it
never runs or imports it, and the `losterror` command makes no network calls.

## What it catches

| Rule | Severity | Finds |
| ---- | -------- | ----- |
| [LE001](https://github.com/ASHUTOSH-KUMAR-RAO/losterror/blob/main/docs/rules/LE001.md) | error | An OpenAI or Anthropic error swallowed inside a FastAPI stream |
| [LE003](https://github.com/ASHUTOSH-KUMAR-RAO/losterror/blob/main/docs/rules/LE003.md) | warning | LLM text streamed to the caller without checking why it stopped, so a cut-off answer looks complete |

## Limits

- **Python only.** JavaScript and TypeScript are not analyzed yet.
- **Only streaming code.** An answer collected and returned as one value is not
  checked.
- **LE001 needs FastAPI's** `StreamingResponse` or `EventSourceResponse`, with
  the generator and the client visible in the same file.
- **LE003 does not know the OpenAI Responses API** or wrappers such as LangChain
  and LiteLLM.
- **One file at a time.** A rule reports only what it can show from that file,
  so a clean result does not mean there are no silent failures.

Each rule's page lists what it does not find yet:
[LE001](https://github.com/ASHUTOSH-KUMAR-RAO/losterror/blob/main/docs/rules/LE001.md#not-found-yet),
[LE003](https://github.com/ASHUTOSH-KUMAR-RAO/losterror/blob/main/docs/rules/LE003.md#not-found-yet). Found a wrong or a
missing report?
[Open an issue](https://github.com/ASHUTOSH-KUMAR-RAO/losterror/issues/new/choose).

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

The action does not check out your code, so keep the `actions/checkout` step.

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

## Output and options

Colour is used on a terminal and left out in pipes or when `NO_COLOR` is set.
For scripts, `--format json` prints [a versioned JSON document](https://github.com/ASHUTOSH-KUMAR-RAO/losterror/blob/main/docs/json-output.md).
`--format sarif` prints SARIF 2.1.0 with paths relative to the scanned directory,
so scan the repository root if you upload it to GitHub code scanning.

Exit codes: `0` no findings, `1` findings of either severity, `2` the scan could
not run.

Files that cannot be parsed are listed as skipped and do not change the exit
code. A file is parsed only if its text spells what a rule needs, such as
`yield` and `delta`. The rest count as scanned and are shown as "not parsed": no
rule could match them, and a syntax error in one is not reported. Each file has a
time limit of 5 seconds for its whole analysis, after which it is listed as
timed out. To change it, set `parse_timeout_seconds` (the name predates the wider
limit).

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

## Contributing

See [CONTRIBUTING](https://github.com/ASHUTOSH-KUMAR-RAO/losterror/blob/main/CONTRIBUTING.md) for how to set up and what a
pull request needs, and the
[Code of Conduct](https://github.com/ASHUTOSH-KUMAR-RAO/losterror/blob/main/CODE_OF_CONDUCT.md). Report security problems
privately, as [SECURITY](https://github.com/ASHUTOSH-KUMAR-RAO/losterror/blob/main/SECURITY.md) says. What changed in each
version is in the [changelog](https://github.com/ASHUTOSH-KUMAR-RAO/losterror/blob/main/CHANGELOG.md).

## License

[MIT](https://github.com/ASHUTOSH-KUMAR-RAO/losterror/blob/main/LICENSE)
