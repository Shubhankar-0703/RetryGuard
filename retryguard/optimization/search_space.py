from dataclasses import dataclass
from itertools import product

from retryguard.resilience.settings import ResilienceSettings


@dataclass(frozen=True)
class PolicyCandidate:

    candidate_id: str
    settings: ResilienceSettings


@dataclass(frozen=True)
class SearchSpace:

    failure_thresholds: tuple = (15, 20)

    recovery_timeouts: tuple = (0.5, 1.0)

    retry_ratios: tuple = (0.5, 1.0)

    base_delays_ms: tuple = (10, 25)

    deadline_ms: int = 1900

    def __post_init__(self):

        dimensions = (
            self.failure_thresholds,
            self.recovery_timeouts,
            self.retry_ratios,
            self.base_delays_ms
        )

        if any(not values for values in dimensions):

            raise ValueError(
                "Search dimensions cannot be empty"
            )

        if any(
            len(values) != len(set(values))
            for values in dimensions
        ):

            raise ValueError(
                "Search dimensions cannot contain duplicates"
            )

    @property
    def size(self):

        return (
            len(self.failure_thresholds)
            * len(self.recovery_timeouts)
            * len(self.retry_ratios)
            * len(self.base_delays_ms)
        )

    def generate(self):

        combinations = product(
            self.failure_thresholds,
            self.recovery_timeouts,
            self.retry_ratios,
            self.base_delays_ms
        )

        for index, combination in enumerate(
            combinations,
            start=1
        ):

            threshold, recovery, ratio, delay = combination

            settings = ResilienceSettings(
                mode="protected",
                failure_threshold=threshold,
                recovery_timeout=recovery,
                retry_ratio=ratio,
                base_delay_ms=delay,
                max_delay_ms=2000,
                budget_capacity=20,
                initial_tokens=5,
                deadline_ms=self.deadline_ms,
                minimum_attempt_ms=50
            )

            yield PolicyCandidate(
                candidate_id=f"candidate_{index:03d}",
                settings=settings
            )
