# Contributing to LostError

Bug reports, false positives, missed bugs and pull requests are all welcome. By
taking part you agree to the [Code of Conduct](CODE_OF_CONDUCT.md).

## Reporting

[Open an issue](https://github.com/ASHUTOSH-KUMAR-RAO/losterror/issues/new/choose)
and pick the form that fits. A small piece of code that shows the problem helps
more than anything else. Remove keys, tokens and private code first.

Report security problems privately, as [SECURITY.md](SECURITY.md) says.

## Setting up

You need Python 3.11 or newer and [uv](https://docs.astral.sh/uv/).

```sh
git clone https://github.com/ASHUTOSH-KUMAR-RAO/losterror
cd losterror
uv sync
uv run pre-commit install
```

## Checks

All of these must pass. CI runs them too.

```sh
uv run ruff check .
uv run ruff format --check .   # drop --check to fix
uv run mypy
uv run lint-imports
uv run pytest
```

The website in `website/` has its own checks: see
[website/README.md](website/README.md).

## Pull requests

- Open an issue first for a new rule or a large change.
- One task, one branch, one pull request.
- Use [Conventional Commits](https://www.conventionalcommits.org/) for the title,
  such as `fix: ...` or `feat: ...`. Pull requests are squash merged.
- Every bug fix gets a regression test. For a false positive or a missed bug,
  the test is the smallest code that shows it.
- Update the docs when behaviour changes.

## Design rules

The pipeline is files → parsers → extractors (facts) → rules → reporters, under
`src/losterror/`. Rules use facts only, and import-linter enforces the layers.
[CLAUDE.md](CLAUDE.md) has the details.

- Never execute, import or evaluate scanned code. Parse only.
- No telemetry and no network calls in the scanner.
- Mask secrets in every output, and escape scanned text in Markdown and HTML.
- A rule prefers missing a bug to raising a false alarm. Its page in
  [docs/rules](docs/rules) says what it reports and what it does not find yet.
