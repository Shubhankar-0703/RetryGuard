import asyncio

import httpx
import pytest

from retryguard.lab.metrics import ServiceMetrics
from retryguard.lab.resilient_client import (
    call_resilient_dependency
)
from retryguard.resilience.manager import ResilienceManager
from retryguard.resilience.settings import ResilienceSettings
from retryguard.resilience.deadline import Deadline
from retryguard.resilience.circuit_breaker import CircuitState


def make_manager(**kwargs):

    settings = {
        "mode": "protected",
        "base_delay_ms": 0,
        "max_delay_ms": 0
    }

    settings.update(kwargs)

    return ResilienceManager(
        ResilienceSettings(**settings)
    )


async def execute(
    handler,
    manager=None,
    metrics=None,
    deadline=None,
    retries=2,
    timeout_ms=1000
):

    if manager is None:
        manager = make_manager()

    if metrics is None:
        metrics = ServiceMetrics()

    if deadline is None:
        deadline = Deadline.from_timeout(2000)

    transport = httpx.MockTransport(handler)

    async with httpx.AsyncClient(
        transport=transport
    ) as client:

        result = await call_resilient_dependency(
            client=client,
            service="database",
            retries=retries,
            timeout_ms=timeout_ms,
            trace_id="test-trace",
            metrics=metrics,
            manager=manager,
            deadline=deadline
        )

    return result, metrics, manager


def test_successful_request():

    def handler(request):
        return httpx.Response(200)

    result, metrics, _ = asyncio.run(
        execute(handler)
    )

    assert result["success"]
    assert result["attempts"] == 1
    assert metrics.outgoing_attempts == 1
    assert metrics.outgoing_retries == 0


def test_permanent_error_not_retried():

    def handler(request):
        return httpx.Response(400)

    result, metrics, _ = asyncio.run(
        execute(handler)
    )

    assert not result["success"]
    assert result["attempts"] == 1
    assert result["reason"] == "non_retryable_status"
    assert metrics.outgoing_retries == 0


def test_transient_failure_recovers():

    responses = iter([503, 200])

    def handler(request):
        return httpx.Response(next(responses))

    result, metrics, _ = asyncio.run(
        execute(handler)
    )

    assert result["success"]
    assert result["attempts"] == 2
    assert metrics.outgoing_retries == 1
    assert metrics.outgoing_failures == 1


def test_retry_limit():

    def handler(request):
        return httpx.Response(503)

    result, metrics, _ = asyncio.run(
        execute(handler)
    )

    assert not result["success"]
    assert result["attempts"] == 3
    assert result["reason"] == "retry_limit_reached"
    assert metrics.outgoing_retries == 2


def test_zero_retries():

    def handler(request):
        return httpx.Response(503)

    result, metrics, _ = asyncio.run(
        execute(handler, retries=0)
    )

    assert result["attempts"] == 1
    assert metrics.outgoing_retries == 0


def test_circuit_opens():

    manager = make_manager(
        failure_threshold=1
    )

    def handler(request):
        return httpx.Response(503)

    result, metrics, _ = asyncio.run(
        execute(handler, manager=manager)
    )

    assert result["attempts"] == 1
    assert result["reason"] == "circuit_open"

    assert (
        manager.get_breaker("database").state
        == CircuitState.OPEN
    )


def test_open_circuit_blocks_network():

    manager = make_manager(
        failure_threshold=1
    )

    breaker = manager.get_breaker("database")

    token = breaker.acquire()
    breaker.record_failure(token)

    def handler(request):
        pytest.fail("Network should not be contacted")

    result, metrics, _ = asyncio.run(
        execute(handler, manager=manager)
    )

    assert result["attempts"] == 0
    assert result["reason"] == "circuit_open"
    assert metrics.outgoing_attempts == 0


