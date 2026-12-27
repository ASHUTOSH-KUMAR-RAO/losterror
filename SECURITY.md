# Security

## Reporting a vulnerability

Please do not open a public issue. Use GitHub's private vulnerability reporting:
[report a vulnerability](https://github.com/ASHUTOSH-KUMAR-RAO/losterror/security/advisories/new).

Say which version you used, what happens, and how to reproduce it. Use made-up
secrets in examples.

This project has one maintainer. You should get a first answer within a week. A
fix is released as a new version, and the advisory credits you unless you prefer
otherwise.

## Supported versions

Only the latest release gets fixes.

## What counts

LostError reads code it does not trust, so these are vulnerabilities:

- Scanning a project runs, imports or evaluates its code.
- A symlink or path makes the scanner read outside the scanned directory.
- A secret appears unmasked in output, where its shape or name is one the
  [documentation](docs/output-formats.md#secrets) says is masked.
- Scanned text breaks out of its place in a Markdown comment, job summary or
  annotation.
- The GitHub Action misuses or leaks its token.
- A release or a dependency of LostError is compromised.

A rule that misses a bug or raises a false alarm is not a vulnerability. Report
it with an issue form.
