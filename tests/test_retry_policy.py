import pytest

from retryguard.resilience.retry_policy import RetryPolicy


def test_max_attempts():
    assert RetryPolicy(max_retries=2).max_attempts == 3


def test_zero_retries():
    assert RetryPolicy(max_retries=0).max_attempts == 1


def test_immediate_retry():
    policy = RetryPolicy(strategy="immediate")
    assert policy.delay_ms(1) == 0


def test_fixed_delay():
    policy = RetryPolicy(
        strategy="fixed",
        jitter=False
    )
    assert policy.delay_ms(1) == 100
    assert policy.delay_ms(5) == 100


def test_exponential_backoff():
    policy = RetryPolicy(jitter=False)

    assert policy.delay_ms(1) == 100
    assert policy.delay_ms(2) == 200
    assert policy.delay_ms(3) == 400


def test_maximum_delay():
    policy = RetryPolicy(jitter=False)

    assert policy.delay_ms(10) == 2000


def test_jitter_bounds():
    policy = RetryPolicy(jitter=True)

    for _ in range(100):
        assert 0 <= policy.delay_ms(3) <= 400


def test_delay_seconds():
    policy = RetryPolicy(jitter=False)

    assert policy.delay_seconds(1) == 0.1


@pytest.mark.parametrize(
    "status",
    [408, 429, 500, 502, 503, 504]
)
def test_retryable_status(status):
    assert RetryPolicy().should_retry(status, 1)


@pytest.mark.parametrize(
    "status",
    [200, 400, 401, 403, 404]
)
def test_non_retryable_status(status):
    assert not RetryPolicy().should_retry(status, 1)


def test_retry_limit():
    assert not RetryPolicy().should_retry(503, 3)


def test_negative_retries():
    with pytest.raises(ValueError):
        RetryPolicy(max_retries=-1)


def test_negative_delay():
    with pytest.raises(ValueError):
        RetryPolicy(base_delay_ms=-100)


def test_invalid_strategy():
    with pytest.raises(ValueError):
        RetryPolicy(strategy="unknown")


def test_invalid_max_delay():
    with pytest.raises(ValueError):
        RetryPolicy(
            base_delay_ms=100,
            max_delay_ms=50
        )


def test_invalid_retry_number():
    with pytest.raises(ValueError):
        RetryPolicy().delay_ms(0)
