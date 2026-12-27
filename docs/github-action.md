# GitHub Action

The action scans a pull request and reports on the files it changes.

## Set up

Add `.github/workflows/losterror.yml`:

```yaml
name: LostError
on: pull_request

permissions:
  contents: read
  pull-requests: write

concurrency:
  group: losterror-${{ github.event.pull_request.number }}
  cancel-in-progress: true

jobs:
  losterror:
    runs-on: ubuntu-latest
    timeout-minutes: 5
    steps:
      - uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1 # v7.0.1
        with:
          persist-credentials: false
      - uses: ASHUTOSH-KUMAR-RAO/losterror@v0
```

The action does not check out your code, so keep the `actions/checkout` step.

## Inputs

| Input | Default | Meaning |
| ----- | ------- | ------- |
| `path` | `.` | Directory or file to scan, inside the repository |
| `comment` | `true` | Keep a comment on the pull request |
| `fail-on` | `error` | Fail the job on `error` findings, on `warning` or worse, or `never` |

A scan that cannot run fails the job whatever `fail-on` says. The
[configuration](configuration.md) is read from `path`.

## What you see

On a pull request, only findings in files it changes are reported, as line
annotations, a job summary and one comment. The comment is updated on every push
and says so when nothing is left. A pull request that never had a finding gets no
comment. A changed file that could not be checked, such as one with a syntax
error, is listed, and the comment does not call the result clean.

On other events, such as `push`, the whole `path` is reported and there is no
comment. GitHub shows at most 10 error and 10 warning annotations for a step; the
job summary and comment hold many more, and say how many did not fit.

GitHub lists at most 3000 changed files for a pull request. Beyond that, the job
warns that the rest was not checked.

## Permissions

| Permission | Why |
| ---------- | --- |
| `contents: read` | Check out the code |
| `pull-requests: write` | List the changed files and write the comment |

With `comment: false`, `pull-requests: read` is enough.

> [!WARNING]
> A pull request from a fork gets a read-only token, so there is no comment: read
> the annotations and the job summary. Do not switch to `pull_request_target` to
> get one. It gives code from a stranger a write token, and the action refuses to
> run on it. If the comment cannot be written for another reason, the job warns and
> does not fail for it.

LostError uses the token to list the changed files and to write the comment, and
`astral-sh/setup-uv` uses it to download uv. Secrets are masked and scanned text
is escaped there, as in the command's [output](output-formats.md#secrets).

A pull request can silence the check, with an
[ignore comment](ignoring.md) or by changing `losterror.toml` or
`[tool.losterror]`. Review those changes like any other.
