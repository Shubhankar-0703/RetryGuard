# RetryGuard — Protected Request Lifecycle

## 1. Overview

The protected dependency client coordinates retry policy,
circuit breaker admission, retry budget consumption,
deadline enforcement and HTTP execution.

## 2. Protected Dependency Flow

```mermaid
flowchart TD
    A[Logical dependency call] --> B{Deadline expired?}
    B -->|Yes| X[Return deadline exceeded]
    B -->|No| C[Record logical request]
    C --> D{Effective timeout available?}
    D -->|No| X
    D -->|Yes| E{Circuit admits attempt?}
    E -->|No| F[Return circuit open]
    E -->|Yes| G{Is this a retry?}
    G -->|Yes| H{Budget approves?}
    H -->|No| I[Abandon admission and return]
    H -->|Yes| J[Execute HTTP attempt]
    G -->|No| J
    J --> K{Outcome}
    K -->|Success| L[Record success and return]
    K -->|Non-retryable status| M[Record breaker success and return failure]
    K -->|Retryable failure| N[Record breaker failure]
    N --> O{Attempts remaining?}
    O -->|No| P[Return retry limit reached]
    O -->|Yes| Q[Calculate jittered delay]
    Q --> R{Sufficient deadline?}
    R -->|No| S[Return insufficient deadline]
    R -->|Yes| T[Async backoff]
    T --> D
```

The diagram represents the normal outcome paths.

Unexpected exceptions and cancellation abandon the
current circuit admission and propagate the exception.

## 3. Protected HTTP Attempt Sequence

```mermaid
sequenceDiagram
    participant C as Protected Client
    participant D as Deadline
    participant B as Circuit Breaker
    participant R as Retry Budget
    participant S as Downstream Service

    C->>D: Check deadline
    C->>R: Record logical request

    loop While attempts remain
        C->>D: Calculate effective timeout
        C->>B: Acquire admission token

        alt Circuit rejects
            B-->>C: No token
            Note over C: Return circuit_open
        else Circuit admits
            B-->>C: Generation token

            opt Retry attempt
                C->>R: Request retry token
                R-->>C: Approval or rejection
            end

            Note over C: Continue only if admission succeeds
            C->>S: HTTP request with trace and deadline
            S-->>C: Response or transport failure
            C->>B: Record classified outcome
            Note over C: Stop or evaluate retry feasibility
        end
    end
```

This sequence is a simplified interaction view.
The flowchart defines the more detailed decision paths.

## 4. Response Contract

The protected dependency client returns:

| Field | Description |
|---|---|
| service | Target dependency |
| success | Dependency call outcome |
| attempts | Number of executed HTTP attempts |
| status_code | Last recorded HTTP status, if available |
| reason | Outcome classification |

### Outcome Reasons

| Reason | Meaning |
|---|---|
| success | Successful HTTP response |
| deadline_exceeded | Request time budget exhausted |
| circuit_open | Circuit admission rejected |
| retry_budget_exhausted | Retry token unavailable |
| non_retryable_status | Non-retryable HTTP response |
| non_retryable_failure | Defensive fallback outcome |
| retry_limit_reached | Maximum attempts exhausted |
| insufficient_deadline | Not enough time for another retry |

The circuit_open reason also covers rejection while
another half-open probe is active.

## 5. Metrics Semantics

Outgoing attempts are incremented immediately before
the HTTP attempt is executed.

Outgoing retries count approved additional attempts.

Outgoing failures count non-success HTTP responses
and handled transport or timeout failures.

Circuit admissions and actual HTTP attempts are
different measurements.

A retry can be admitted by the circuit breaker but
subsequently rejected by the retry budget.

## 6. Cancellation Handling

Unexpected exceptions during the HTTP attempt trigger
circuit admission abandonment before propagation.

This releases an active half-open probe when its
generation token remains valid.

Cancellation of a local HTTP attempt does not guarantee
cancellation of downstream service processing.

## 7. Source References

- [Protected Client](../retryguard/lab/resilient_client.py)
- [Resilience Manager](../retryguard/resilience/manager.py)
- [Retry Policy](../retryguard/resilience/retry_policy.py)
- [Circuit Breaker](../retryguard/resilience/circuit_breaker.py)
- [Retry Budget](../retryguard/resilience/retry_budget.py)
- [Deadline](../retryguard/resilience/deadline.py)
- [Resilience Design](resilience-design.md)

## 8. Service-Level Request Lifecycle

Every service exposes a GET /process endpoint.

The endpoint initializes request metrics and either
preserves the incoming trace identifier or generates
a new identifier.

