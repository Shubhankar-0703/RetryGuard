from concurrent.futures import ThreadPoolExecutor

import pytest

from retryguard.resilience.manager import ResilienceManager
from retryguard.resilience.settings import ResilienceSettings
from retryguard.resilience.circuit_breaker import CircuitState


@pytest.fixture
def manager():
    return ResilienceManager(ResilienceSettings())


def test_manager_settings():

    settings = ResilienceSettings(mode="protected")

    manager = ResilienceManager(settings)

    assert manager.settings.enabled


def test_same_breaker_reused(manager):

    assert (
        manager.get_breaker("database")
        is manager.get_breaker("database")
    )


def test_independent_breakers(manager):

    assert (
        manager.get_breaker("database")
        is not manager.get_breaker("bank_api")
    )


def test_same_budget_reused(manager):

    assert (
        manager.get_budget("database")
        is manager.get_budget("database")
    )


def test_independent_budgets(manager):

    assert (
        manager.get_budget("database")
        is not manager.get_budget("bank_api")
    )


def test_breaker_isolation(manager):

    database = manager.get_breaker("database")
    bank = manager.get_breaker("bank_api")

    for _ in range(5):

        token = database.acquire()
        database.record_failure(token)

    assert database.state == CircuitState.OPEN
    assert bank.state == CircuitState.CLOSED


def test_budget_isolation(manager):

    database = manager.get_budget("database")
    bank = manager.get_budget("bank_api")

    for _ in range(5):
        database.allow_retry()

    assert database.available_tokens == 0
    assert bank.available_tokens == 5


def test_policy_configuration():

    manager = ResilienceManager(
        ResilienceSettings(base_delay_ms=200)
    )

    policy = manager.get_policy(3)

    assert policy.max_retries == 3
    assert policy.base_delay_ms == 200
    assert policy.jitter is True


def test_snapshot(manager):

    manager.get_breaker("database")
    manager.get_budget("database")

    result = manager.snapshot()

    assert "database" in result["circuit_breakers"]
    assert "database" in result["retry_budgets"]
    assert result["mode"] == "baseline"


def test_reset(manager):

    breaker = manager.get_breaker("database")
    budget = manager.get_budget("database")

    for _ in range(5):

        token = breaker.acquire()
        breaker.record_failure(token)

        budget.allow_retry()

    manager.reset()

    assert breaker.state == CircuitState.CLOSED
    assert budget.available_tokens == 5


def test_concurrent_breaker_initialization(manager):

    with ThreadPoolExecutor(max_workers=10) as pool:

        breakers = list(pool.map(
            lambda _: manager.get_breaker("database"),
            range(100)
        ))

    assert len({id(item) for item in breakers}) == 1


def test_concurrent_budget_initialization(manager):

    with ThreadPoolExecutor(max_workers=10) as pool:

        budgets = list(pool.map(
            lambda _: manager.get_budget("database"),
            range(100)
        ))

    assert len({id(item) for item in budgets}) == 1
