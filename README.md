# LostError

Find the LLM errors your users never see.

## The problem

LLM apps often fail quietly. An API error is caught and ignored, a stream stops
halfway, or a response is cut off at the token limit, and the user sees an empty
or partial answer as if nothing went wrong.

## Status

**Early development.** LostError does not analyze any code yet. The only working
commands are `losterror --version` and `losterror --help`. It is not published
to PyPI.

The library underneath can load a config, find Python, TypeScript and JavaScript
files and parse them into syntax trees. No command uses it yet, and nothing
looks for problems in those trees.

## Planned

None of this exists yet:

- `losterror scan .`, a static analyzer that finds errors which are caught,
  dropped or truncated before the user sees them
- Support for FastAPI backends and React/Next.js frontends using the OpenAI and
  Anthropic SDKs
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
