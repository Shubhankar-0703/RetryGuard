import json
from unittest.mock import Mock, call

import httpx
import pytest

from retryguard.lab import collector
from retryguard.lab.registry import SERVICE_PORTS


@pytest.fixture(autouse=True)
def isolate_service_urls(monkeypatch):
    for service in SERVICE_PORTS:
        monkeypatch.delenv(
            f"RETRYGUARD_{service.upper()}_URL",
            raising=False,
        )


@pytest.fixture
def install_transport(monkeypatch):
    original_client = httpx.Client

    def install(handler):
        transport = httpx.MockTransport(handler)

        def create_client(**kwargs):
            return original_client(
                transport=transport,
                **kwargs,
            )

        monkeypatch.setattr(
            collector.httpx,
            "Client",
            create_client,
        )

    return install


def test_collect_metrics(install_transport):
    visited = []

    def handler(request):
        visited.append(request.url.port)

        assert request.method == "GET"
        assert request.url.path == "/metrics"

        return httpx.Response(
            200,
            json={
                "received_requests": 100,
                "outgoing_retries": 5,
                "outgoing_attempts": 20,
                "failed_requests": 2,
            },
        )

    install_transport(handler)

    result = collector.collect_metrics()

    assert set(result["services"]) == set(SERVICE_PORTS)
    assert result["total_invocations"] == 600
    assert result["total_retries"] == 30
    assert result["total_outgoing_attempts"] == 120
    assert result["total_failed_invocations"] == 12
    assert visited == list(SERVICE_PORTS.values())


def test_collect_metrics_distinct_services(install_transport):
    def handler(request):
        value = request.url.port - 7999

        return httpx.Response(
            200,
            json={
                "received_requests": value,
                "outgoing_retries": value,
                "outgoing_attempts": value * 2,
                "failed_requests": 0,
            },
        )

    install_transport(handler)

    result = collector.collect_metrics()

    assert result["total_invocations"] == 21
    assert result["total_retries"] == 21
    assert result["total_outgoing_attempts"] == 42
    assert result["total_failed_invocations"] == 0


def test_collect_metrics_http_error(install_transport):
    install_transport(lambda request: httpx.Response(503))

    with pytest.raises(httpx.HTTPStatusError):
        collector.collect_metrics()


def test_collect_metrics_connection_failure(install_transport):
    def handler(request):
        raise httpx.ConnectError(
            "Service unavailable",
            request=request,
        )

    install_transport(handler)

    with pytest.raises(httpx.ConnectError):
        collector.collect_metrics()


def test_reset_all_metrics(install_transport):
    visited = []

    def handler(request):
        assert request.method == "POST"
        assert request.url.path == "/metrics/reset"

        visited.append(request.url.port)

        return httpx.Response(200, json={})

    install_transport(handler)

    collector.reset_all_metrics()

    assert visited == list(SERVICE_PORTS.values())


def test_reset_all_metrics_http_error(install_transport):
    install_transport(lambda request: httpx.Response(500))

    with pytest.raises(httpx.HTTPStatusError):
        collector.reset_all_metrics()


@pytest.mark.parametrize(
    ("probability", "latency"),
    [
        (0.0, 0),
        (0.1, 0),
        (0.5, 100),
        (1.0, 1200),
    ],
)
def test_configure_failure(
    monkeypatch,
    probability,
    latency,
):
    payload = {
        "failure_probability": probability,
        "latency_ms": latency,
    }

    request = httpx.Request(
        "POST",
        "http://127.0.0.1:8004/settings",
    )

    response = httpx.Response(
        200,
        json=payload,
        request=request,
    )

    post = Mock(return_value=response)

    monkeypatch.setattr(collector.httpx, "post", post)

    result = collector.configure_failure(
        "database",
        probability,
        latency,
    )

    post.assert_called_once_with(
        "http://127.0.0.1:8004/settings",
        json=payload,
        timeout=5,
    )

    assert result == payload


def test_configure_failure_default_latency(monkeypatch):
    response = httpx.Response(
        200,
        json={},
        request=httpx.Request(
            "POST",
            "http://127.0.0.1:8004/settings",
        ),
    )

    post = Mock(return_value=response)

    monkeypatch.setattr(collector.httpx, "post", post)

    collector.configure_failure("database", 0.5)

    assert post.call_args.kwargs["json"] == {
        "failure_probability": 0.5,
        "latency_ms": 0,
    }


