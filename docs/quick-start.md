# Quick start

One scan, one finding and its fix.

## Write a file with a bug

Save this as `app.py` in an empty directory. It streams an answer to the caller
and never asks why the stream ended.

```python
from openai import OpenAI

client = OpenAI()


def answer(question: str):
    stream = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[{"role": "user", "content": question}],
        stream=True,
    )
    for chunk in stream:
        yield chunk.choices[0].delta.content or ""
```

## Scan it

```sh
uvx losterror scan .
```

```
warning LE003 app.py:12
If the model hits its token limit, your user gets half an answer that looks complete

  11 │ )
> 12 │ for chunk in stream:
  13 │     yield chunk.choices[0].delta.content or ""

Fix: Check finish_reason or stop_reason and tell the caller it was cut off.
Docs: https://github.com/ASHUTOSH-KUMAR-RAO/losterror/blob/main/docs/rules/LE003.md

✗ 1 finding in 1 file: 1 warning (LE003: 1). 0 ignored. Scanned 1 Python file, skipped 0.
```

The command exits with code `1` when it finds something.

## Fix it

Add two lines inside the loop, after the `yield`:

```python
        if chunk.choices[0].finish_reason == "length":
            yield "\n\n[cut off at the token limit]"
```

Scan again. The command exits with code `0`:

```
✓ 0 findings. 0 ignored. Scanned 1 Python file, skipped 0.
```

> [!NOTE]
> A clean result means no rule matched. It does not mean there are no silent
> failures: see the [limits](limits.md).

## Next

- [Rules](rules/README.md): everything LostError reports.
- [GitHub Action](github-action.md): run it on every pull request.
