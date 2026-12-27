# Command reference

```sh
losterror [OPTIONS] COMMAND
```

LostError has one command, `scan`.

## losterror

| Option | What it does |
| ------ | ------------ |
| `--version` | Print the version and exit |
| `--help` | Show the help and exit |

Run with no command, it shows the help and exits with code `2`.

## losterror scan

```sh
losterror scan [OPTIONS] [PATH]
```

`PATH` is a directory or a single file. The default is `.`, the current
directory.

| Option | Values | Default | What it does |
| ------ | ------ | ------- | ------------ |
| `--format` | `text`, `json`, `sarif` | `text` | How to print the results |
| `--help` | | | Show the help and exit |

```sh
losterror scan                    # the current directory
losterror scan api/chat.py        # one file
losterror scan --format json src  # for scripts
```

## Exit codes

| Code | Meaning |
| ---- | ------- |
| `0` | No findings |
| `1` | Findings, of either severity |
| `2` | The scan could not run: a missing path, a bad configuration, a wrong option or an internal error |

## Output and environment

Results go to standard output. Errors and warnings go to standard error. Colour is
used on a terminal and left out in pipes or when `NO_COLOR` is set.

There is no option to fix code, to choose rules or to fail only on errors. Turn
rules off in the [configuration](configuration.md), and see
[other CI](other-ci.md) for failing on errors only.
