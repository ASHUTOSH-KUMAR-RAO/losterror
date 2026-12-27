# Other CI and code scanning

Outside GitHub Actions, LostError is a command whose exit code says what
happened: `0` for no findings, `1` for findings and `2` when the scan could not
run. Any CI that runs a shell step can use it.

## A CI step

With [uv](https://docs.astral.sh/uv/) on the runner:

```sh
uvx losterror@0.1.0 scan .
```

Pin the version, so that a new release does not change your build by surprise.
The step fails on warnings as well as errors.

## Fail on errors only

Save the findings as JSON and judge them yourself. Run these lines with a shell
that stops at the first failure, as most CI shells do (`set -e`):

```sh
uvx losterror@0.1.0 scan --format json . > losterror.json || test $? -eq 1
python -c 'import json, sys; sys.exit(any(f["severity"] == "error" for f in json.load(open("losterror.json"))["findings"]))'
```

The first line lets exit code `1` pass and still fails when the scan cannot run.

## Upload SARIF to GitHub code scanning

Scan the repository root, so that the paths in the SARIF match the repository.

> [!NOTE]
> Code scanning is a GitHub feature with its own terms. A private repository needs
> GitHub Code Security enabled.

### From another CI

Use the [GitHub CLI](https://github.com/cli/cli), signed in with a token that has
the `security_events` scope (`public_repo` is enough for a public repository).
Put your repository in place of `OWNER/REPO`, and the branch you scanned in place
of `main`:

```sh
uvx losterror@0.1.0 scan --format sarif . > losterror.sarif || test $? -eq 1
gzip -c losterror.sarif | base64 -w0 > losterror.sarif.b64
gh api --method POST repos/OWNER/REPO/code-scanning/sarifs \
  -f commit_sha="$(git rev-parse HEAD)" \
  -f ref=refs/heads/main \
  -F sarif=@losterror.sarif.b64
```

`base64 -w0` is the GNU form, as on Linux runners.

### From a GitHub workflow

If you want alerts in the Security tab rather than the
[pull request comment](github-action.md), upload from Actions:

```yaml
name: LostError code scanning
on:
  push:
    branches: [main]

permissions:
  contents: read
  security-events: write

jobs:
  sarif:
    runs-on: ubuntu-latest
    timeout-minutes: 5
    steps:
      - uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1 # v7.0.1
        with:
          persist-credentials: false
      - uses: astral-sh/setup-uv@36300bab3f61b84e19f32b6bd26b7897f3c7e951 # v10.4.2
      - run: uvx losterror@0.1.0 scan --format sarif . > losterror.sarif || test $? -eq 1
      - uses: github/codeql-action/upload-sarif@536ab0cf61cdc964bbc218ac93b5274e7c297b2c # v4.39.7
        with:
          sarif_file: losterror.sarif
```

Files that could not be analyzed are listed in the SARIF as warnings of the run,
not as findings.
