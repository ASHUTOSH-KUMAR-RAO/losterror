from importlib.metadata import version

from typer.testing import CliRunner

from losterror.cli.main import app

runner = CliRunner()


def test_version() -> None:
    result = runner.invoke(app, ["--version"])

    assert result.exit_code == 0
    assert result.output == f"losterror {version('losterror')}\n"


def test_help() -> None:
    result = runner.invoke(app, ["--help"])

    assert result.exit_code == 0
    assert "Find the LLM errors your users never see." in result.output


def test_unknown_command_fails() -> None:
    result = runner.invoke(app, ["no-such-command"])

    assert result.exit_code != 0
