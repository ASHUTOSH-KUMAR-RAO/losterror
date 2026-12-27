# Limits

A clean result means no rule matched. It does not mean there are no silent
failures.

## What is checked

- **Python only.** JavaScript, TypeScript and React are not analyzed yet.
- **Only streaming code.** An answer collected and returned as one value is not
  checked.
- **One file at a time.** A rule reports only what it can show from that file.
- **Two rules.** LE001 needs FastAPI's `StreamingResponse` or
  `EventSourceResponse`, with the generator and the client visible in the same
  file. LE003 does not know the OpenAI Responses API or wrappers such as
  LangChain and LiteLLM.

Each rule's page lists what it does not find yet:
[LE001](rules/LE001.md#not-found-yet), [LE003](rules/LE003.md#not-found-yet).

## Files that are not analyzed

| Case | What happens |
| ---- | ------------ |
| Larger than 1 MiB, or your [`max_file_size`](configuration.md) | Listed as skipped |
| Analysis takes over 5 seconds | Listed as skipped, as timed out |
| Syntax error, undecodable or unreadable | Listed as skipped |
| Symlink | Never followed, listed as skipped |
| Ignored directory or `.gitignore` entry | Left out without a note |

A syntax error in a file that holds nothing a rule could match is not reported:
such a file is not parsed.

## Secret masking

Masking works on [patterns](output-formats.md#secrets) and can miss a secret of
an unknown shape.

Found a wrong or a missing report?
[Open an issue](https://github.com/ASHUTOSH-KUMAR-RAO/losterror/issues/new/choose).
