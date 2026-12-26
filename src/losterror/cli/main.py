"""The ``losterror`` command."""

import io
import sys
from enum import StrEnum
from importlib.metadata import version
from pathlib import Path
from typing import Annotated

import typer
from rich.console import Console

from losterror.core.config import ConfigError
from losterror.core.secrets import clean
from losterror.engine.scan import scan as run_scan
from losterror.reporters import json as json_reporter
from losterror.reporters import sarif as sarif_reporter
from losterror.reporters import text as text_reporter

app = typer.Typer(no_args_is_help=True, add_completion=False)


class Format(StrEnum):
    TEXT = "text"
    JSON = "json"
    SARIF = "sarif"


def _print_version(value: bool) -> None:
    if value:
        typer.echo(f"losterror {version('losterror')}")
        raise typer.Exit


@app.callback()
def main(
    _version: Annotated[
        bool,
        typer.Option(
            "--version",
            callback=_print_version,
            is_eager=True,
            help="Show the version and exit.",
        ),
    ] = False,
) -> None:
    """Find the LLM errors your users never see."""


@app.command()
def scan(
    path: Annotated[Path, typer.Argument(help="Directory or file to scan.")] = Path(
        "."
    ),
    output: Annotated[
        Format, typer.Option("--format", help="How to print the results.")
    ] = Format.TEXT,
) -> None:
    """Report LLM errors that never reach the client.

    Exits with 0 if clean, 1 if there are findings and 2 on an error.
    """
    try:
        result = run_scan(path)
    except (ConfigError, OSError) as error:
        typer.echo(f"error: {clean(str(error))}", err=True)
        raise typer.Exit(2) from error
    except Exception as error:
        # An uncaught error would exit 1, which means "findings".
        typer.echo(f"error: internal error: {clean(repr(error))}", err=True)
        raise typer.Exit(2) from error
    for warning in result.warnings:
        typer.echo(f"warning: {clean(warning)}", err=True)
    if output is Format.JSON:
        typer.echo(json_reporter.render(result, version("losterror")))
    elif output is Format.SARIF:
        typer.echo(sarif_reporter.render(result, version("losterror")))
    else:
        # A redirected stream on Windows may be cp1252, which lacks characters
        # that source code can hold.
        if isinstance(sys.stdout, io.TextIOWrapper):
            sys.stdout.reconfigure(errors="backslashreplace")
        text_reporter.render(result, Console(highlight=False))
    raise typer.Exit(1 if result.findings else 0)
