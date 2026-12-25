# JSON output

```sh
losterror scan --format json path/to/project
```

Standard output holds one JSON object and nothing else. It is ASCII: other
characters are written as `\u` escapes. If the scan could not run (exit code
`2`), standard output is empty and the reason is on standard error.

## Version

`schema_version` is `1`. It goes up when a key is removed or renamed, changes
type or changes meaning. New keys may be added without a new version, so ignore
the ones you do not know.

## Top level

| Key | Type | Meaning |
| --- | ---- | ------- |
| `schema_version` | integer | Version of this format |
| `tool_version` | string | Version of LostError |
| `summary` | object | Counts, see below |
| `findings` | array | Problems, ordered by path and then line |
| `skipped` | array | Files that were not analyzed |

`summary` holds five integers: `findings`, `ignored` (silenced by a comment;
rules turned off with `disable` are not counted), `scanned_files`,
`unparsed_files` and `skipped_files`. `unparsed_files` is the part of
`scanned_files` whose text holds nothing a rule could match: they were read but
not parsed, so syntax errors in them are not reported.

## A finding

| Key | Type | Meaning |
| --- | ---- | ------- |
| `rule` | string | Rule ID, such as `LE003` |
| `severity` | string | `error` or `warning` |
| `message` | string | What is wrong |
| `path` | string | File, relative to the scan root, with `/` separators |
| `start_line`, `start_column` | integer | Where it starts, counted from 1; columns count characters |
| `end_line`, `end_column` | integer | Where it ends; `end_column` is just after the last character |
| `fix` | string | How to fix it, in one line |
| `docs_url` | string | Documentation of the rule |
| `snippet` | object or null | Source around the finding: `start_line` (integer) and `lines` (array of strings) |

Columns refer to the file on disk. A `snippet` line can differ from it: secrets
are replaced by `****`, tabs are expanded to four spaces and unprintable
characters are shown as escapes.

## A skipped file

| Key | Type | Meaning |
| --- | ---- | ------- |
| `path` | string | As above |
| `reason` | string | `too large`, `not decodable`, `symlink`, `unreadable`, `timed out` or `syntax error` |

Secrets and unprintable characters are also masked and escaped in `path`.

## Example

```json
{
  "schema_version": 1,
  "tool_version": "0.1.0",
  "summary": {
    "findings": 1,
    "ignored": 0,
    "scanned_files": 74,
    "unparsed_files": 61,
    "skipped_files": 0
  },
  "findings": [
    {
      "rule": "LE003",
      "severity": "warning",
      "message": "If the model hits its token limit, your user gets half an answer that looks complete",
      "path": "api/chat/_stream.py",
      "start_line": 383,
      "start_column": 9,
      "end_line": 385,
      "end_column": 39,
      "fix": "Check finish_reason or stop_reason and tell the caller it was cut off.",
      "docs_url": "https://github.com/ASHUTOSH-KUMAR-RAO/losterror/blob/main/docs/rules/LE003.md",
      "snippet": {
        "start_line": 382,
        "lines": [
          "        )",
          "        async for chunk in response:",
          "            if chunk.type == \"content_block_delta\" and chunk.delta.type == \"text_delta\":",
          "                yield chunk.delta.text"
        ]
      }
    }
  ],
  "skipped": []
}
```
