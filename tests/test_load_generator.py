import asyncio

import httpx
import pytest

from retryguard.lab.load_generator import (
    percentile,
    generate_load,
    send_request
)


def test_empty_percentile():
    assert percentile([], 95) == 0


def test_p50():
    assert percentile([10, 20, 30, 40, 50], 50) == 30


def test_p95():
    assert percentile(list(range(1, 101)), 95) == 95


def test_p99():
    assert percentile(list(range(1, 101)), 99) == 99


def test_unsorted_values():
    assert percentile([30, 10, 20], 50) == 20


def test_single_value():
    assert percentile([100], 99) == 100


def test_invalid_percentile():
    with pytest.raises(ValueError):
        percentile([1, 2, 3], 101)


def test_invalid_request_count():
    with pytest.raises(ValueError):
        asyncio.run(generate_load(requests=0))


def test_invalid_concurrency():
    with pytest.raises(ValueError):
        asyncio.run(generate_load(concurrency=0))


def test_invalid_timeout():
    with pytest.raises(ValueError):
        asyncio.run(generate_load(timeout=0))


def test_successful_http_request():

    async def run():

        transport = httpx.MockTransport(
            lambda request: httpx.Response(200)
        )

        async with httpx.AsyncClient(
            transport=transport
        ) as client:

            return await send_request(
                client,
                "http://test.local"
            )

    result = asyncio.run(run())

    assert result.success is True
    assert result.status_code == 200
    assert result.latency_ms >= 0


def test_failed_http_request():

    async def run():

        transport = httpx.MockTransport(
            lambda request: httpx.Response(503)
        )

        async with httpx.AsyncClient(
            transport=transport
        ) as client:

            return await send_request(
                client,
                "http://test.local"
            )

    result = asyncio.run(run())

    assert result.success is False
    assert result.status_code == 503


def test_network_error():

    def handler(request):

        raise httpx.ConnectError(
            "Connection failed",
            request=request
        )

    async def run():

        async with httpx.AsyncClient(
            transport=httpx.MockTransport(handler)
        ) as client:

            return await send_request(
                client,
                "http://test.local"
            )

    result = asyncio.run(run())

    assert result.success is False
    assert result.status_code == 0
    assert result.error == "ConnectError"
