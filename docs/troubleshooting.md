# Troubleshooting and FAQ

## It found nothing, but I know there is a bug

A rule reports only what it can show from one file. Check the "Not found yet"
list of [LE001](rules/LE001.md#not-found-yet) and
[LE003](rules/LE003.md#not-found-yet): a client built in another file, a wrapper
such as LangChain or an answer returned in one piece are not seen.

## "not parsed" in the summary

Those files do not spell what any rule needs, such as `yield` and `delta`, so
they were not parsed. They count as scanned. A syntax error in one of them is not
reported.

## A file is skipped

| Message | What to do |
| ------- | ---------- |
| `syntax error` | Fix the syntax. A half-read file could hide the code that does tell the user |
| `too large` | Raise [`max_file_size`](configuration.md), or `exclude` the file |
| `timed out` | Raise [`parse_timeout_seconds`](configuration.md) |
| `not decodable` | Save the file as UTF-8, or declare its encoding |
| `symlink` | Nothing: symlinks are never followed |
| `unreadable` | Check the file's permissions |

Skipped files do not change the exit code.

## The scan exits with code 2

The line on standard error says why. A common one is a mistake in the
configuration:

```
error: losterror.toml: unknown key 'nope'
```

## An ignore comment does nothing

Put it on the line the finding names, or alone on the line just above. A rule ID
that does not exist is warned about. [Ignoring a finding](ignoring.md) has the
forms that work.

## The pull request has no comment

A pull request from a fork gets a read-only token, and the comment needs
`pull-requests: write`. A pull request that never had a finding gets no comment.
See [GitHub Action](github-action.md#permissions).

## Questions

### Does my code leave my machine?

No. The `losterror` command makes no network calls and has no telemetry. `uvx`,
`pip` and `pipx` download the package from PyPI. The GitHub Action calls GitHub's
API to list changed files and write its comment.

### Does it need an API key?

No. It never calls OpenAI or Anthropic.

### Does it check TypeScript or React?

No, not yet. It analyzes Python only.

### Can it fix the code for me?

No. Each finding names a fix, and you make the change.

### Is every finding a real bug?

It is a reading of one file, not of your running app. If a finding is wrong,
silence that line and
[open an issue](https://github.com/ASHUTOSH-KUMAR-RAO/losterror/issues/new/choose).
