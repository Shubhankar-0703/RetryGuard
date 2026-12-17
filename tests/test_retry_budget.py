from concurrent.futures import ThreadPoolExecutor

import pytest

from retryguard.resilience.retry_budget import RetryBudget


def test_initial_tokens():
    assert RetryBudget().available_tokens == 5


def test_request_adds_tokens():
    budget = RetryBudget()
    budget.record_request()
    assert budget.available_tokens == 5.2


def test_retry_consumes_token():
    budget = RetryBudget()
    assert budget.allow_retry()
    assert budget.available_tokens == 4


def test_empty_budget_denies_retry():
    budget = RetryBudget(initial_tokens=0)
    assert not budget.allow_retry()


def test_capacity_limit():
    budget = RetryBudget()

    for _ in range(1000):
        budget.record_request()

    assert budget.available_tokens == 20


def test_exact_token_accounting():
    budget = RetryBudget(initial_tokens=0)

    for _ in range(5):
        budget.record_request()

    assert budget.available_tokens == 1
    assert budget.allow_retry()
    assert budget.available_tokens == 0


def test_fractional_token_denies_retry():
    budget = RetryBudget(initial_tokens=0)
    budget.record_request()
    assert not budget.allow_retry()


def test_zero_retry_ratio():
    budget = RetryBudget(
        retry_ratio=0,
        initial_tokens=0
    )

    for _ in range(100):
        budget.record_request()

    assert not budget.allow_retry()


def test_full_retry_ratio():
    budget = RetryBudget(
        retry_ratio=1,
        initial_tokens=0
    )

    budget.record_request()

    assert budget.allow_retry()
    assert not budget.allow_retry()


def test_budget_metrics():
    budget = RetryBudget(initial_tokens=1)

    budget.record_request()
    budget.allow_retry()
    budget.allow_retry()

    metrics = budget.snapshot()

    assert metrics["original_requests"] == 1
    assert metrics["allowed_retries"] == 1
    assert metrics["denied_retries"] == 1
    assert metrics["total_attempted_retries"] == 2


def test_denial_rate():
    budget = RetryBudget(initial_tokens=1)

    for _ in range(4):
        budget.allow_retry()

    assert budget.snapshot()["retry_denial_rate"] == 75


def test_empty_denial_rate():
    assert RetryBudget().snapshot()["retry_denial_rate"] == 0


def test_observed_retry_ratio():
    budget = RetryBudget(initial_tokens=0)

    for _ in range(10):
        budget.record_request()

    budget.allow_retry()
    budget.allow_retry()

    assert budget.snapshot()["observed_retry_ratio"] == 0.2


def test_no_original_requests_ratio():
    assert RetryBudget().snapshot()["observed_retry_ratio"] is None


def test_reset():
    budget = RetryBudget()

    budget.record_request()
    budget.allow_retry()
    budget.reset()

    metrics = budget.snapshot()

    assert metrics["available_tokens"] == 5
    assert metrics["original_requests"] == 0
    assert metrics["allowed_retries"] == 0
    assert metrics["denied_retries"] == 0


@pytest.mark.parametrize(
    "ratio",
    [-0.1, 1.1, float("nan"), float("inf"), True]
)
def test_invalid_ratio(ratio):
    with pytest.raises(ValueError):
        RetryBudget(retry_ratio=ratio)


def test_invalid_capacity():
    with pytest.raises(ValueError):
        RetryBudget(capacity=0)


def test_invalid_initial_tokens():
    with pytest.raises(ValueError):
        RetryBudget(initial_tokens=21)


def test_negative_initial_tokens():
    with pytest.raises(ValueError):
        RetryBudget(initial_tokens=-1)


def test_concurrent_retries():

    budget = RetryBudget(
        capacity=20,
        initial_tokens=20
    )

    with ThreadPoolExecutor(max_workers=10) as pool:

        results = list(
            pool.map(
                lambda _: budget.allow_retry(),
                range(100)
            )
        )

    assert sum(results) == 20
    assert budget.available_tokens == 0
    assert budget.snapshot()["denied_retries"] == 80


def test_concurrent_replenishment():

    budget = RetryBudget(
        capacity=100,
        initial_tokens=0
    )

    with ThreadPoolExecutor(max_workers=10) as pool:

        list(
            pool.map(
                lambda _: budget.record_request(),
                range(100)
            )
        )

    assert budget.available_tokens == 20
    assert budget.snapshot()["original_requests"] == 100


def test_retry_storm_simulation():

    budget = RetryBudget()

    for _ in range(100):

        budget.record_request()

        for _ in range(2):
            budget.allow_retry()

    metrics = budget.snapshot()

    assert metrics["allowed_retries"] == 25
    assert metrics["denied_retries"] == 175
    assert metrics["available_tokens"] == 0
