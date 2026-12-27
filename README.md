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

On a pull request it reports on the files that change, as annotations, a job
summary and one comment. [GitHub Action](https://github.com/ASHUTOSH-KUMAR-RAO/losterror/blob/main/docs/github-action.md) covers the inputs,
permissions, forks and what you see.

### What you see

Annotations, a job summary and one comment:
[what you see](https://github.com/ASHUTOSH-KUMAR-RAO/losterror/blob/main/docs/github-action.md#what-you-see).

### Permissions

`contents: read` and `pull-requests: write`:
[why, and what forks get](https://github.com/ASHUTOSH-KUMAR-RAO/losterror/blob/main/docs/github-action.md#permissions).

## Output and options

Text, JSON and SARIF, and the exit codes:
[output formats](https://github.com/ASHUTOSH-KUMAR-RAO/losterror/blob/main/docs/output-formats.md).

### Silencing a finding

`# losterror: ignore[LE003]` on or above the reported line:
[ignoring a finding](https://github.com/ASHUTOSH-KUMAR-RAO/losterror/blob/main/docs/ignoring.md).

### Secrets

Source lines are shown with known secrets masked:
[what is masked](https://github.com/ASHUTOSH-KUMAR-RAO/losterror/blob/main/docs/output-formats.md#secrets).

## Documentation

- [Install](https://github.com/ASHUTOSH-KUMAR-RAO/losterror/blob/main/docs/install.md) and [quick start](https://github.com/ASHUTOSH-KUMAR-RAO/losterror/blob/main/docs/quick-start.md)
- [Configuration](https://github.com/ASHUTOSH-KUMAR-RAO/losterror/blob/main/docs/configuration.md): leave files out, turn rules off
- [Ignoring a finding](https://github.com/ASHUTOSH-KUMAR-RAO/losterror/blob/main/docs/ignoring.md): `# losterror: ignore[LE003]`
- [Output formats](https://github.com/ASHUTOSH-KUMAR-RAO/losterror/blob/main/docs/output-formats.md): text, JSON, SARIF, exit codes and
  secret masking
- [Limits](https://github.com/ASHUTOSH-KUMAR-RAO/losterror/blob/main/docs/limits.md): what is not checked
- [Why errors stay hidden](https://github.com/ASHUTOSH-KUMAR-RAO/losterror/blob/main/docs/why.md) and [how it works](https://github.com/ASHUTOSH-KUMAR-RAO/losterror/blob/main/docs/how-it-works.md)
- Fix [cut-off answers](https://github.com/ASHUTOSH-KUMAR-RAO/losterror/blob/main/docs/fix-cut-off.md) and [swallowed errors](https://github.com/ASHUTOSH-KUMAR-RAO/losterror/blob/main/docs/fix-errors.md)
- [Command reference](https://github.com/ASHUTOSH-KUMAR-RAO/losterror/blob/main/docs/cli.md), [other CI](https://github.com/ASHUTOSH-KUMAR-RAO/losterror/blob/main/docs/other-ci.md) and [troubleshooting](https://github.com/ASHUTOSH-KUMAR-RAO/losterror/blob/main/docs/troubleshooting.md)

## Contributing

See [CONTRIBUTING](https://github.com/ASHUTOSH-KUMAR-RAO/losterror/blob/main/CONTRIBUTING.md) for how to set up and what a
pull request needs, and the
[Code of Conduct](https://github.com/ASHUTOSH-KUMAR-RAO/losterror/blob/main/CODE_OF_CONDUCT.md). Report security problems
privately, as [SECURITY](https://github.com/ASHUTOSH-KUMAR-RAO/losterror/blob/main/SECURITY.md) says. What changed in each
version is in the [changelog](https://github.com/ASHUTOSH-KUMAR-RAO/losterror/blob/main/CHANGELOG.md).

## License

[MIT](https://github.com/ASHUTOSH-KUMAR-RAO/losterror/blob/main/LICENSE)
