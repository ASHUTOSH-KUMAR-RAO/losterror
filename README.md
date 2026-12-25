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
app/chat.py:9: LE003 LLM text is streamed without a stop reason check; a cut-off answer looks done
app/chat.py:14: LE001 OpenAI/Anthropic error is swallowed in a stream; the client is not told

2 findings. Scanned 12 Python files, skipped 0.
```

| Rule | Finds |
| ---- | ----- |
| [LE001](docs/rules/LE001.md) | An OpenAI or Anthropic error swallowed inside a FastAPI stream |
| [LE003](docs/rules/LE003.md) | LLM text streamed to the caller without checking why it stopped, so a cut-off answer looks complete |

Exit codes: `0` no findings, `1` findings, `2` the scan could not run.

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
