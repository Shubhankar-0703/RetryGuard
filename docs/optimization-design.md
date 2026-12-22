# RetryGuard — Policy Optimization Design

## 1. Objective

RetryGuard treats resilience policy selection as a constrained
multi-objective optimization problem.

The objective is not simply to minimize retries. A useful policy
must preserve availability during partial failures while limiting
failure amplification and tail latency during severe degradation.

## 2. Optimization Pipeline

```mermaid
flowchart TD
    A[Define search space] --> B[Generate 16 candidates]
    B --> C[Execute screening experiments]
    C --> D[Evaluate constraints]
    D --> E{Feasible?}
    E -->|No| F[Exclude from Pareto frontier]
    E -->|Yes| G[12 feasible candidates]
    G --> H[Pareto dominance analysis]
    H --> I[3 Pareto-optimal candidates]
    I --> J[Extended validation]
    K[Alternative candidate 012] --> J
    J --> L[4 finalists and 100 trials]
    L --> M[Worst-case constraint evaluation]
    M --> N[Candidates 004 and 012]
    N --> O[Sustained recovery experiments]
    O --> P[Recommended and alternative policies]
```

## 3. Search Space

Four policy parameters were varied across two values each.

| Parameter | Values |
|---|---|
| Circuit breaker failure threshold | 15, 20 |
| Recovery timeout | 0.5, 1.0 seconds |
| Retry ratio | 0.5, 1.0 |
| Base retry delay | 10, 25 milliseconds |

The Cartesian product produces 2^4 = 16 candidates.

Other settings remained fixed:

| Parameter | Value |
|---|---:|
| Maximum retry delay | 2000 ms |
| Retry budget capacity | 20 |
| Initial retry tokens | 5 |
| Request deadline | 1900 ms |
| Minimum attempt duration | 50 ms |

## 4. Feasibility Constraints

| Scenario | Metric | Constraint |
|---|---|---|
| Healthy | Success rate | >= 100% |
| 10% failure | Success rate | >= 99% |
| 50% failure | Success rate | >= 95% |
| 50% failure | Amplification | <= 10x |
| 50% failure | P95 latency | <= 500 ms |
| Complete outage | Amplification | <= 5x |
| Slow database | P95 latency | <= 2000 ms |

These thresholds are experimental design targets,
not production service-level guarantees.

## 5. Multi-Objective Optimization

The objective vector contains:

- Failure rate
- Partial-failure P95 latency
- Partial-failure amplification
- Complete-outage amplification

All four objectives are minimized.

A feasible candidate dominates another candidate if
it is no worse on every objective and strictly better
on at least one objective.

The Pareto frontier contains feasible candidates
that are not dominated by another feasible candidate.

## 6. Screening Results

| Measurement | Count |
|---|---:|
| Evaluated candidates | 16 |
| Feasible candidates | 12 |
| Infeasible candidates | 4 |
| Pareto-optimal candidates | 3 |

### Pareto Frontier

| Candidate | Failure rate | P95 (ms) | Partial amplification | Outage amplification |
|---|---:|---:|---:|---:|
| 004 | 0 | 91.81 | 9.36 | 1.97 |
| 007 | 0 | 71.21 | 9.13 | 2.09 |
| 011 | 0 | 66.87 | 9.46 | 2.33 |

Candidate 004 provides the lowest outage amplification
among the screening frontier candidates.

Candidate 007 provides the lowest partial amplification.

Candidate 011 provides the lowest partial-failure P95 latency.

No single frontier candidate minimizes every objective.

## 7. Extended Finalist Validation

Four candidates underwent extended validation.

Candidate 012 was included as an alternative despite
not belonging to the screening Pareto frontier.

Each candidate was evaluated across five scenarios,
with five trials per scenario, 100 requests per trial,
and concurrency of 10.

Total trials: 4 x 5 x 5 = 100.

Total root requests: 100 x 100 = 10000.

### Mean Results

| Metric | 004 | 007 | 011 | 012 |
|---|---:|---:|---:|---:|
| Partial success (%) | 100 | 100 | 100 | 100 |
| Partial P95 (ms) | 95.828 | 52.136 | 58.916 | 100.444 |
| Partial amplification | 9.452 | 9.438 | 9.630 | 9.530 |
| Outage amplification | 1.980 | 2.030 | 2.312 | 2.266 |
| Slow database P95 (ms) | 1910.690 | 1911.142 | 1912.042 | 1912.654 |

### Worst-Case Evaluation

| Candidate | Mean constraints | Worst-case constraints | Strict feasibility |
|---|---:|---:|---|
| 004 | 7/7 | 7/7 | Yes |
| 007 | 7/7 | 6/7 | No |
| 011 | 7/7 | 6/7 | No |
| 012 | 7/7 | 7/7 | Yes |

Candidates 007 and 011 exceeded the partial-failure
amplification limit of 10 in at least one trial.

Their worst observed amplification values were
10.01 and 10.10 respectively.

Candidate 004 recorded a worst observed partial
amplification of 9.86.

Candidate 012 recorded a worst observed partial
amplification of 9.73.

Strict feasibility applies only to the observed
validation trials, not every possible workload.

## 8. Final Policy Selection

Candidates 004 and 012 proceeded to sustained recovery
experiments.

Candidate 004 was selected as the recommended policy,
prioritizing severe-failure containment and lower
observed recovery availability variability.

Candidate 012 remains an alternative with higher
observed mean recovery availability.

## 9. Limitations

- Finite discrete search space.
- No guarantee of global optimality.
- Limited repetitions per candidate.
- Random failure realizations may differ.
- Workload-specific feasibility constraints.
- No statistical proof of policy superiority.
- No production performance guarantees.

## 10. Experimental Evidence

- [Search results](../experiments/search/grid_001/search_results.json)
- [Pareto analysis](../experiments/search/grid_001/pareto_report.json)
- [Finalist validation](../experiments/validation/final_001/validation_results.json)
- [Recommended policy](../configs/policies/recommended.yaml)
- [Alternative policy](../configs/policies/alternative.yaml)
- [Benchmark report](benchmarks.md)
- [Recovery analysis](recovery-analysis.md)
