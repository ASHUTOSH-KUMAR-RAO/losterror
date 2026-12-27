# Output formats

```sh
losterror scan .                  # text, for people
losterror scan --format json .    # JSON, for scripts
losterror scan --format sarif .   # SARIF 2.1.0, for code scanning
```

## Text

The default, shown in the [quick start](quick-start.md). Each finding has the
rule, the file and line, the source around it and a one-line fix. Colour is used
on a terminal and left out in pipes or when `NO_COLOR` is set.

## JSON

One object with a version number, a summary, the findings and the skipped files.
[JSON output](json-output.md) lists every key.

## SARIF

SARIF 2.1.0 with paths relative to the scanned directory, so scan the repository
root if you upload it to GitHub code scanning.

## Exit codes

| Code | Meaning |
| ---- | ------- |
| `0` | No findings |
| `1` | Findings, of either severity |
| `2` | The scan could not run |

Files that cannot be parsed are listed as skipped and do not change the exit
code. A file is parsed only if its text spells what a rule needs, such as
`yield` and `delta`. The rest count as scanned and are shown as "not parsed": no
rule could match them, and a syntax error in one is not reported.

## Secrets

In every format, source lines are shown with secrets replaced by `****`: keys
with a known shape (OpenAI, Anthropic, AWS, Google, GitHub, GitLab, Slack,
Stripe and others), JWTs, private key blocks, `Bearer` and `Basic` values,
passwords in URLs, and values given to names such as `password`, `token` or
`api_key`, including every part of a value that is joined together.

> [!WARNING]
> Masking works on patterns, so a secret of an unknown shape under an ordinary
> name is not found. Check the output before you share it.
