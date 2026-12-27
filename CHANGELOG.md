# Changelog

The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and
versions follow [Semantic Versioning](https://semver.org/). Before 1.0.0 a minor
version may break things.

## Planned

Not built yet, and with no dates.

- **LE002:** an error event the server sends and the React client does not listen
  for.
- **TypeScript:** analyzing TypeScript and JavaScript.

## [0.1.0] - 2026-12-26

First release. It is early: two rules, Python only.

```sh
uvx losterror@0.1.0 scan .
```

### Added

- `losterror scan`, which parses a project and never runs or imports it.
- Rule LE001 (error): an OpenAI or Anthropic error swallowed inside a FastAPI
  stream.
- Rule LE003 (warning): LLM text streamed to the caller without checking why it
  stopped.
- Text, JSON and SARIF output, with secrets masked.
- `# losterror: ignore` comments, and `disable` in `losterror.toml` or
  `pyproject.toml`.
- A GitHub Action that reports on the files a pull request changes.

### Known limits

- JavaScript and TypeScript are not analyzed yet.
- Each file is judged on its own, so a clean result does not mean there are no
  silent failures. See what
  [LE001](https://github.com/ASHUTOSH-KUMAR-RAO/losterror/blob/main/docs/rules/LE001.md#not-found-yet)
  and
  [LE003](https://github.com/ASHUTOSH-KUMAR-RAO/losterror/blob/main/docs/rules/LE003.md#not-found-yet)
  do not find.
- Secret masking works on patterns and can miss a secret of an unknown shape.

[0.1.0]: https://github.com/ASHUTOSH-KUMAR-RAO/losterror/releases/tag/v0.1.0
