import pytest

from retryguard.lab.recovery import (
    RecoveryTracker,
    summarize_phase,
    count_states
)


def observation(
    elapsed=1,
    success=100,
    requests=100,
    opened=0,
    half_open=0
):

    return {
        "phase_elapsed_seconds": elapsed,
        "success_rate": success,
        "requests": requests,
        "circuit_states": {
            "closed": 6 - opened - half_open,
            "open": opened,
            "half_open": half_open
        }
    }


def test_initial_state():

    tracker = RecoveryTracker()

    assert not tracker.recovered
    assert tracker.recovery_time is None
    assert tracker.confirmation_time is None


def test_one_window_insufficient():

    tracker = RecoveryTracker()

    tracker.observe(observation())

    assert not tracker.recovered


def test_two_windows_insufficient():

    tracker = RecoveryTracker()

    tracker.observe(observation(1))
    tracker.observe(observation(2))

    assert not tracker.recovered


def test_three_windows_confirm_recovery():

    tracker = RecoveryTracker()

    for elapsed in [1, 2, 3]:
        tracker.observe(observation(elapsed))

    assert tracker.recovered
    assert tracker.recovery_time == 1
    assert tracker.confirmation_time == 3


def test_failed_window_resets_streak():

    tracker = RecoveryTracker()

    tracker.observe(observation(1))
    tracker.observe(observation(2, success=90))

    assert tracker.consecutive_healthy == 0
    assert tracker.first_healthy_window is None


def test_open_circuit_prevents_recovery():

    tracker = RecoveryTracker()

    tracker.observe(observation(opened=1))

    assert tracker.consecutive_healthy == 0


def test_half_open_prevents_recovery():

    tracker = RecoveryTracker()

    tracker.observe(observation(half_open=1))

    assert tracker.consecutive_healthy == 0


def test_empty_window_rejected():

    tracker = RecoveryTracker()

    tracker.observe(observation(requests=0))

    assert tracker.consecutive_healthy == 0


def test_success_boundary_accepted():

    tracker = RecoveryTracker(required_windows=1)

    tracker.observe(observation(success=99))

    assert tracker.recovered


def test_below_success_boundary():

    tracker = RecoveryTracker(required_windows=1)

    tracker.observe(observation(success=98.99))

    assert not tracker.recovered


def test_first_recovery_preserved():

    tracker = RecoveryTracker(required_windows=1)

    tracker.observe(observation(1))
    tracker.observe(observation(2, success=0))
    tracker.observe(observation(3))

    assert tracker.recovery_time == 1
    assert tracker.confirmation_time == 1


def test_custom_window_requirement():

    tracker = RecoveryTracker(required_windows=5)

    for elapsed in range(1, 5):
        tracker.observe(observation(elapsed))

    assert not tracker.recovered

    tracker.observe(observation(5))

    assert tracker.recovered


@pytest.mark.parametrize("windows", [0, -1, True, 1.5])
def test_invalid_window_requirement(windows):

    with pytest.raises(ValueError):
        RecoveryTracker(required_windows=windows)


@pytest.mark.parametrize("rate", [-1, 101, float("nan")])
def test_invalid_success_threshold(rate):

    with pytest.raises(ValueError):
        RecoveryTracker(minimum_success_rate=rate)


def test_nonmonotonic_time():

    tracker = RecoveryTracker()

    tracker.observe(observation(2))

    with pytest.raises(ValueError):
        tracker.observe(observation(1))


def test_negative_time():

    tracker = RecoveryTracker()

    with pytest.raises(ValueError):
        tracker.observe(observation(-1))


def test_snapshot():

    tracker = RecoveryTracker(required_windows=1)

    tracker.observe(observation(2))

    result = tracker.snapshot()

    assert result["automatic_recovery"]
    assert result["recovery_time_seconds"] == 2
    assert result["confirmation_time_seconds"] == 2


def test_count_circuit_states():

    snapshot = {
        "services": {
            "gateway": {
                "circuit_breakers": {
                    "orders": {"state": "open"}
                }
            },
            "orders": {
                "circuit_breakers": {
                    "inventory": {"state": "closed"},
                    "payment": {"state": "half_open"}
                }
            }
        }
    }

    assert count_states(snapshot) == {
        "closed": 1,
        "open": 1,
        "half_open": 1
    }


def test_empty_phase():

    result = summarize_phase([])

    assert result["requests"] == 0
    assert result["success_rate"] == 0
    assert result["goodput"] == 0
    assert result["amplification"] == 0


def test_weighted_phase_statistics():

    rows = [
        {
            "requests": 100,
            "successful": 100,
            "duration_seconds": 1,
            "service_invocations": 700,
            "p95_ms": 20
        },
        {
            "requests": 300,
            "successful": 0,
            "duration_seconds": 1,
            "service_invocations": 300,
            "p95_ms": 10
        }
    ]

    result = summarize_phase(rows)

    assert result["requests"] == 400
    assert result["success_rate"] == 25
    assert result["goodput"] == 50
    assert result["amplification"] == 2.5
    assert result["max_window_p95_ms"] == 20
