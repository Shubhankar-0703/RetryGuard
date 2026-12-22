import pytest

from retryguard.lab.registry import (
    SERVICE_PORTS,
    get_service_url,
)


@pytest.mark.parametrize(
    "service,port",
    list(SERVICE_PORTS.items()),
)
def test_local_service_url(monkeypatch, service, port):
    monkeypatch.delenv(
        f"RETRYGUARD_{service.upper()}_URL",
        raising=False,
    )

    assert get_service_url(service) == (
        f"http://127.0.0.1:{port}"
    )


@pytest.mark.parametrize(
    "service,port",
    list(SERVICE_PORTS.items()),
)
def test_container_service_url(monkeypatch, service, port):
    url = f"http://{service}:{port}"

    monkeypatch.setenv(
        f"RETRYGUARD_{service.upper()}_URL",
        url,
    )

    assert get_service_url(service) == url


def test_trailing_slash_removed(monkeypatch):
    monkeypatch.setenv(
        "RETRYGUARD_DATABASE_URL",
        "http://database:8004/",
    )

    assert get_service_url("database") == (
        "http://database:8004"
    )


def test_empty_override_uses_default(monkeypatch):
    monkeypatch.setenv(
        "RETRYGUARD_DATABASE_URL",
        "",
    )

    assert get_service_url("database") == (
        "http://127.0.0.1:8004"
    )


def test_unknown_service():
    with pytest.raises(ValueError, match="Unknown service"):
        get_service_url("unknown")
