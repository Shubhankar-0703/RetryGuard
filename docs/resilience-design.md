# RetryGuard — Resilience Engine Design

## 1. Overview

RetryGuard implements four complementary resilience mechanisms:

- Configurable retry policies.
- Circuit breakers.
- Retry budgets.
- Distributed request deadlines.

These mechanisms are coordinated by ResilienceManager and
enforced by the asynchronous protected dependency client.

## 2. Component Architecture

```mermaid
flowchart TD
    C[Protected Dependency Client]
    M[ResilienceManager]
    S[ResilienceSettings]
    P[RetryPolicy]
    B[CircuitBreaker]
    R[RetryBudget]
    D[Deadline]
    H[HTTPX AsyncClient]

    C --> M
    M --> S
    M --> P
    M --> B
    M --> R
    C --> D
    C --> H
```

Circuit breakers and retry budgets are created lazily
for individual dependencies and reused by the manager.

Retry policies are constructed using the configured
dependency retry limit and resilience settings.

State is local to the manager instance and is not
distributed across independent service replicas.

## 3. Retry Policy

RetryPolicy is an immutable dataclass supporting:

- Immediate retries.
- Fixed-delay retries.
- Exponential backoff.
- Optional full jitter.

The protected runtime selects exponential backoff
with full jitter enabled.

For retry number n, base delay b and maximum delay M:

    B(n) = min(M, b * 2^(n-1))

With full jitter, the actual delay is sampled uniformly
between zero and the calculated backoff ceiling.

The expected delay is half of the backoff ceiling.

### Recommended Backoff Configuration

| Retry number | Maximum delay | Expected delay |
|---|---:|---:|
| 1 | 25 ms | 12.5 ms |
| 2 | 50 ms | 25 ms |

The current topology permits two retries per dependency,
corresponding to at most three HTTP attempts.

### Retry Eligibility

Retryable HTTP status codes:

| Status | Meaning |
|---|---|
| 408 | Request Timeout |
| 429 | Too Many Requests |
| 500 | Internal Server Error |
| 502 | Bad Gateway |
| 503 | Service Unavailable |
| 504 | Gateway Timeout |

Transport errors and local attempt timeouts are also
treated as retryable by the protected client.

Other non-success HTTP responses terminate the call
without another retry.

Source:
[retry_policy.py](../retryguard/resilience/retry_policy.py).

## 4. Circuit Breaker

The circuit breaker implements three states.

```mermaid
stateDiagram-v2
    [*] --> CLOSED
    CLOSED --> CLOSED: Success or below failure threshold
    CLOSED --> OPEN: Failure threshold reached
    OPEN --> OPEN: Reject admission during cooldown
    OPEN --> HALF_OPEN: Cooldown elapsed
    HALF_OPEN --> CLOSED: Successful breaker outcome
    HALF_OPEN --> OPEN: Failed probe
    HALF_OPEN --> HALF_OPEN: Probe abandoned
```

### CLOSED

Requests are admitted.

Consecutive recorded failures increase the failure counter.
A recorded success resets that counter.

The circuit opens when the configured failure threshold
is reached.

### OPEN

New attempts are rejected until the recovery timeout
has elapsed.

The cooldown is measured using a monotonic clock.

State refresh occurs when relevant methods are invoked.
There is no independent background transition timer.

### HALF_OPEN

Only one active recovery probe is permitted.

A successful breaker outcome closes the circuit.

A failed probe reopens the circuit and restarts
the recovery cooldown.

An abandoned probe releases its admission without
closing the circuit.

### Generation-Based Concurrency Protection

Every admitted attempt receives a generation token.

Opening, successful recovery, half-open probe abandonment
and explicit reset invalidate older generations.

Success and failure callbacks with stale tokens are ignored.

This prevents older in-flight requests from incorrectly
modifying a newer circuit state.

A threading lock protects state transitions and counters.

### Outcome Classification

Retryable HTTP responses and transport failures count
as breaker failures.

Successful HTTP responses count as breaker successes.

Non-retryable HTTP responses also count as breaker
successes, although the dependency call itself fails.

This is an availability-oriented classification decision.
It does not mean that every successful breaker outcome
represents a successful business transaction.

### Observability

The circuit breaker exposes:

- Current state.
- Consecutive failures.
- Allowed admissions.
- Blocked admissions.
- Number of circuit openings.
- Active probe status.

Admission counters are not identical to HTTP attempt
counters because an admitted retry may subsequently
be rejected by the retry budget.

Source:
[circuit_breaker.py](../retryguard/resilience/circuit_breaker.py).

## 5. Retry Budget

The retry budget limits retry admissions using a
request-driven token accounting mechanism.

