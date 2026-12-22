# RetryGuard — Engineering Case Study

## Distributed Retry Amplification and Failure Containment

## 1. Executive Summary

RetryGuard is a distributed systems resilience laboratory
designed to investigate retry amplification, cascading
failures and policy optimization in microservice architectures.

The project combines graph-based mathematical analysis,
a six-service distributed simulation environment,
configurable resilience mechanisms, controlled experiments,
multi-objective optimization and automated engineering
quality gates.

### Key Experimental Findings

The experiments reveal a trade-off between severe-failure
containment and partial-failure performance.

| Measurement | Baseline | Protected |
|---|---:|---:|
| 50% failure success rate | 100% | 100% |
| 50% failure amplification | 9.23x | 9.54x |
| 50% failure P95 latency | 30 ms | 103 ms |
| 50% failure completion throughput | 584 req/s | 237 req/s |
| Complete outage amplification | 85x | 1.99x |
| Complete outage success rate | 0% | 0% |
| Slow database P95 time-to-fail | 6.0 s | 1.9 s |
| Slow database success rate | 0% | 0% |

During complete database failure, protected execution
substantially reduced unnecessary downstream work.

During partial failures, the same policy increased latency
and reduced throughput without improving observed success.

The slow-database result represents faster failure, not
improved successful request latency.

These are rounded descriptive observations from three
Docker trials per scenario and execution mode.

### Experimental Scope

| Measurement | Recorded count |
|---|---:|
| Policy candidates evaluated | 16 |
| Extended finalist validation trials | 100 |
| Docker comparative benchmark trials | 30 |
| Sustained recovery experiments | 6 |

The policy search and validation used the same laboratory
environment. Generalization to unseen topologies and
workloads has not been independently established.

Engineering quality metrics are reported separately in
Section 14 and do not establish scientific validity.

## 2. Problem Statement

Distributed applications frequently depend on multiple
downstream services to complete a single business request.

Transient failures are commonly handled through retries.

However, when several service layers independently retry
failed operations, downstream request volume can increase
dramatically.

This creates a positive feedback loop:

1. A dependency becomes slow or unavailable.
2. Upstream requests fail or time out.
3. Multiple services initiate retries.
4. Additional requests increase dependency pressure.
5. More requests fail or time out.
6. The cycle continues.

```mermaid
flowchart LR
    A[Dependency degradation] --> B[Request failures]
    B --> C[Independent retries]
    C --> D[Increased downstream traffic]
    D --> E[Additional dependency pressure]
    E --> B
```

RetryGuard investigates this failure pattern and
evaluates mechanisms that can interrupt it.

The laboratory injects failures and latency rather than
modelling every resource saturation mechanism found
in production infrastructure.

## 3. Research Questions

The project investigates five engineering questions:

- How does retry amplification propagate through a
  directed service dependency graph?
- How much additional work is generated during
  complete dependency failures?
- Can resilience mechanisms contain this work without
  sacrificing observed partial-failure availability?
- How should resilience parameters be selected when
  several competing objectives must be satisfied?
- Can the system automatically recover after the
  injected dependency failure is removed?

## 4. Mathematical Model

The service architecture is represented as a directed
acyclic graph.

Each vertex represents a service.

Each directed edge represents a dependency relationship
with a configured retry count and timeout.

For an edge from service u to service v:

    Maximum attempts = configured retries + 1

The theoretical invocation count propagates through
the graph in topological order.

    A(v) = sum(A(u) * maximum_attempts(u, v))

The entrypoint is initialized with the number of
submitted root requests.

The total invocation count is:

    Total invocations = sum(A(v))

Observed invocation amplification is defined as:

    Amplification = total invocations / root requests

### Theoretical Results

For 100 root requests:

| Retry cap per edge | Total invocations | Amplification |
|---|---:|---:|
| 0 | 700 | 7x |
| 1 | 3500 | 35x |
| 2 | 10300 | 103x |

The theoretical maximum assumes that all applicable
dependency attempts are exhausted.

Actual execution may terminate earlier, depending
on successful responses, failure propagation,
deadlines and resilience state.

The theoretical maximum of 103x must therefore
not be confused with the observed baseline
complete-outage amplification of 85x.

## 5. Distributed System Architecture

The experimental environment contains six services.

```mermaid
flowchart TD
    G[Gateway] --> O[Orders]
    O --> I[Inventory]
    O --> P[Payment]
    I --> D[Database]
    P --> D
    P --> B[Bank API]
```

| Service | Responsibility |
|---|---|
| Gateway | Root request entrypoint |
| Orders | Business request orchestration |
| Inventory | Inventory dependency simulation |
| Payment | Payment dependency simulation |
| Database | Shared downstream dependency |
| Bank API | External dependency simulation |

The database is reachable through multiple dependency
paths, making it a useful target for investigating
retry amplification.

Each service exposes operational endpoints for
health checks, metrics and controlled fault injection.

The laboratory supports native Python execution
and containerized execution using Docker Compose.

