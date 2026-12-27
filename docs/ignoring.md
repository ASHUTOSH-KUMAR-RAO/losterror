# Ignoring a finding

## One line

Put a comment at the end of the reported line, or on a line of its own just above
it:

```python
# losterror: ignore[LE003]
for chunk in stream:
    yield chunk.choices[0].delta.content or ""
```

The reported line is the one in the output: for [LE003](rules/LE003.md) the loop
that reads the stream, for [LE001](rules/LE001.md) the `except` clause.

| Comment | Silences |
| ------- | -------- |
| `# losterror: ignore[LE003]` | That rule |
| `# losterror: ignore[LE001, LE003]` | Both rules |
| `# losterror: ignore` | Every rule |

A comment at the end of a line of code covers that line only.

The summary counts what was ignored. An unknown rule ID in a comment is warned
about on standard error:

```
warning: app.py:12: unknown rule 'LE009' in ignore comment
```

## A whole project

Turn a rule off in the [configuration](configuration.md):

```toml
disable = ["LE001"]
```

To leave out files rather than rules, use `exclude`.

## In a pull request

An ignore comment or a configuration change can silence the
[GitHub Action](github-action.md). Review those changes like any other.

A finding you think is wrong is worth an
[issue](https://github.com/ASHUTOSH-KUMAR-RAO/losterror/issues/new/choose), so
the rule can get better.
