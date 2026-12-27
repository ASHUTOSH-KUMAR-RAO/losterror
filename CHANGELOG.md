# Changelog

The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and
versions follow [Semantic Versioning](https://semver.org/). Before 1.0.0 a minor
version may break things.

## Planned

Not built yet, and with no dates.

- **LE002:** an error event the server sends and the React client does not listen
  for.
- **TypeScript:** analyzing TypeScript and JavaScript.

## [Unreleased]

Changes on `main` since 0.1.0. The scanner and the GitHub Action are unchanged.

### Added

- The website is live at <https://losterror.vercel.app>, with the home page,
  documentation, rule pages and this changelog ([#13](https://github.com/ASHUTOSH-KUMAR-RAO/losterror/pull/13), [#18](https://github.com/ASHUTOSH-KUMAR-RAO/losterror/pull/18)).
- Guides: why errors stay hidden, how it works, fixing cut-off answers and
  swallowed errors, the command reference, other CI and troubleshooting
  ([#18](https://github.com/ASHUTOSH-KUMAR-RAO/losterror/pull/18)).
- A contributing guide, a code of conduct, a security policy and issue forms
  ([#12](https://github.com/ASHUTOSH-KUMAR-RAO/losterror/pull/12)).

### Changed

- The long sections of the README moved to
  [docs](https://github.com/ASHUTOSH-KUMAR-RAO/losterror/blob/main/docs/README.md) ([#18](https://github.com/ASHUTOSH-KUMAR-RAO/losterror/pull/18)).
- The source archive no longer includes the website
  ([#13](https://github.com/ASHUTOSH-KUMAR-RAO/losterror/pull/13)).

## [0.1.0] - 2026-12-26

First release. It is early: two rules, Python only.

```sh
uvx losterror@0.1.0 scan .
```

### Added

- **Rules.** LE001 (error): an OpenAI or Anthropic error swallowed inside a
  FastAPI stream. LE003 (warning): LLM text streamed on without checking why it
  stopped. [All rules](https://github.com/ASHUTOSH-KUMAR-RAO/losterror/blob/main/docs/rules/README.md).
- **Scanning.** `losterror scan` parses a project and never runs or imports it.
  It honours `.gitignore` and does not follow symlinks.
  [How it works](https://github.com/ASHUTOSH-KUMAR-RAO/losterror/blob/main/docs/how-it-works.md).
- **Output.** Text for people, JSON for scripts and SARIF for code scanning.
  [Output formats](https://github.com/ASHUTOSH-KUMAR-RAO/losterror/blob/main/docs/output-formats.md).
- **Configuration.** `# losterror: ignore` comments, and `exclude` and `disable`
  in `losterror.toml` or `pyproject.toml`.
  [Configuration](https://github.com/ASHUTOSH-KUMAR-RAO/losterror/blob/main/docs/configuration.md).
- **GitHub Action.** Reports on the files a pull request changes, in one comment,
  annotations and the job summary.
  [GitHub Action](https://github.com/ASHUTOSH-KUMAR-RAO/losterror/blob/main/docs/github-action.md).
- **Secrets and safety.** Secrets are masked in every format, and the command
  makes no network calls.
  [Secrets](https://github.com/ASHUTOSH-KUMAR-RAO/losterror/blob/main/docs/output-formats.md#secrets).
- **Speed.** A file that cannot match any rule is not parsed, and each file has a
  time limit. [From file to finding](https://github.com/ASHUTOSH-KUMAR-RAO/losterror/blob/main/docs/how-it-works.md#from-file-to-finding).

### Known limits

- JavaScript and TypeScript are not analyzed yet.
- Each file is judged on its own, so a clean result does not mean there are no
  silent failures. See what
  [LE001](https://github.com/ASHUTOSH-KUMAR-RAO/losterror/blob/main/docs/rules/LE001.md#not-found-yet)
  and
  [LE003](https://github.com/ASHUTOSH-KUMAR-RAO/losterror/blob/main/docs/rules/LE003.md#not-found-yet)
  do not find.
- Secret masking works on patterns and can miss a secret of an unknown shape.

[Unreleased]: https://github.com/ASHUTOSH-KUMAR-RAO/losterror/compare/v0.1.0...main
[0.1.0]: https://github.com/ASHUTOSH-KUMAR-RAO/losterror/releases/tag/v0.1.0
