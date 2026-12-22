# RetryGuard — Sustained Recovery Analysis

## 1. Objective

Fixed-request benchmarks evaluate resilience under
individual failure scenarios.

Sustained recovery experiments additionally evaluate
whether the system automatically restores successful
processing after an injected dependency outage ends.

## 2. Experimental Lifecycle

```mermaid
flowchart LR
    A[Healthy workload] --> B[Inject database outage]
    B --> C[Failure containment]
    C --> D[Remove injected failure]
    D --> E[Circuit breaker recovery]
    E --> F[Successful request windows]
    F --> G[Confirm automatic recovery]
```

The experiments use three workload phases:

| Phase | Database failure probability |
|---|---:|
| Healthy | 0% |
| Outage | 100% |
| Recovery | 0% |

Resilience state is retained across the phase transitions.

Automatic recovery is evaluated without manually
resetting circuit breakers between phases.

## 3. Candidate Configurations

| Parameter | Candidate 004 | Candidate 012 |
|---|---:|---:|
| Base delay (ms) | 25 | 25 |
| Maximum delay (ms) | 2000 | 2000 |
| Failure threshold | 15 | 20 |
| Recovery timeout (s) | 0.5 | 0.5 |
| Retry ratio | 1.0 | 1.0 |
| Budget capacity | 20 | 20 |
| Initial tokens | 5 | 5 |
| Deadline (ms) | 1900 | 1900 |
| Minimum attempt duration (ms) | 50 | 50 |

The circuit breaker failure threshold is the only
configuration difference between these two policies.

## 4. Recovery Criteria

Recovery detection uses consecutive healthy observation
windows rather than a single successful request.

The recovery tracker requires three consecutive windows
with at least 99% success and no observed open or
half-open circuit breakers.

Recovery time identifies the end of the first window
in the qualifying sequence.

Confirmation time identifies when the required
sequence has been completed.

These are window-based measurements, not exact
timestamps of internal circuit state transitions.

## 5. Sustained Experiment Results

Three recovery trials were conducted per candidate.

| Metric | Candidate 004 | Candidate 012 |
|---|---:|---:|
| Healthy success (%) | 100.00 | 100.00 |
| Healthy goodput (req/s) | 457.427 | 462.542 |
| Outage amplification | 1.005562 | 1.005972 |
| Recovery success (%) | 95.221 | 96.105 |
| Recovery goodput (req/s) | 466.702 | 467.498 |
| Recovery failed requests | 688.00 | 557.33 |
| Recovery time (s) | 2.069809 | 2.076477 |
| Confirmation time (s) | 4.151291 | 4.151615 |
| Automatic recovery | 3/3 | 3/3 |

All numerical results are trial means.

Confirmation-time statistics contain two recorded
samples per candidate. Other listed numerical metrics
contain three samples per candidate.

Automatic recovery counts are reported separately
from confirmation-time sample counts.

## 6. Recovery Availability Variability

| Statistic | Candidate 004 | Candidate 012 |
|---|---:|---:|
| Mean success (%) | 95.2207 | 96.1049 |
| Standard deviation (percentage points) | 0.5507 | 3.0435 |
| Minimum success (%) | 94.8561 | 92.7917 |
| Maximum success (%) | 95.8541 | 98.7762 |

Candidate 004 exhibited lower observed recovery
availability variability.

Candidate 012 exhibited higher mean recovery
availability and fewer mean recovery failures.

These observations are descriptive statistics.
Three trials per candidate are insufficient to
establish statistical superiority.

## 7. Failure Containment

Both candidates achieved sustained outage
amplification close to one invocation per root request.

This indicates that most requests during the
established outage were contained near the entrypoint.

It does not indicate successful business processing
during the outage.

Short fixed-request benchmarks and sustained
outage experiments measure different workload
conditions and should not be treated as directly
interchangeable.

## 8. Final Engineering Decision

Candidate 004 is the recommended configuration.

The selection prioritizes:

- Pareto-optimal screening performance.
- Strict feasibility in extended validation.
- Low complete-outage amplification.
- Lower observed recovery availability variability.
- Automatic recovery in all three sustained trials.

Candidate 012 is retained as an alternative for
workloads prioritizing higher observed mean recovery
availability.

## 9. Limitations

- Three sustained trials per candidate.
- Closed-loop workload.
- Observation windows introduce timing granularity.
- Metric collection introduces measurement overhead.
- Distributed snapshots are not atomic.
- Short-lived circuit transitions may be missed.
- Confirmation-time sample counts are incomplete.
- No statistical superiority or production guarantees.

## 10. Experimental Evidence

- [Recovery comparison](../experiments/recovery/comparison.json)
- [Policy selection decision](../experiments/recovery/decision.md)
- [Optimization design](optimization-design.md)
- [Recommended policy](../configs/policies/recommended.yaml)
- [Alternative policy](../configs/policies/alternative.yaml)
- [Benchmark report](benchmarks.md)
