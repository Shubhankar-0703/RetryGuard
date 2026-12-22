import pytest

from retryguard.resilience.settings import ResilienceSettings


def test_default_mode():

    assert ResilienceSettings().mode == "baseline"


def test_baseline_disabled():

    assert not ResilienceSettings().enabled


def test_protected_enabled():

    settings = ResilienceSettings(mode="protected")

    assert settings.enabled


def test_environment_mode(monkeypatch):

    monkeypatch.setenv("RETRYGUARD_MODE", "protected")

    assert ResilienceSettings.from_env().enabled


def test_environment_retry_ratio(monkeypatch):

    monkeypatch.setenv("RETRYGUARD_RETRY_RATIO", "0.1")

    assert ResilienceSettings.from_env().retry_ratio == 0.1


def test_environment_deadline(monkeypatch):

    monkeypatch.setenv("RETRYGUARD_DEADLINE_MS", "5000")

    assert ResilienceSettings.from_env().deadline_ms == 5000


@pytest.mark.parametrize(
    "kwargs",
    [
        {"mode": "invalid"},
        {"base_delay_ms": -1},
        {"max_delay_ms": 50},
        {"failure_threshold": 0},
        {"recovery_timeout": 0},
        {"retry_ratio": -0.1},
        {"retry_ratio": 1.1},
        {"budget_capacity": 0},
        {"initial_tokens": 21},
        {"deadline_ms": 0},
        {"minimum_attempt_ms": -1},
        {"minimum_attempt_ms": 2000},
    ],
)
def test_invalid_settings(kwargs):

    with pytest.raises(ValueError):
        ResilienceSettings(**kwargs)