def test_retry_budget_exhaustion():

    manager = make_manager(
        retry_ratio=0,
        initial_tokens=0
    )

    def handler(request):
        return httpx.Response(503)

    result, metrics, _ = asyncio.run(
        execute(handler, manager=manager)
    )

    assert result["attempts"] == 1
    assert result["reason"] == "retry_budget_exhausted"
    assert metrics.outgoing_retries == 0


def test_original_call_allowed_without_tokens():

    manager = make_manager(
        retry_ratio=0,
        initial_tokens=0
    )

    def handler(request):
        return httpx.Response(200)

    result, _, _ = asyncio.run(
        execute(handler, manager=manager)
    )

    assert result["success"]


def test_expired_deadline():

    deadline = Deadline.from_header("1")

    def handler(request):
        pytest.fail("Expired request contacted network")

    result, metrics, _ = asyncio.run(
        execute(handler, deadline=deadline)
    )

    assert result["attempts"] == 0
    assert result["reason"] == "deadline_exceeded"
    assert metrics.outgoing_attempts == 0


def test_deadline_header_propagated():

    deadline = Deadline.from_timeout(2000)

    def handler(request):

        assert (
            request.headers["X-Deadline-Ms"]
            == deadline.to_header()
        )

        return httpx.Response(200)

    result, _, _ = asyncio.run(
        execute(handler, deadline=deadline)
    )

    assert result["success"]


def test_trace_header_propagated():

    def handler(request):

        assert (
            request.headers["X-Trace-ID"]
            == "test-trace"
        )

        return httpx.Response(200)

    result, _, _ = asyncio.run(
        execute(handler)
    )

    assert result["success"]


def test_network_error_retried():

    def handler(request):

        raise httpx.ConnectError(
            "Connection failed",
            request=request
        )

    result, metrics, _ = asyncio.run(
        execute(handler)
    )

    assert not result["success"]
    assert result["attempts"] == 3
    assert metrics.outgoing_failures == 3


def test_async_timeout():

    async def handler(request):

        await asyncio.sleep(0.2)

        return httpx.Response(200)

    result, metrics, _ = asyncio.run(
        execute(
            handler,
            retries=0,
            timeout_ms=10
        )
    )

    assert not result["success"]
    assert result["attempts"] == 1
    assert metrics.outgoing_failures == 1


def test_insufficient_retry_deadline():

    manager = make_manager(
        minimum_attempt_ms=500
    )

    deadline = Deadline.from_timeout(200)

    def handler(request):
        return httpx.Response(503)

    result, _, _ = asyncio.run(
        execute(
            handler,
            manager=manager,
            deadline=deadline
        )
    )

    assert result["attempts"] == 1
    assert result["reason"] == "insufficient_deadline"


def test_permanent_error_does_not_open_breaker():

    manager = make_manager(
        failure_threshold=1
    )

    def handler(request):
        return httpx.Response(404)

    asyncio.run(
        execute(handler, manager=manager)
    )

    assert (
        manager.get_breaker("database").state
        == CircuitState.CLOSED
    )


def test_retry_budget_consumption():

    manager = make_manager(
        retry_ratio=0,
        initial_tokens=5
    )

    def handler(request):
        return httpx.Response(503)

    asyncio.run(
        execute(handler, manager=manager)
    )

    budget = manager.get_budget("database")

    assert budget.available_tokens == 3


def test_cancellation_releases_probe():

    async def scenario():

        manager = make_manager(
            failure_threshold=1,
            recovery_timeout=0.001
        )

        breaker = manager.get_breaker("database")

        token = breaker.acquire()
        breaker.record_failure(token)

        await asyncio.sleep(0.01)

        started = asyncio.Event()

        async def handler(request):

            started.set()

            await asyncio.sleep(10)

            return httpx.Response(200)

        task = asyncio.create_task(
            execute(handler, manager=manager)
        )

        await asyncio.wait_for(
            started.wait(),
            timeout=1
        )

        task.cancel()

        with pytest.raises(asyncio.CancelledError):
            await task

        assert not breaker.snapshot()["probe_active"]

        assert breaker.acquire() is not None

    asyncio.run(scenario())