## 6. Baseline Investigation

The initial execution mode uses independent retries
on service dependency calls.

It does not apply coordinated deadline propagation,
circuit breaking or retry budgets.

This immediate-retry baseline is a simple reference
policy, not a comparison against all established
production retry implementations.

A healthy request produces seven service invocations.

During a complete database outage, the recorded
baseline Docker experiments produced:

| Metric | Mean per 100 root requests |
|---|---:|
| Total service invocations | 8500 |
| Total retries | 5000 |
| Database invocations | 5400 |
| Invocation amplification | 85x |
| Successful root requests | 0 |

This demonstrates that additional retry activity
does not necessarily produce additional successful
business requests.

## 7. Resilience Solution

RetryGuard introduces four complementary mechanisms.

### 7.1 Exponential Backoff and Jitter

Retry attempts are delayed using a configurable
exponential backoff policy.

The maximum delay is capped.

Full jitter randomizes the delay within the
calculated backoff interval.

This reduces synchronization between retrying callers.

### 7.2 Circuit Breaker

The circuit breaker tracks dependency failures
and transitions between three states:

- CLOSED: requests are permitted.
- OPEN: dependency attempts are rejected.
- HALF_OPEN: a controlled recovery probe is permitted.

Generation tokens prevent stale outcomes from
incorrectly modifying newer circuit states.

### 7.3 Retry Budget

The retry budget limits additional retry activity
using a bounded token balance.

Logical dependency requests replenish tokens
according to a configured retry ratio.

Additional attempts consume tokens.

Retries are rejected when insufficient tokens remain.

### 7.4 Deadline Propagation

A request carries an absolute deadline across
service boundaries.

Each protected service derives an effective
deadline from its local configuration and
the inherited deadline.

Dependency attempt timeouts are bounded by
the remaining request time.

Retries are avoided when insufficient time
remains for backoff and another useful attempt.

Local cancellation does not guarantee that
remote processing has stopped.

## 8. Initial Policy Limitations

Introducing resilience mechanisms alone does not
guarantee improved application availability.

The initial protected policy was effective at
containing severe failures but performed poorly
under some partial-failure conditions.

This motivated a transition from manually selected
parameters to experimental policy optimization.

The engineering objective became:

Preserve useful successful processing while
constraining unnecessary downstream work.

## 9. Multi-Objective Policy Optimization

Four policy parameters were varied:

- Circuit breaker failure threshold.
- Circuit breaker recovery timeout.
- Retry ratio.
- Base retry delay.

A discrete grid search evaluated 16 configurations.

Seven experimental constraints were applied
to determine feasibility.

Twelve candidates satisfied the screening
feasibility requirements.

Three candidates belonged to the Pareto frontier.

Four candidates underwent extended validation,
including an additional alternative candidate.

### Extended Validation Results

| Candidate | Mean constraints | Worst-case constraints |
|---|---:|---:|
| 004 | 7/7 | 7/7 |
| 007 | 7/7 | 6/7 |
| 011 | 7/7 | 6/7 |
| 012 | 7/7 | 7/7 |

Candidates 007 and 011 exceeded the partial-failure
amplification constraint in at least one trial.

This demonstrates why average performance alone
is insufficient for policy selection.

## 10. Recommended Policy

Candidate 004 was selected as the recommended
experimental configuration.

| Parameter | Value |
|---|---:|
| Base retry delay | 25 ms |
| Maximum retry delay | 2000 ms |
| Failure threshold | 15 |
| Recovery timeout | 0.5 seconds |
| Retry ratio | 1.0 |
| Budget capacity | 20 |
| Initial tokens | 5 |
| Request deadline | 1900 ms |
| Minimum attempt duration | 50 ms |

Candidate 012 remains available as an alternative.

Its circuit breaker failure threshold is 20.

All other listed parameters are identical.

These configurations are workload-specific
experimental recommendations.

## 11. Docker Benchmark Results

The comparative Docker experiments used five
failure scenarios, three trials per scenario
per execution mode, and 100 root requests per trial.

### Complete Database Outage

| Metric | Baseline | Protected |
|---|---:|---:|
| Amplification | 85.00x | 1.99x |
| Total invocations | 8500 | 199.33 |
| Total retries | 5000 | 31.33 |
| Database invocations | 5400 | 31.33 |
| Success rate | 0% | 0% |

![Outage amplification comparison](../assets/benchmarks/docker/amplification.png)

### Slow Database: Time-to-Fail

| Metric | Baseline | Protected |
|---|---:|---:|
| P95 time-to-fail | 6045.18 ms | 1914.84 ms |
| Amplification | 85.00x | 2.84x |
| Success rate | 0% | 0% |

![Tail latency comparison](../assets/benchmarks/docker/p95_ms.png)

The protected system limits failure-related work
and returns failed responses more quickly.

It does not restore availability while a required
dependency remains completely unavailable.

## 12. Performance Trade-Offs

