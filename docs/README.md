# Documentation

LostError is a static analyzer that finds silent failures in Python code that
uses the OpenAI or Anthropic SDK: errors that are caught and dropped, and answers
that are cut off and look complete. It reads your code and never runs it.

```sh
uvx losterror scan .
```

```
warning LE003 app.py:12
If the model hits its token limit, your user gets half an answer that looks complete

  11 │ )
> 12 │ for chunk in stream:
  13 │     yield chunk.choices[0].delta.content or ""

Fix: Check finish_reason or stop_reason and tell the caller it was cut off.
Docs: https://github.com/ASHUTOSH-KUMAR-RAO/losterror/blob/main/docs/rules/LE003.md

✗ 1 finding in 1 file: 1 warning (LE003: 1). 0 ignored. Scanned 1 Python file, skipped 0.
```

## Start

- [Quick start](quick-start.md): a first scan, its result and the fix.
- [Install](install.md): with uv, pipx or pip.
- [Why LLM errors stay hidden](why.md): how a stream fails and what the user sees.
- [How it works](how-it-works.md): from file to finding.
- [Limits](limits.md): what is not checked.

## Fix

- [Cut-off answers](fix-cut-off.md): code for OpenAI and Anthropic.
- [Swallowed errors](fix-errors.md): tell the user that a stream failed.
- [Rules](rules/README.md): what each rule reports.
- [Ignoring a finding](ignoring.md): silence one line.
- [Troubleshooting and FAQ](troubleshooting.md): when the result surprises you.

## Automate

- [GitHub Action](github-action.md): check every pull request.
- [Other CI and code scanning](other-ci.md): any runner, and SARIF upload.
- [Command reference](cli.md): every command, option and exit code.
- [Configuration](configuration.md): leave files out and turn rules off.
- [Output formats](output-formats.md): text, JSON, SARIF and exit codes.
- [JSON output](json-output.md): every key of the report.
