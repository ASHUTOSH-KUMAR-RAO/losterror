# LostError

A static analyzer that finds silent failures in LLM apps: errors that are
caught, dropped or truncated so the user never sees them. A CLI, and a
GitHub Action around it. Initial target: FastAPI backends and React/Next.js frontends using
the OpenAI and Anthropic SDKs.

See the [README](README.md#status) for current status. Never add fake or placeholder features.

## Architecture

Modular monolith. Pipeline: Files -> Parsers -> Extractors (facts) -> Rules ->
Reporters. Packages live in `src/losterror/`:

| Package      | Job                                              |
| ------------ | ------------------------------------------------ |
| `core`       | models and config; imports no other module here  |
| `parsers`    | source files to syntax trees                     |
| `extractors` | syntax trees to framework-neutral facts          |
| `rules`      | find problems using facts only                   |
| `reporters`  | format results; no detection logic               |
| `engine`     | orchestrates the pipeline                        |
| `cli`        | Typer commands                                   |

The GitHub Action is `action.yml` plus `action/`, outside the package.

The website is `website/` (Next.js), also outside the package. Its commands are
in [website/README.md](website/README.md).

- Layers, high to low: `cli` > `engine` > (`extractors`, `rules`, `reporters`)
  > `parsers` > `core`. The three in brackets do not import each other.
- `rules` and `reporters` never import `parsers`.
- import-linter enforces this (`pyproject.toml`). Never loosen a contract to
  make a change pass.
- Add a runtime dependency only when code needs it.

## Commands

```sh
uv sync                        # install everything
uv run ruff check .            # lint
uv run ruff format --check .   # format check (drop --check to fix)
uv run mypy                    # strict type check
uv run lint-imports            # architecture contracts
uv run pytest                  # tests with coverage
uv build --wheel               # build
uv run pre-commit install      # once per clone
uv run pre-commit run --all-files
```

## Workflow

- One task = one branch = one pull request.
- Conventional Commits (`feat:`, `fix:`, `docs:`, `test:`, `ci:`, `build:`,
  `chore:`, `refactor:`).
- Never push to `main`. Pull requests are squash merged once `ci-ok` is green.
- Every bug fix gets a regression test.
- Pin GitHub Actions to a full commit SHA with a version comment.

## Security rules

- Never execute, import or evaluate scanned code. Parse only.
- Never follow symlinks outside the scanned root. Limit file size and scan time.
- Mask secrets in every output format.
- No telemetry and no network calls. The one exception: `action/` calls GitHub's
  API to list changed files and write the pull request comment.
- Escape scanned content in Markdown and HTML output.

## Definition of done

- Behaviour is covered by tests.
- Ruff, format check, mypy, import-linter and pytest all pass locally, without
  weakening or skipping a check.
- The security rules above hold.
- Docs match what the code really does.
- `ci-ok` is green on the pull request.