def test_configure_failure_http_error(monkeypatch):
    response = httpx.Response(
        422,
        request=httpx.Request(
            "POST",
            "http://127.0.0.1:8004/settings",
        ),
    )

    monkeypatch.setattr(
        collector.httpx,
        "post",
        Mock(return_value=response),
    )

    with pytest.raises(httpx.HTTPStatusError):
        collector.configure_failure("database", 2.0)


def test_reset_all_failures(monkeypatch):
    configure = Mock()

    monkeypatch.setattr(
        collector,
        "configure_failure",
        configure,
    )

    collector.reset_all_failures()

    assert configure.call_args_list == [
        call(service, 0.0, 0) for service in SERVICE_PORTS
    ]


def test_collect_resilience_metrics(install_transport):
    def handler(request):
        assert request.url.path == "/resilience"
        assert request.method == "GET"

        return httpx.Response(
            200,
            json={
                "mode": "protected",
                "circuit_breakers": {
                    "dependency": {
                        "blocked_requests": 10,
                        "times_opened": 2,
                    },
                },
                "retry_budgets": {
                    "dependency": {
                        "denied_retries": 3,
                        "allowed_retries": 7,
                    },
                },
            },
        )

    install_transport(handler)

    result = collector.collect_resilience_metrics()

    assert result["mode"] == "protected"
    assert len(result["services"]) == 6
    assert result["total_circuit_rejections"] == 60
    assert result["total_circuit_openings"] == 12
    assert result["total_budget_rejections"] == 18
    assert result["total_budget_approved_retries"] == 42


def test_collect_empty_resilience_metrics(install_transport):
    def handler(request):
        return httpx.Response(
            200,
            json={
                "mode": "baseline",
                "circuit_breakers": {},
                "retry_budgets": {},
            },
        )

    install_transport(handler)

    result = collector.collect_resilience_metrics()

    assert result["mode"] == "baseline"
    assert result["total_circuit_rejections"] == 0
    assert result["total_circuit_openings"] == 0
    assert result["total_budget_rejections"] == 0
    assert result["total_budget_approved_retries"] == 0


def test_collect_mixed_execution_modes(install_transport):
    def handler(request):
        mode = "baseline" if request.url.port == 8000 else "protected"

        return httpx.Response(
            200,
            json={
                "mode": mode,
                "circuit_breakers": {},
                "retry_budgets": {},
            },
        )

    install_transport(handler)

    with pytest.raises(
        RuntimeError,
        match="mixed execution modes",
    ):
        collector.collect_resilience_metrics()


def test_collect_resilience_http_error(install_transport):
    install_transport(lambda request: httpx.Response(503))

    with pytest.raises(httpx.HTTPStatusError):
        collector.collect_resilience_metrics()


def test_reset_all_resilience(install_transport):
    visited = []

    def handler(request):
        assert request.method == "POST"
        assert request.url.path == "/resilience/reset"

        visited.append(request.url.port)

        return httpx.Response(200, json={})

    install_transport(handler)

    collector.reset_all_resilience()

    assert visited == list(SERVICE_PORTS.values())


def test_reset_all_resilience_http_error(install_transport):
    install_transport(lambda request: httpx.Response(500))

    with pytest.raises(httpx.HTTPStatusError):
        collector.reset_all_resilience()


def test_configure_failure_request_payload(
    monkeypatch,
    install_transport,
):
    def handler(request):
        assert request.method == "POST"
        assert request.url.path == "/settings"

        payload = json.loads(request.content)

        assert payload == {
            "failure_probability": 0.5,
            "latency_ms": 1200,
        }

        return httpx.Response(200, json=payload)

    install_transport(handler)

    def post(url, **kwargs):
        with collector.httpx.Client() as client:
            return client.post(url, **kwargs)

    monkeypatch.setattr(collector.httpx, "post", post)

    result = collector.configure_failure(
        "database",
        0.5,
        1200,
    )

    assert result["latency_ms"] == 1200
