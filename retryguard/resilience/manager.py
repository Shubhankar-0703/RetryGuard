from threading import Lock
from dataclasses import asdict

from retryguard.resilience.settings import ResilienceSettings
from retryguard.resilience.circuit_breaker import CircuitBreaker
from retryguard.resilience.retry_budget import RetryBudget
from retryguard.resilience.retry_policy import RetryPolicy


class ResilienceManager:

    def __init__(
        self,
        settings: ResilienceSettings | None = None
    ):

        self.settings = (
            settings
            if settings is not None
            else ResilienceSettings.from_env()
        )

        self._breakers = {}
        self._budgets = {}

        self._lock = Lock()

    def get_breaker(self, dependency: str):

        with self._lock:

            if dependency not in self._breakers:

                self._breakers[dependency] = CircuitBreaker(
                    failure_threshold=self.settings.failure_threshold,
                    recovery_timeout=self.settings.recovery_timeout
                )

            return self._breakers[dependency]

    def get_budget(self, dependency: str):

        with self._lock:

            if dependency not in self._budgets:

                self._budgets[dependency] = RetryBudget(
                    retry_ratio=self.settings.retry_ratio,
                    capacity=self.settings.budget_capacity,
                    initial_tokens=self.settings.initial_tokens
                )

            return self._budgets[dependency]

    def get_policy(self, retries: int):

        return RetryPolicy(
            max_retries=retries,
            base_delay_ms=self.settings.base_delay_ms,
            max_delay_ms=self.settings.max_delay_ms,
            strategy="exponential",
            jitter=True
        )

    def snapshot(self):

        with self._lock:

            return {
                "mode": self.settings.mode,
                "settings": asdict(self.settings),
                "circuit_breakers": {
                    name: breaker.snapshot()
                    for name, breaker in self._breakers.items()
                },
                "retry_budgets": {
                    name: budget.snapshot()
                    for name, budget in self._budgets.items()
                }
            }

    def reset(self):

        with self._lock:

            for breaker in self._breakers.values():
                breaker.reset()

            for budget in self._budgets.values():
                budget.reset()
