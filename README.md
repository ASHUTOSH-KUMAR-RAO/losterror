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
For scripts, `--format json` prints [a versioned JSON document](docs/json-output.md).

| Rule | Severity | Finds |
| ---- | -------- | ----- |
| [LE001](docs/rules/LE001.md) | error | An OpenAI or Anthropic error swallowed inside a FastAPI stream |
| [LE003](docs/rules/LE003.md) | warning | LLM text streamed to the caller without checking why it stopped, so a cut-off answer looks complete |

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

LostError only parses your code. It never runs or imports it, and makes no
network calls.

Each rule reports only what it can prove from a single file, so a clean result
does not mean there are no silent failures. See what
[LE001](docs/rules/LE001.md#not-found-yet) and
[LE003](docs/rules/LE003.md#not-found-yet) do not find yet. Files that
cannot be parsed are listed as skipped and do not change the exit code.

A file is parsed only if its text spells what a rule needs, such as `yield` and
`delta`. The rest count as scanned and are shown as "not parsed": no rule could
match them, and a syntax error in one is not reported. Each file has a time
limit of 5 seconds for its whole analysis, after which it is listed as timed
out. To change it, set `parse_timeout_seconds` (the name predates the wider
limit).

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
