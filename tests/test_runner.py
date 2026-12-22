import runpy
import sys
from unittest.mock import Mock

import pytest

from retryguard.lab import runner
from retryguard.lab.registry import SERVICE_PORTS


@pytest.mark.parametrize(
    ("service", "port"),
    list(SERVICE_PORTS.items()),
)
def test_runner_service_selection(monkeypatch, service, port):
    app = Mock()
    create = Mock(return_value=app)
    run = Mock()

    monkeypatch.setattr(runner, "create_service", create)
    monkeypatch.setattr(runner.uvicorn, "run", run)
    monkeypatch.setattr(sys, "argv", ["runner", service])
    monkeypatch.delenv("RETRYGUARD_BIND_HOST", raising=False)

    runner.main()

    create.assert_called_once_with(service)

    run.assert_called_once_with(
        app,
        host="127.0.0.1",
        port=port,
        log_level="warning",
    )


def test_runner_container_bind_host(monkeypatch):
    app = Mock()
    run = Mock()

    monkeypatch.setattr(
        runner,
        "create_service",
        Mock(return_value=app),
    )

    monkeypatch.setattr(runner.uvicorn, "run", run)
    monkeypatch.setattr(sys, "argv", ["runner", "gateway"])
    monkeypatch.setenv("RETRYGUARD_BIND_HOST", "0.0.0.0")

    runner.main()

    run.assert_called_once_with(
        app,
        host="0.0.0.0",
        port=8000,
        log_level="warning",
    )


@pytest.mark.parametrize(
    "arguments",
    [
        ["runner"],
        ["runner", "unknown_service"],
    ],
)
def test_runner_invalid_arguments(monkeypatch, arguments):
    run = Mock()

    monkeypatch.setattr(runner.uvicorn, "run", run)
    monkeypatch.setattr(sys, "argv", arguments)

    with pytest.raises(SystemExit) as error:
        runner.main()

    assert error.value.code == 2

    run.assert_not_called()


def test_runner_module_entrypoint(monkeypatch):
    from retryguard.lab import service

    app = Mock()
    create = Mock(return_value=app)
    run = Mock()

    monkeypatch.setattr(service, "create_service", create)
    monkeypatch.setattr(runner.uvicorn, "run", run)
    monkeypatch.setattr(sys, "argv", ["runner", "database"])
    monkeypatch.delenv("RETRYGUARD_BIND_HOST", raising=False)

    runpy.run_path(
        runner.__file__,
        run_name="__main__",
    )

    create.assert_called_once_with("database")

    run.assert_called_once_with(
        app,
        host="127.0.0.1",
        port=8004,
        log_level="warning",
    )