```mermaid
flowchart TD
    A["GET /process"] --> B[Initialize trace and metrics]
    B --> C{Protected mode?}
    C -->|Yes| D[Establish effective deadline]
    C -->|No| E[Execute without shared deadline]
    D --> F[Apply outer async timeout]
    F --> G[Inject configured latency]
    E --> G
    G --> H[Check deadline if present]
    H --> I{Injected failure?}
    I -->|Yes| J[Return HTTP 503]
    I -->|No| K[Execute dependencies concurrently]
    K --> L{All dependencies successful?}
    L -->|Yes| M[Return HTTP 200]
    L -->|No| N[Return HTTP 503]
    D -.->|Invalid header| O[Return HTTP 400]
    F -.->|Timeout| P[Return HTTP 504]
    J --> Q[Finalize metrics]
    M --> Q
    N --> Q
    O --> Q
    P --> Q
```

The diagram illustrates normal processing and handled
failure outcomes rather than every possible exception.

### Deadline Inheritance

In protected mode, the service establishes a local
absolute deadline.

If an incoming deadline header is present, the
effective deadline is the earlier of the local
and incoming deadlines.

This prevents downstream services from extending
the upstream absolute deadline.

An invalid incoming deadline produces HTTP 400.

An expired deadline or handled service-level timeout
produces HTTP 504.

### Concurrent Dependency Execution

Both runtime modes use asyncio.gather to execute
dependency calls concurrently.

The normal dependency results are aggregated before
the service returns its final response.

If any dependency reports failure, the service
returns HTTP 503 with the dependency results.

A downstream HTTP 504 may therefore be represented
as an upstream HTTP 503 dependency failure.

### Failure Injection

Configured latency is applied before probabilistic
failure injection and dependency execution.

Failure probability is configurable from zero to one.

Injected latency is configurable from zero to
60000 milliseconds.

An injected failure returns HTTP 503 without
executing downstream dependencies.

### Metrics Finalization

A finally block updates successful or failed request
counters and total processing latency.

The request latency measurement includes injected
latency and dependency execution.

## 9. Baseline Versus Protected Execution

| Feature | Baseline | Protected |
|---|---|---|
| Retry limit | Configured per edge | Configured per edge |
| Retry delay | Immediate | Exponential backoff with jitter |
| HTTP retry eligibility | All non-success responses | Selected status codes |
| Circuit breaker | Disabled | Enabled |
| Retry budget | Disabled | Enabled |
| HTTPX timeout | Per attempt | Bounded by remaining deadline |
| Outer asynchronous timeout | No | Yes |
| Deadline propagation | No | Yes |
| Trace propagation | Yes | Yes |
| Concurrent dependencies | Yes | Yes |

### Baseline Dependency Sequence

```mermaid
sequenceDiagram
    participant A as Calling Service
    participant B as Baseline Client
    participant D as Downstream Service

    A->>B: Execute dependency
    loop Up to configured retries plus one
        B->>D: HTTP request with trace ID
        alt Successful response
            D-->>B: HTTP success
            Note over B: Return success immediately
        else Non-success response or request error
            D-->>B: Failure
            Note over B: Retry immediately if attempts remain
        end
    end
    B-->>A: Final dependency outcome
```

The baseline client retries non-success HTTP responses
and handled HTTPX request errors without backoff.

### Protected Dependency Sequence

```mermaid
sequenceDiagram
    participant A as Calling Service
    participant P as Protected Client
    participant C as Circuit Breaker
    participant R as Retry Budget
    participant D as Downstream Service

    A->>P: Execute dependency with deadline
    P->>R: Record logical request
    loop While attempts remain
        P->>P: Calculate effective timeout
        P->>C: Acquire admission
        C-->>P: Admission decision
        opt Additional attempt
            P->>R: Request retry token
            R-->>P: Budget decision
        end
        Note over P: Continue only if all checks pass
        P->>D: HTTP request with trace and deadline
        D-->>P: Response or transport failure
        P->>C: Record classified outcome
        Note over P: Stop or evaluate retry feasibility
        opt Another retry is permitted
            P->>P: Sleep for jittered backoff
        end
    end
    P-->>A: Final dependency outcome
```

The sequence diagrams are simplified interaction
views. The detailed decision flow appears in Section 2.

## 10. Service HTTP Interface

| Method | Endpoint | Responsibility |
|---|---|---|
| GET | /health | Basic service responsiveness |
| GET | /process | Simulated business processing |
| GET | /metrics | Service metrics snapshot |
| POST | /metrics/reset | Reset service metrics |
| GET | /resilience | Resilience state snapshot |
| POST | /resilience/reset | Reset resilience state |
| GET | /settings | Read failure injection settings |
| POST | /settings | Update failure injection settings |

The health endpoint does not evaluate downstream
dependency availability or injected business failures.

Administrative endpoints are intended for controlled
local experiments and do not implement authentication.

## 11. Additional Source References

- [Baseline Dependency Client](../retryguard/lab/client.py)
- [Service Implementation](../retryguard/lab/service.py)
- [System Architecture](architecture.md)
