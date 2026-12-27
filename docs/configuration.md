# Configuration

LostError needs no configuration. To change what it does, add a `losterror.toml`
file, or a `[tool.losterror]` table in `pyproject.toml`.

```toml
exclude = ["legacy/", "scripts/*.py"]
disable = ["LE001"]
max_file_size = 2097152
parse_timeout_seconds = 10
```

## Keys

| Key | Default | Meaning |
| --- | ------- | ------- |
| `exclude` | `[]` | Files and directories to leave out, as gitignore-style patterns |
| `disable` | `[]` | Rule IDs to turn off: `LE001`, `LE003` |
| `max_file_size` | `1048576` | Larger files are skipped. Bytes, at most `104857600` |
| `parse_timeout_seconds` | `5` | Time limit for the whole analysis of one file, at most `3600`. The name predates the wider limit |

POSIX classes such as `[[:alpha:]]` are not supported in `exclude`.

## Where it is read

The file is read from the directory you scan, or from the directory of the file
you scan. Parent directories are not searched, so `losterror scan src` reads
`src/losterror.toml`. When there is a `losterror.toml`, `pyproject.toml` is not
read.

In `pyproject.toml`, the same keys go under `[tool.losterror]`:

```toml
[tool.losterror]
disable = ["LE001"]
```

## Mistakes stop the scan

An unknown key, an unknown rule ID or a wrong type is an error. The scan does not
run and exits with code `2`:

```
error: losterror.toml: unknown key 'nope'
```

## Files that are always left out

`.git`, `node_modules`, `.venv`, `venv`, `__pycache__`, `dist`, `build` and
`.next` directories are never scanned. Files listed in a `.gitignore` inside the
scanned directory are left out too. A single file given as the path is scanned
even if an ignore pattern matches it.
