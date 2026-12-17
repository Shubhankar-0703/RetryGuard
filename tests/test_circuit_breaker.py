import pytest

from retryguard.resilience.circuit_breaker import (
    CircuitBreaker,
    CircuitState
)


class FakeClock:

    def __init__(self):
        self.now = 0.0

    def __call__(self):
        return self.now

    def advance(self, seconds):
        self.now += seconds


@pytest.fixture
def clock():
    return FakeClock()


@pytest.fixture
def breaker(clock):
    return CircuitBreaker(
        failure_threshold=3,
        recovery_timeout=10,
        clock=clock
    )


def fail(breaker):

    token = breaker.acquire()

    assert token is not None

    breaker.record_failure(token)


def open_circuit(breaker):

    for _ in range(3):
        fail(breaker)


def test_initial_state(breaker):
    assert breaker.state == CircuitState.CLOSED


def test_closed_allows_requests(breaker):
    assert breaker.acquire() is not None


def test_failure_below_threshold(breaker):
    fail(breaker)
    assert breaker.state == CircuitState.CLOSED


def test_opens_at_threshold(breaker):
    open_circuit(breaker)
    assert breaker.state == CircuitState.OPEN


def test_open_blocks_requests(breaker):
    open_circuit(breaker)
    assert breaker.acquire() is None


def test_success_resets_failures(breaker):

    fail(breaker)
    fail(breaker)

    token = breaker.acquire()
    breaker.record_success(token)

    assert breaker.snapshot()["consecutive_failures"] == 0


def test_cooldown_not_expired(breaker, clock):

    open_circuit(breaker)
    clock.advance(9)

    assert breaker.state == CircuitState.OPEN


def test_half_open_after_cooldown(breaker, clock):

    open_circuit(breaker)
    clock.advance(10)

    assert breaker.state == CircuitState.HALF_OPEN


def test_half_open_allows_probe(breaker, clock):

    open_circuit(breaker)
    clock.advance(10)

    assert breaker.acquire() is not None


def test_half_open_blocks_second_probe(breaker, clock):

    open_circuit(breaker)
    clock.advance(10)

    assert breaker.acquire() is not None
    assert breaker.acquire() is None


def test_successful_probe_closes_circuit(breaker, clock):

    open_circuit(breaker)
    clock.advance(10)

    token = breaker.acquire()
    breaker.record_success(token)

    assert breaker.state == CircuitState.CLOSED


def test_failed_probe_reopens_circuit(breaker, clock):

    open_circuit(breaker)
    clock.advance(10)

    token = breaker.acquire()
    breaker.record_failure(token)

    assert breaker.state == CircuitState.OPEN


def test_failed_probe_restarts_cooldown(breaker, clock):

    open_circuit(breaker)
    clock.advance(10)

    token = breaker.acquire()
    breaker.record_failure(token)

    clock.advance(9)

    assert breaker.state == CircuitState.OPEN


def test_stale_success_ignored(breaker):

    old_token = breaker.acquire()

    open_circuit(breaker)

    breaker.record_success(old_token)

    assert breaker.state == CircuitState.OPEN


def test_stale_failure_ignored(breaker):

    old_token = breaker.acquire()

    open_circuit(breaker)

    breaker.record_failure(old_token)

    assert breaker.snapshot()["times_opened"] == 1


def test_abandoned_probe_released(breaker, clock):

    open_circuit(breaker)
    clock.advance(10)

    token = breaker.acquire()

    breaker.abandon(token)

    assert breaker.acquire() is not None


def test_metrics(breaker):

    open_circuit(breaker)

    breaker.acquire()
    breaker.acquire()

    metrics = breaker.snapshot()

    assert metrics["allowed_requests"] == 3
    assert metrics["blocked_requests"] == 2
    assert metrics["times_opened"] == 1


def test_reset(breaker):

    open_circuit(breaker)

    breaker.reset()

    assert breaker.state == CircuitState.CLOSED
    assert breaker.snapshot()["times_opened"] == 0
    assert breaker.snapshot()["allowed_requests"] == 0


def test_invalid_threshold():

    with pytest.raises(ValueError):
        CircuitBreaker(failure_threshold=0)


def test_invalid_timeout():

    with pytest.raises(ValueError):
        CircuitBreaker(recovery_timeout=0)
