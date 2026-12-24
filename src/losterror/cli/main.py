"""The ``losterror`` command."""

from importlib.metadata import version
from pathlib import Path
from typing import Annotated

import typer

from losterror.core.config import ConfigError
from losterror.engine.scan import scan as run_scan
from losterror.reporters.text import render

app = typer.Typer(no_args_is_help=True, add_completion=False)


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
) -> None:
    """Report LLM errors that never reach the client.

    Exits with 0 if clean, 1 if there are findings and 2 on an error.
    """
    try:
        result = run_scan(path)
    except (ConfigError, OSError) as error:
        typer.echo(f"error: {error}", err=True)
        raise typer.Exit(2) from error
    except Exception as error:
        # An uncaught error would exit 1, which means "findings".
        typer.echo(f"error: internal error: {error!r}", err=True)
        raise typer.Exit(2) from error
    typer.echo(render(result.findings, result.skipped, result.scanned))
    raise typer.Exit(1 if result.findings else 0)
