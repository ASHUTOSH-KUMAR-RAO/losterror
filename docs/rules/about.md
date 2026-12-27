# About the rules

## At a glance

| Rule | Severity | SDKs | What it needs to see | Status |
| ---- | -------- | ---- | -------------------- | ------ |
| [LE001](LE001.md) | error | OpenAI, Anthropic | A FastAPI stream, its generator and its client in one file, and an `except` that only logs or ignores | In 0.1.0 |
| [LE003](LE003.md) | warning | OpenAI Chat Completions, Anthropic | A loop that yields answer text, and no read of the finish or stop reason | In 0.1.0 |
| LE002 | not set | not set | An error event the server sends and the React client has no handler for | Planned |

LostError reads Python only. [Limits](../limits.md) says what is left out.

## See it run

Each file below was saved as `app.py` and scanned with losterror 0.1.1.

### LE001: the error that stays in the log

```python
import logging

from fastapi import FastAPI
from fastapi.responses import StreamingResponse
from openai import AsyncOpenAI

app = FastAPI()
client = AsyncOpenAI()


async def answer():
    try:
        stream = await client.chat.completions.create(
            model="gpt-4o-mini", messages=[], stream=True
        )
        async for chunk in stream:
            yield chunk.choices[0].delta.content or ""
            if chunk.choices[0].finish_reason == "length":
                yield "[cut off]"
    except Exception:
        logging.exception("stream failed")


@app.post("/chat")
def chat():
    return StreamingResponse(answer())
```

```
error LE001 app.py:20
OpenAI/Anthropic error is swallowed in a stream; the client is not told

  19 │                 yield "[cut off]"
> 20 │     except Exception:
  21 │         logging.exception("stream failed")
  22 │
  23 │
  24 │ @app.post("/chat")

Fix: Send the client an error event from the handler, or re-raise.
Docs: https://github.com/ASHUTOSH-KUMAR-RAO/losterror/blob/main/docs/rules/LE001.md

✗ 1 finding in 1 file: 1 error (LE001: 1). 0 ignored. Scanned 1 Python file, skipped 0.
```

### LE003: the answer that only looks finished

```python
from openai import OpenAI

client = OpenAI()


def answer(messages):
    stream = client.chat.completions.create(
        model="gpt-4o-mini", messages=messages, stream=True
    )
    for chunk in stream:
        yield chunk.choices[0].delta.content or ""
```

```
warning LE003 app.py:10
If the model hits its token limit, your user gets half an answer that looks complete

   9 │ )
> 10 │ for chunk in stream:
  11 │     yield chunk.choices[0].delta.content or ""

Fix: Check finish_reason or stop_reason and tell the caller it was cut off.
Docs: https://github.com/ASHUTOSH-KUMAR-RAO/losterror/blob/main/docs/rules/LE003.md

✗ 1 finding in 1 file: 1 warning (LE003: 1). 0 ignored. Scanned 1 Python file, skipped 0.
```

## Which failure is caught by what

"Yes" means the rule can report it, under the conditions on its page.

| What goes wrong | Caught today | By |
| --------------- | ------------ | -- |
| The answer hits the token limit and the reason is never read | Yes | [LE003](LE003.md) |
| A content filter ends the answer and the reason is never read | Yes | [LE003](LE003.md) |
| The provider fails mid-stream and `except` only logs it | Yes | [LE001](LE001.md) |
| The connection drops or times out and `except` only logs it | Yes | [LE001](LE001.md) |
| The call fails before the first piece, inside the stream, and `except` only logs it | Yes | [LE001](LE001.md) |
| The reason is read and then ignored | No | none |
| The answer is not streamed and is cut off | No | none |
| `except` only logs, and the SDK call is in a helper | No | none |
| The error is not caught and the connection breaks | No | none |
| A stream from the OpenAI Responses API is cut off | No | none |
| A stream through LangChain is cut off | No | none |
| The server sends an error event and no client code handles it | No | LE002, planned |

## Error and warning

- **Error (LE001).** Something failed, your code caught it, and the user is not
  told.
- **Warning (LE003).** Nothing has to fail. If the answer is cut off, the user
  cannot tell.

The command exits with `1` for either. The [GitHub Action](../github-action.md)
lets you choose what fails the job with `fail-on`, which is `error` unless you
set it.

| Result of the scan | Exit code | `fail-on: error` | `fail-on: warning` | `fail-on: never` |
| ------------------ | --------- | ---------------- | ------------------ | ---------------- |
| No findings | `0` | passes | passes | passes |
| Warnings only | `1` | passes | fails | passes |
| At least one error | `1` | fails | fails | passes |
| The scan cannot run | `2` | fails | fails | fails |

## How a rule decides

1. **Code.** A file is parsed into a syntax tree. It is never run or imported.
2. **Facts.** Plain yes-or-no facts are taken from the tree. A rule sees only
   these.
3. **Finding.** A rule reports a place only when every fact it needs holds.

| Rule | Reports when | Stays quiet when |
| ---- | ------------ | ---------------- |
| LE001 | The handler only logs, and the `try` yields or the handler returns | Something that runs later might still tell the client |
| LE003 | The loop yields answer text and no finish or stop reason is read | A whole chunk or message is passed on, or the file is a test |

LostError would rather miss a bug than raise a false alarm: a report you have to
double-check every time soon gets ignored. So when another file, or the running
program, could change the answer, it says nothing. A clean result does not mean
there are no silent failures. [How it works](../how-it-works.md) has every step.

## When you disagree

- **Ignore one line.** Add `# losterror: ignore[LE001]` to the reported line.
  [Ignoring a finding](../ignoring.md).
- **Turn a rule off.** Set `disable = ["LE003"]` for the project.
  [Configuration](../configuration.md).
- **Report a wrong finding.** Code that is fine but was reported:
  [open a false positive](https://github.com/ASHUTOSH-KUMAR-RAO/losterror/issues/new?template=false_positive.yml).
- **Report a missed bug.** A silent failure it did not see:
  [open a missed bug](https://github.com/ASHUTOSH-KUMAR-RAO/losterror/issues/new?template=missed_bug.yml).
- **Suggest a rule.** Describe the failure and the code that causes it:
  [open a feature request](https://github.com/ASHUTOSH-KUMAR-RAO/losterror/issues/new?template=feature_request.yml).
