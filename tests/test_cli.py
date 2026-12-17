from typer.testing import CliRunner
from retryguard.cli import app


runner = CliRunner()


def test_help():
    result = runner.invoke(app, ["--help"])

    assert result.exit_code == 0
    assert "analyze" in result.output


def test_version():
    result = runner.invoke(app, ["version"])

    assert result.exit_code == 0
    assert "0.1.0" in result.output


def test_validate():
    result = runner.invoke(app, ["validate"])

    assert result.exit_code == 0
    assert "Configuration is valid" in result.output


def test_analyze():
    result = runner.invoke(
        app,
        ["analyze", "--requests", "100"]
    )

    assert result.exit_code == 0
    assert "10,300" in result.output


def test_blast_radius():
    result = runner.invoke(
        app,
        ["blast-radius", "--service", "database"]
    )

    assert result.exit_code == 0
    assert "83.33%" in result.output


def test_rank():
    result = runner.invoke(app, ["rank"])

    assert result.exit_code == 0
    assert "database" in result.output


def test_paths():
    result = runner.invoke(
        app,
        [
            "paths",
            "--source", "gateway",
            "--target", "database"
        ]
    )

    assert result.exit_code == 0
    assert "Total paths: 2" in result.output


def test_missing_config():
    result = runner.invoke(
        app,
        ["validate", "missing.yaml"]
    )

    assert result.exit_code == 1


def test_invalid_service():
    result = runner.invoke(
        app,
        ["blast-radius", "--service", "unknown"]
    )

    assert result.exit_code == 1


def test_invalid_requests():
    result = runner.invoke(
        app,
        ["analyze", "--requests", "0"]
    )

    assert result.exit_code == 2