```mermaid
flowchart TD
    A[Logical dependency call] --> B[Record original request]
    B --> C[Add retry ratio to balance]
    C --> D[Cap balance at capacity]
    E[Retry admission requested] --> F{At least one token?}
    F -->|Yes| G[Consume one token]
    G --> H[Approve retry]
    F -->|No| I[Reject retry]
```

### Token Accounting

For each recorded logical dependency call:

    tokens = min(capacity, tokens + retry_ratio)

For each approved retry:

    tokens = tokens - 1

The initial attempt does not consume a retry token.

Decimal arithmetic avoids cumulative floating-point
rounding errors in fractional token replenishment.

A threading lock protects token balances and counters.

### Retry Bound

For N recorded logical dependency calls, initial balance
T0 and replenishment ratio R, the number of approved
retries cannot exceed:

    floor(T0 + R * N)

Capacity clipping may reduce the actual number of
available retries below this theoretical bound.

### Important Semantics

The protected client records a logical dependency call
before circuit breaker admission.

Consequently, calls rejected by an open circuit can
still contribute to token replenishment.

The budget is local to an individual managed dependency.
It is not a globally coordinated distributed retry limit.

The recommended ratio of 1.0 replenishes one token
per recorded logical dependency call.

Retry budget exhaustion was not observed in the
recorded comparative Docker experiments.

Therefore, those experiments do not independently
establish the budget's contribution to outage containment.

Source:
[retry_budget.py](../retryguard/resilience/retry_budget.py).

## 6. Distributed Request Deadlines

RetryGuard propagates an absolute deadline using
the X-Deadline-Ms HTTP header.

```mermaid
sequenceDiagram
    participant A as Calling Service
    participant B as Downstream Service
    A->>A: Calculate remaining deadline
    A->>A: Bound effective attempt timeout
    A->>B: HTTP request with X-Deadline-Ms
    B->>B: Interpret absolute deadline
    B->>B: Establish local monotonic expiry
    B-->>A: Response if completed in time
```

### Clock Model

Absolute deadlines use wall-clock timestamps.

At construction, the deadline object converts the
remaining wall-clock duration into a monotonic expiry.

Subsequent remaining-time calculations use the
monotonic clock.

This protects local countdown calculations from
subsequent wall-clock adjustments.

Clock synchronization between different machines
remains important for interpreting absolute deadlines.

### Effective Timeout

The effective attempt timeout is the smaller of:

- Configured dependency timeout.
- Remaining request deadline.

An expired deadline prevents another HTTP attempt.

The protected client applies both an HTTPX timeout
and an outer asyncio.timeout context.

### Retry Feasibility

Before sleeping for retry backoff, the client checks:

    remaining_ms > backoff_ms + minimum_attempt_ms

The inequality is strict.

The minimum attempt duration is a retry feasibility
threshold, not a guarantee of actual execution time.

### Limitations

A local timeout cannot guarantee cancellation of
work already executing on a remote service.

Absolute deadline propagation does not eliminate
clock skew between distributed hosts.

Source:
[deadline.py](../retryguard/resilience/deadline.py).

## 7. Configuration

ResilienceSettings is an immutable dataclass.

Settings are validated during initialization and can
be populated from RETRYGUARD-prefixed environment variables.

| Parameter | Application default | Recommended |
|---|---:|---:|
| mode | baseline | protected |
| base_delay_ms | 100 | 25 |
| max_delay_ms | 2000 | 2000 |
| failure_threshold | 5 | 15 |
| recovery_timeout | 10.0 | 0.5 |
| retry_ratio | 0.2 | 1.0 |
| budget_capacity | 20 | 20 |
| initial_tokens | 5 | 5 |
| deadline_ms | 2000 | 1900 |
| minimum_attempt_ms | 50 | 50 |

The recommended configuration corresponds to candidate_004.

Application defaults are distinct from the recommended
parameters supplied by Docker Compose.

## 8. Design Limitations

- Circuit breaker state is local to a manager instance.
- Retry budgets are not globally coordinated.
- Circuit breaker decisions use consecutive recorded
  attempt failures rather than a rolling failure-rate window.
- Retry-After headers are not interpreted by the
  protected client.
- Retryable status codes are explicitly configured in code.
- Deadline propagation depends on wall-clock interpretation
  across services.
- Local cancellation does not guarantee remote cancellation.
- Individual resilience mechanisms have not been isolated
  through comprehensive ablation experiments.
- The recommended policy is workload-specific.

## 9. Related Documentation

- [System Architecture](architecture.md)
- [Protected Request Lifecycle](request-lifecycle.md)
- [Resilience Settings](../retryguard/resilience/settings.py)
- [Recommended Policy](../configs/policies/recommended.yaml)
- [Docker Configuration](../compose.yaml)
