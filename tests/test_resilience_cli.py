from typer.testing import CliRunner

from retryguard.cli import app


runner = CliRunner()


def test_recommend_command():

    result = runner.invoke(
        app,
        ["recommend"]
    )

    assert result.exit_code == 0
    assert "recommendations" in result.output.lower()


def test_optimize_command():

    result = runner.invoke(
        app,
        ["optimize", "--requests", "100"]
    )

    assert result.exit_code == 0
    assert "35" in result.output


def test_recommend_missing_config():

    result = runner.invoke(
        app,
        ["recommend", "--config", "missing.yaml"]
    )

    assert result.exit_code == 1


def test_optimize_invalid_requests():

    result = runner.invoke(
        app,
        ["optimize", "--requests", "0"]
    )

    assert result.exit_code != 0
