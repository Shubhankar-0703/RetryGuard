import pytest

from retryguard.resilience.deadline import (
    Deadline,
    DeadlineExceeded
)


class FakeClock:

    def __init__(self):

        self.wall = 1000.0
        self.mono = 0.0

    def wall_clock(self):

        return self.wall

    def monotonic_clock(self):

        return self.mono

    def advance(self, seconds):

        self.wall += seconds
        self.mono += seconds


@pytest.fixture
def clock():

    return FakeClock()


@pytest.fixture
def deadline(clock):

    return Deadline.from_timeout(
        2000,
        wall_clock=clock.wall_clock,
        monotonic_clock=clock.monotonic_clock
    )


def test_initial_remaining_time(deadline):

    assert deadline.remaining_ms == pytest.approx(2000)


def test_remaining_time_decreases(deadline, clock):

    clock.advance(0.5)

    assert deadline.remaining_ms == pytest.approx(1500)


def test_active_deadline(deadline):

    assert not deadline.expired


def test_expired_deadline(deadline, clock):

    clock.advance(2)

    assert deadline.expired


def test_remaining_never_negative(deadline, clock):

    clock.advance(10)

    assert deadline.remaining_ms == 0


def test_ensure_active(deadline):

    deadline.ensure_active()


def test_ensure_active_expired(deadline, clock):

    clock.advance(3)

    with pytest.raises(DeadlineExceeded):

        deadline.ensure_active()


def test_effective_timeout_below_remaining(deadline):

    assert deadline.effective_timeout_ms(500) == 500


def test_effective_timeout_above_remaining(deadline):

    assert deadline.effective_timeout_ms(
        3000
    ) == pytest.approx(2000)


def test_effective_timeout_after_expiration(deadline, clock):

    clock.advance(3)

    with pytest.raises(DeadlineExceeded):

        deadline.effective_timeout_ms(1000)


def test_retry_allowed(deadline):

    assert deadline.can_retry(200, 50)


def test_retry_denied(deadline):

    assert not deadline.can_retry(2000, 50)


def test_retry_exact_boundary(deadline):

    assert not deadline.can_retry(1950, 50)


def test_retry_after_expiration(deadline, clock):

    clock.advance(3)

    assert not deadline.can_retry()


def test_header_serialization(deadline):

    assert deadline.to_header() == "1002000"


def test_header_propagation(deadline, clock):

    clock.advance(0.75)

    downstream = Deadline.from_header(
        deadline.to_header(),
        wall_clock=clock.wall_clock,
        monotonic_clock=clock.monotonic_clock
    )

    assert downstream.remaining_ms == pytest.approx(1250)


def test_propagation_preserves_deadline(deadline, clock):

    downstream = Deadline.from_header(
        deadline.to_header(),
        wall_clock=clock.wall_clock,
        monotonic_clock=clock.monotonic_clock
    )

    assert downstream.to_header() == deadline.to_header()


def test_wall_clock_backward_adjustment(deadline, clock):

    clock.advance(0.5)
    clock.wall -= 100

    assert deadline.remaining_ms == pytest.approx(1500)


def test_wall_clock_forward_adjustment(deadline, clock):

    clock.advance(0.5)
    clock.wall += 100

    assert deadline.remaining_ms == pytest.approx(1500)


def test_snapshot(deadline):

    data = deadline.snapshot()

    assert data["remaining_ms"] == 2000
    assert data["expired"] is False


@pytest.mark.parametrize(
    "timeout",
    [0, -1, float("nan"), float("inf"), True]
)
def test_invalid_timeout(timeout):

    with pytest.raises(ValueError):

        Deadline.from_timeout(timeout)


@pytest.mark.parametrize(
    "header",
    ["invalid", "", "nan", "inf", "-100"]
)
def test_invalid_header(header):

    with pytest.raises(ValueError):

        Deadline.from_header(header)


def test_invalid_configured_timeout(deadline):

    with pytest.raises(ValueError):

        deadline.effective_timeout_ms(0)


def test_invalid_backoff(deadline):

    with pytest.raises(ValueError):

        deadline.can_retry(-1)


def test_invalid_minimum_attempt(deadline):

    with pytest.raises(ValueError):

        deadline.can_retry(100, -1)


def test_expired_incoming_header(clock):

    deadline = Deadline.from_header(
        "999000",
        wall_clock=clock.wall_clock,
        monotonic_clock=clock.monotonic_clock
    )

    assert deadline.expired
