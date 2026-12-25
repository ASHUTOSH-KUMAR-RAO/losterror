# LostError

Find the LLM errors your users never see.

## The problem

LLM apps often fail quietly. An API error is caught and ignored, a stream stops
halfway, or a response is cut off at the token limit, and the user sees an empty
or partial answer as if nothing went wrong.

## Status

**Early development.** `losterror scan` works, with two rules for Python. It
is not published to PyPI.

```sh
uv run losterror scan path/to/project
```

```
error LE003 app/chat.py:9
LLM text is streamed without a stop reason check; a cut-off answer looks done
   7 │ async def generate():
   8 │     stream = await client.chat.completions.create(model=MODEL, stream=True)
>  9 │     async for chunk in stream:
  10 │         yield chunk.choices[0].delta.content or ""
Fix: Check finish_reason or stop_reason and tell the caller it was cut off.
Docs: https://github.com/ASHUTOSH-KUMAR-RAO/losterror/blob/main/docs/rules/LE003.md

✗ 1 finding in 1 file (LE003: 1). 0 ignored. Scanned 12 Python files, skipped 0.
```

Colour is used on a terminal and left out in pipes or when `NO_COLOR` is set.
For scripts, `--format json` prints [a versioned JSON document](docs/json-output.md).

| Rule | Finds |
| ---- | ----- |
| [LE001](docs/rules/LE001.md) | An OpenAI or Anthropic error swallowed inside a FastAPI stream |
| [LE003](docs/rules/LE003.md) | LLM text streamed to the caller without checking why it stopped, so a cut-off answer looks complete |

Exit codes: `0` no findings, `1` findings, `2` the scan could not run.

### Silencing a finding

Put a comment on the reported line or on the line above it. The summary counts
what was ignored.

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
values given to names such as `password`, `token` or `api_key`. Masking works on
patterns, so a secret of an unknown shape under an ordinary name is not found.
Check the output before you share it.

LostError only parses your code. It never runs or imports it, and makes no
network calls.

Each rule reports only what it can prove from a single file, so a clean result
does not mean there are no silent failures. See what
[LE001](docs/rules/LE001.md#not-found-yet) and
[LE003](docs/rules/LE003.md#not-found-yet) do not find yet. Files that
cannot be parsed are listed as skipped and do not change the exit code.

## Planned

None of this exists yet:

- More rules
- Support for React/Next.js frontends
- A GitHub Action

## Development

Needs Python 3.11 or newer and [uv](https://docs.astral.sh/uv/).

```sh
git clone https://github.com/ASHUTOSH-KUMAR-RAO/losterror
cd losterror
uv sync
uv run pre-commit install
uv run losterror --version
```

The commands for checking your changes are in [CLAUDE.md](CLAUDE.md).

## License

[MIT](LICENSE)
