import asyncio

import httpx

from retryguard.lab.registry import get_service_url
from retryguard.lab.metrics import ServiceMetrics

from retryguard.resilience.manager import ResilienceManager
from retryguard.resilience.deadline import (
    Deadline,
    DeadlineExceeded,
    DEADLINE_HEADER
)
from retryguard.resilience.retry_policy import (
    RETRYABLE_STATUS_CODES
)


async def call_resilient_dependency(
    client: httpx.AsyncClient,
    service: str,
    retries: int,
    timeout_ms: int,
    trace_id: str,
    metrics: ServiceMetrics,
    manager: ResilienceManager,
    deadline: Deadline
) -> dict:

    policy = manager.get_policy(retries)
    breaker = manager.get_breaker(service)
    budget = manager.get_budget(service)

    attempts = 0
    last_status = None

    def result(success, reason):

        return {
            "service": service,
            "success": success,
            "attempts": attempts,
            "status_code": last_status,
            "reason": reason
        }

    if deadline.expired:
        return result(False, "deadline_exceeded")

    budget.record_request()

    while attempts < policy.max_attempts:

        try:

            effective_timeout = (
                deadline.effective_timeout_ms(timeout_ms)
                / 1000
            )

        except DeadlineExceeded:

            return result(False, "deadline_exceeded")

        token = breaker.acquire()

        if token is None:

            return result(False, "circuit_open")

        if attempts > 0:

            if not budget.allow_retry():

                breaker.abandon(token)

                return result(False, "retry_budget_exhausted")

            metrics.outgoing_retries += 1

        attempts += 1
        metrics.outgoing_attempts += 1

        last_status = None
        retryable = False

        try:

            async with asyncio.timeout(effective_timeout):

                response = await client.get(
                    f"{get_service_url(service)}/process",
                    headers={
                        "X-Trace-ID": trace_id,
                        DEADLINE_HEADER: deadline.to_header()
                    },
                    timeout=effective_timeout
                )

            last_status = response.status_code

            if response.is_success:

                breaker.record_success(token)

                return result(True, "success")

            metrics.outgoing_failures += 1

            if last_status in RETRYABLE_STATUS_CODES:

                breaker.record_failure(token)

                retryable = True

            else:

                # A permanent client error does not
                # indicate dependency unavailability.

                breaker.record_success(token)

                return result(False, "non_retryable_status")

        except (httpx.TransportError, TimeoutError):

            metrics.outgoing_failures += 1

            breaker.record_failure(token)

            retryable = True

        except BaseException:

            breaker.abandon(token)

            raise

        if not retryable:

            return result(False, "non_retryable_failure")

        if attempts >= policy.max_attempts:

            return result(False, "retry_limit_reached")

        delay_ms = policy.delay_ms(attempts)

        if not deadline.can_retry(
            backoff_ms=delay_ms,
            minimum_attempt_ms=(
                manager.settings.minimum_attempt_ms
            )
        ):

            return result(False, "insufficient_deadline")

        await asyncio.sleep(delay_ms / 1000)

    return result(False, "retry_limit_reached")
