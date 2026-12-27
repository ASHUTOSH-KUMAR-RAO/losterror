# Documentation

LostError is a static analyzer that finds silent failures in Python code that
uses the OpenAI or Anthropic SDK: errors that are caught and dropped, and answers
that are cut off and look complete. It reads your code and never runs it.

- [Install](install.md): with uv, pipx or pip.
- [Quick start](quick-start.md): a first scan, its result and the fix.
- [Configuration](configuration.md): leave files out and turn rules off.
- [Ignoring a finding](ignoring.md): silence one line.
- [Output formats](output-formats.md): text, JSON, SARIF and exit codes.
- [GitHub Action](github-action.md): check every pull request.
- [Limits](limits.md): what is not checked.
- [Rules](rules/README.md): what each rule reports.
