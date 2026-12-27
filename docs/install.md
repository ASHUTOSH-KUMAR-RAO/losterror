# Install

LostError needs Python 3.11 or newer. It needs no account and no API key.

## Run without installing

With [uv](https://docs.astral.sh/uv/), from your project's root:

```sh
uvx losterror scan .
```

`uvx` downloads LostError from PyPI into its own cache and runs it.

## Install the command

```sh
pipx install losterror
```

Or, inside a virtual environment:

```sh
pip install losterror
```

## Check the version

```sh
losterror --version
```

```
losterror 0.1.1
```

## What it does with your code

It only parses your files: it never runs or imports them, and the `losterror`
command makes no network calls. It has no telemetry.

Next: the [quick start](quick-start.md).
