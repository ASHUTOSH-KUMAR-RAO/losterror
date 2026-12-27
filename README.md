# LostError

![LostError. Find the LLM errors your users never see. Beside it, a chat answer stops at "make sure that", with an orange "length" tag that is not shown to the user.](https://raw.githubusercontent.com/ASHUTOSH-KUMAR-RAO/losterror/main/.github/readme/banner.svg)

LostError reads your Python code and finds the places where an OpenAI or
Anthropic answer can be cut off or fail without your user being told.

[![CI](https://github.com/ASHUTOSH-KUMAR-RAO/losterror/actions/workflows/ci.yml/badge.svg)](https://github.com/ASHUTOSH-KUMAR-RAO/losterror/actions/workflows/ci.yml)
[![PyPI](https://img.shields.io/pypi/v/losterror)](https://pypi.org/project/losterror/)
[![Python](https://img.shields.io/pypi/pyversions/losterror)](https://pypi.org/project/losterror/)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue)](https://github.com/ASHUTOSH-KUMAR-RAO/losterror/blob/main/LICENSE)

```sh
uvx losterror scan .
```

<a name="demo"></a>

<p align="center">
  <img src="https://raw.githubusercontent.com/ASHUTOSH-KUMAR-RAO/losterror/main/.github/readme/demo.svg" width="600" alt="Terminal running uvx losterror@0.1.0 scan . on a FastAPI app. It reports warning LE003 at app.py:19, a cut-off answer that looks complete, and error LE001 at app.py:21, a swallowed error in a stream.">
</p>

## The problem

A streamed answer starts with status 200. If it stops early and your code does
not say so, your user reads half an answer and believes it is all of it.

<p align="center">
  <img src="https://raw.githubusercontent.com/ASHUTOSH-KUMAR-RAO/losterror/main/.github/readme/cut-off.svg" width="600" alt="Left, what the user sees: an answer that stops at &quot;make sure that&quot;, with no error. Right, what happened: HTTP 200 OK, finish_reason &quot;length&quot;, the code never read it, and no error was shown.">
</p>

## What it catches

| What goes wrong | What your user sees | Rule |
| --------------- | ------------------- | ---- |
| An API error in a stream is only logged | Half an answer or nothing, and no error | [LE001](https://github.com/ASHUTOSH-KUMAR-RAO/losterror/blob/main/docs/rules/LE001.md), error |
| The answer stops and nobody reads why | Half an answer that looks complete | [LE003](https://github.com/ASHUTOSH-KUMAR-RAO/losterror/blob/main/docs/rules/LE003.md), warning |
| The browser ignores the server's error event | The answer just stops | LE002, planned |

## Before and after

The bug: the error is logged and the reason the stream ended is never read.

```python
        async for chunk in stream:
            yield chunk.choices[0].delta.content or ""
    except Exception as e:
        logger.error(e)
```

The fix: tell your user in both cases.

```python
        async for chunk in stream:
            yield chunk.choices[0].delta.content or ""
            if chunk.choices[0].finish_reason == "length":
                yield "\n\n[cut off at the token limit]"
    except Exception as e:
        logger.error(e)
        yield "\n\n[the answer was interrupted]"
```

<details>
<summary>The whole app and what the scan prints</summary>

Save this as `app.py` in an empty directory:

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

With the fix above, the scan ends with
`0 findings. 0 ignored. Scanned 1 Python file, skipped 0.`

</details>

## Quick start

With [uv](https://docs.astral.sh/uv/), from your project's root, with no install
step:

```sh
uvx losterror scan .
```

Or install it with `pipx install losterror` or `pip install losterror`, then run
`losterror scan .`. It needs Python 3.11 or newer.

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

On a pull request it reports on the files that change, as annotations, a job
summary and one comment:

<a name="what-you-see"></a>

<p align="center">
  <img src="https://raw.githubusercontent.com/ASHUTOSH-KUMAR-RAO/losterror/main/.github/readme/pr-comment.png" width="600" alt="A pull request comment by github-actions: LostError found 2 silent failures. An API error at app.py:31 is swallowed, and a token limit at summary.py:16 is dropped. Each has a suggested fix.">
</p>

<a name="permissions"></a>

Keep the `actions/checkout` step: the action does not check out your code. The
[GitHub Action guide](https://github.com/ASHUTOSH-KUMAR-RAO/losterror/blob/main/docs/github-action.md) covers inputs, permissions and
forks.

## Why trust it

- **It never runs your code.** It only parses it
  ([how](https://github.com/ASHUTOSH-KUMAR-RAO/losterror/blob/main/docs/how-it-works.md#why-it-never-runs-your-code),
  [test](https://github.com/ASHUTOSH-KUMAR-RAO/losterror/blob/main/tests/test_parsers.py)).
- **The `losterror` command makes no network calls**
  ([test](https://github.com/ASHUTOSH-KUMAR-RAO/losterror/blob/main/tests/test_scan.py)). The GitHub Action calls GitHub's API to list
  changed files and write its comment
  ([code](https://github.com/ASHUTOSH-KUMAR-RAO/losterror/blob/main/action/losterror_action.py)).
- **No AI in the scanner.** Fixed rules, and no model or LLM SDK among its
  [dependencies](https://github.com/ASHUTOSH-KUMAR-RAO/losterror/blob/main/pyproject.toml).
- **No account and no API key**
  ([how it works](https://github.com/ASHUTOSH-KUMAR-RAO/losterror/blob/main/docs/how-it-works.md)).
- **Signed releases.** PyPI shows
  [attestations](https://pypi.org/project/losterror/0.1.0/#losterror-0.1.0-py3-none-any.whl)
  for files built by the
  [release workflow](https://github.com/ASHUTOSH-KUMAR-RAO/losterror/blob/main/.github/workflows/release.yml).

<a name="status"></a>

## Limits

This is early development: two rules, Python only.

- **Python only.** JavaScript and TypeScript are not analyzed yet.
- **Only streaming code.** An answer collected and returned as one value is not
  checked.
- **LE001 needs FastAPI's** `StreamingResponse` or `EventSourceResponse`, with
  the generator and the client visible in the same file.
- **LE003 does not know the OpenAI Responses API** or wrappers such as LangChain
  and LiteLLM.
- **One file at a time.** A clean result does not mean there are no silent
  failures.

Each rule's page lists what it does not find yet:
[LE001](https://github.com/ASHUTOSH-KUMAR-RAO/losterror/blob/main/docs/rules/LE001.md#not-found-yet),
[LE003](https://github.com/ASHUTOSH-KUMAR-RAO/losterror/blob/main/docs/rules/LE003.md#not-found-yet). Found a wrong or a missing
report? [Open an issue](https://github.com/ASHUTOSH-KUMAR-RAO/losterror/issues/new/choose).

<a name="output-and-options"></a>
<a name="silencing-a-finding"></a>
<a name="secrets"></a>

## Documentation

| To | Read |
| -- | ---- |
| Get started | [Install](https://github.com/ASHUTOSH-KUMAR-RAO/losterror/blob/main/docs/install.md), [quick start](https://github.com/ASHUTOSH-KUMAR-RAO/losterror/blob/main/docs/quick-start.md) |
| Fix a finding | [Cut-off answers](https://github.com/ASHUTOSH-KUMAR-RAO/losterror/blob/main/docs/fix-cut-off.md), [swallowed errors](https://github.com/ASHUTOSH-KUMAR-RAO/losterror/blob/main/docs/fix-errors.md) |
| Leave out files or rules | [Configuration](https://github.com/ASHUTOSH-KUMAR-RAO/losterror/blob/main/docs/configuration.md) |
| Silence one finding | [`# losterror: ignore[LE003]`](https://github.com/ASHUTOSH-KUMAR-RAO/losterror/blob/main/docs/ignoring.md) |
| Get JSON or SARIF, exit codes | [Output formats](https://github.com/ASHUTOSH-KUMAR-RAO/losterror/blob/main/docs/output-formats.md) |
| Know what is masked | [Secrets](https://github.com/ASHUTOSH-KUMAR-RAO/losterror/blob/main/docs/output-formats.md#secrets) |
| Use other CI | [Other CI](https://github.com/ASHUTOSH-KUMAR-RAO/losterror/blob/main/docs/other-ci.md), [command reference](https://github.com/ASHUTOSH-KUMAR-RAO/losterror/blob/main/docs/cli.md) |
| Understand it | [Why errors stay hidden](https://github.com/ASHUTOSH-KUMAR-RAO/losterror/blob/main/docs/why.md), [how it works](https://github.com/ASHUTOSH-KUMAR-RAO/losterror/blob/main/docs/how-it-works.md), [limits](https://github.com/ASHUTOSH-KUMAR-RAO/losterror/blob/main/docs/limits.md) |
| Solve a problem | [Troubleshooting](https://github.com/ASHUTOSH-KUMAR-RAO/losterror/blob/main/docs/troubleshooting.md) |

## Contributing

[CONTRIBUTING](https://github.com/ASHUTOSH-KUMAR-RAO/losterror/blob/main/CONTRIBUTING.md) says how to set up, and the
[Code of Conduct](https://github.com/ASHUTOSH-KUMAR-RAO/losterror/blob/main/CODE_OF_CONDUCT.md) applies. Changes are in the
[changelog](https://github.com/ASHUTOSH-KUMAR-RAO/losterror/blob/main/CHANGELOG.md).

## Security

Report problems privately, as [SECURITY](https://github.com/ASHUTOSH-KUMAR-RAO/losterror/blob/main/SECURITY.md) says.

## License

[MIT](https://github.com/ASHUTOSH-KUMAR-RAO/losterror/blob/main/LICENSE)

If LostError helped you, a star helps other people find it.