The optimized policy preserved the observed
100% success rate during healthy, 10% failure
and 50% failure Docker scenarios.

However, resilience mechanisms introduce costs.

At 50% database failure probability:

| Metric | Baseline | Protected |
|---|---:|---:|
| Success rate | 100% | 100% |
| Throughput (req/s) | 583.97 | 236.72 |
| P95 latency (ms) | 30.37 | 103.39 |
| Amplification | 9.23x | 9.54x |

Protected throughput decreased by approximately
59% in this scenario.

The experimental results demonstrate a trade-off
between partial-failure performance and severe
failure containment.

No retry budget rejections were observed during
the comparative Docker experiments.

The combined results cannot establish the
independent contribution of every mechanism.

## 13. Sustained Recovery

The final candidates were evaluated under
sustained healthy, outage and recovery workloads.

Circuit breaker state was retained across
phase transitions.

| Metric | Candidate 004 | Candidate 012 |
|---|---:|---:|
| Automatic recovery | 3/3 | 3/3 |
| Outage amplification | 1.00556x | 1.00597x |
| Recovery success | 95.22% | 96.10% |
| Recovery success standard deviation | 0.55 pp | 3.04 pp |
| Mean recovery time | 2.070 s | 2.076 s |

Candidate 004 was selected for its Pareto-optimal
screening performance, strict validation feasibility
and lower observed recovery availability variability.

Candidate 012 achieved higher mean recovery
availability.

Statistical superiority has not been established.

Recovery time is measured using observation windows
rather than exact internal state-transition timestamps.

## 14. Engineering Quality

RetryGuard includes automated checks for:

- Configuration validation.
- Graph analysis correctness.
- Retry amplification calculations.
- Circuit breaker state transitions.
- Retry budget behavior.
- Deadline enforcement.
- Resilience policy configuration.
- Benchmark statistics.
- Deterministic documentation generation.
- Docker integration.
- Dependency security.

The latest verified local test suite contains
454 passing tests.

Branch-inclusive coverage of the retryguard package
is 85.72%, exceeding the configured 85% threshold.

GitHub Actions validates Python 3.11 and Python 3.12,
baseline and protected Docker execution, and known
runtime dependency vulnerabilities.

## 15. Security and Operational Boundaries

The runtime installation is separated from
optional benchmark visualization dependencies.

This reduces unnecessary runtime dependency exposure.

Containers execute using a non-root application user.

Published service ports are bound to localhost
in the supplied Compose configuration.

The laboratory is intended for controlled
development and experimental environments.

Fault injection and administrative endpoints
are not authenticated.

The project must not be treated as a hardened
production deployment.

Dependency audits do not constitute a comprehensive
security assessment.

## 16. Engineering Lessons

### Retries are not free

Additional attempts consume service capacity
and may amplify downstream degradation.

### Availability and containment are different

A system can successfully contain a failure
while still returning unsuccessful business responses.

### Mean performance is insufficient

Worst observed trial results can reveal
constraint violations hidden by averages.

### Resilience requires coordination

Backoff, circuit breaking, retry budgets and
deadlines address different failure characteristics.

### Performance claims require evidence

Theoretical bounds, measured outcomes and
production guarantees must remain distinct.

### Optimization is workload-dependent

A policy selected for one workload may perform
differently under another workload.

## 17. Limitations and Future Work

The experiments use a local six-service laboratory
and closed-loop workload generation.

Comparative Docker results are based on three trials
per scenario and execution mode.

Formal confidence intervals and independent mechanism
effect estimates have not been established.

Policy tuning and finalist validation used the same
laboratory environment, introducing selection bias
and limiting claims of generalizability.

Future investigations could include:

- Open-loop workload generation.
- Larger service dependency graphs.
- Multi-host deployments.
- Controlled resource saturation.
- Full factorial mechanism ablation experiments.
- Stronger industry-inspired retry baselines.
- Pilot-based statistical sample size planning.
- Trial-level bootstrap confidence intervals.
- Independent held-out topology validation.
- Mathematical model-versus-measurement validation.
- Distributed tracing integration.
- Adaptive resilience policies.
- Longer experiments and statistical inference.
- Authenticated operational endpoints.

These are potential extensions, not currently
implemented capabilities.

## 18. Conclusion

RetryGuard demonstrates an engineering workflow
that combines mathematical modelling, distributed
system implementation, controlled fault injection,
experimental analysis and policy optimization.

The results show substantial containment of
retry amplification during severe dependency
failures under the tested conditions.

The project also exposes the performance costs,
measurement limitations and policy trade-offs
that must be considered when designing resilient
distributed applications.

## 19. Supporting Documentation

- [System architecture](architecture.md)
- [Resilience design](resilience-design.md)
- [Request lifecycle](request-lifecycle.md)
- [Benchmark report](benchmarks.md)
- [Optimization design](optimization-design.md)
- [Recovery analysis](recovery-analysis.md)
- [Engineering quality](engineering-quality.md)
- [Security audit](security-audit.md)
