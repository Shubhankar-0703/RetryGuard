# RetryGuard — Experimental Benchmark Report

## 1. Executive Summary

This report compares baseline and protected execution
using recorded Docker benchmark experiments.

| Measurement | Baseline | Protected | Relative change |
|---|---:|---:|---:|
| 50% failure amplification | 9.23 | 9.54 | +3% |
| 50% failure P95 latency (ms) | 30.37 | 103.39 | +240% |
| 50% failure completion throughput (req/s) | 583.97 | 236.72 | -59% |
| Complete outage amplification | 85.00 | 1.99 | -98% |
| Complete outage retries | 5,000.00 | 31.33 | -99% |
| Complete outage database invocations | 5,400.00 | 31.33 | -99% |
| Slow database P95 time-to-fail (ms) | 6,045.18 | 1,914.84 | -68% |

Both modes achieved 100% observed success in healthy
and partial-failure scenarios.

Protected execution incurred higher latency and lower
completion throughput during partial failures.

Both modes recorded zero successful root requests
during complete outage and slow database scenarios.

Executive summary changes are rounded descriptive
estimates based on three trials per experimental cell.
They are not confidence intervals or universal guarantees.

Reduced amplification demonstrates failure containment,
not restored end-to-end availability.

The baseline uses immediate retries without the combined
protected-mode mechanisms. It is a simple reference policy,
not a representative comparison against all production
retry implementations.

## 2. Experimental Methodology

| Parameter | Value |
|---|---|
| Runtime | Docker Compose |
| Services | 6 |
| Execution modes | Baseline and protected |
| Scenarios | 5 |
| Trials per scenario per mode | 3 |
| Requests per trial | 100 |
| Concurrency | 10 |
| Total trials | 30 |
| Total root requests | 3000 |
| Workload model | Closed-loop |

The workload parameters above describe the recorded
comparative experiment design.

### Failure Scenarios

| Scenario | Failure probability | Injected latency |
|---|---:|---:|
| Healthy | 0% | 0 ms |
| Failure 10 | 10% | 0 ms |
| Failure 50 | 50% | 0 ms |
| Failure 100 | 100% | 0 ms |
| Slow database | 0% | 1200 ms |

Failures and latency are injected into the database.

## 3. Metric Definitions

- Success rate: successful root requests divided by
  submitted root requests.
- Completion throughput: completed root requests
  per second, including failed requests.
- Goodput: successful root requests per second.
- Amplification: observed service invocations divided
  by submitted root requests.
- P95 and P99: per-trial latency percentiles.

Reported means of trial percentiles are not pooled
percentiles calculated across all individual requests.

## 4. Comparative Results

All values below are means across three trials.
Positive change indicates an increase in the metric;
negative change indicates a decrease.

### 4.1 Success rate (%)

| Scenario | Baseline | Protected | Change (%) |
|---|---:|---:|---:|
| Healthy | 100.00 | 100.00 | +0.00% |
| 10% database failure | 100.00 | 100.00 | +0.00% |
| 50% database failure | 100.00 | 100.00 | +0.00% |
| Complete database outage | 0.00 | 0.00 | N/A |
| Slow database | 0.00 | 0.00 | N/A |

### 4.2 Completion throughput (req/s)

| Scenario | Baseline | Protected | Change (%) |
|---|---:|---:|---:|
| Healthy | 730.29 | 563.57 | -22.83% |
| 10% database failure | 722.79 | 668.79 | -7.47% |
| 50% database failure | 583.97 | 236.72 | -59.46% |
| Complete database outage | 53.84 | 744.80 | +1283.27% |
| Slow database | 1.66 | 31.35 | +1788.36% |

### 4.3 P95 latency (ms)

| Scenario | Baseline | Protected | Change (%) |
|---|---:|---:|---:|
| Healthy | 22.70 | 31.32 | +38.01% |
| 10% database failure | 24.68 | 30.99 | +25.56% |
| 50% database failure | 30.37 | 103.39 | +240.39% |
| Complete database outage | 219.37 | 95.38 | -56.52% |
| Slow database | 6,045.18 | 1,914.84 | -68.32% |

### 4.4 P99 latency (ms)

| Scenario | Baseline | Protected | Change (%) |
|---|---:|---:|---:|
| Healthy | 25.77 | 35.76 | +38.78% |
| 10% database failure | 30.65 | 45.71 | +49.12% |
| 50% database failure | 38.55 | 134.01 | +247.64% |
| Complete database outage | 236.47 | 119.49 | -49.47% |
| Slow database | 6,048.33 | 1,917.14 | -68.30% |

### 4.5 Invocation amplification

| Scenario | Baseline | Protected | Change (%) |
|---|---:|---:|---:|
| Healthy | 7.00 | 7.00 | +0.00% |
| 10% database failure | 7.22 | 7.28 | +0.83% |
| 50% database failure | 9.23 | 9.54 | +3.32% |
| Complete database outage | 85.00 | 1.99 | -97.65% |
| Slow database | 85.00 | 2.84 | -96.66% |

### 4.6 Total invocations

| Scenario | Baseline | Protected | Change (%) |
|---|---:|---:|---:|
| Healthy | 700.00 | 700.00 | +0.00% |
| 10% database failure | 722.33 | 728.33 | +0.83% |
| 50% database failure | 923.33 | 954.00 | +3.32% |
| Complete database outage | 8,500.00 | 199.33 | -97.65% |
| Slow database | 8,500.00 | 284.00 | -96.66% |

### 4.7 Total retries

| Scenario | Baseline | Protected | Change (%) |
|---|---:|---:|---:|
| Healthy | 0.00 | 0.00 | N/A |
| 10% database failure | 22.33 | 27.00 | +20.90% |
| 50% database failure | 187.33 | 207.67 | +10.85% |
| Complete database outage | 5,000.00 | 31.33 | -99.37% |
| Slow database | 5,000.00 | 46.00 | -99.08% |

### 4.8 Database invocations

| Scenario | Baseline | Protected | Change (%) |
|---|---:|---:|---:|
| Healthy | 200.00 | 200.00 | +0.00% |
| 10% database failure | 222.33 | 227.00 | +2.10% |
| 50% database failure | 387.33 | 408.00 | +5.34% |
| Complete database outage | 5,400.00 | 31.33 | -99.42% |
| Slow database | 5,400.00 | 70.33 | -98.70% |

### 4.9 Bank API invocations

| Scenario | Baseline | Protected | Change (%) |
|---|---:|---:|---:|
| Healthy | 100.00 | 100.00 | +0.00% |
| 10% database failure | 100.00 | 100.67 | +0.67% |
| 50% database failure | 112.00 | 114.33 | +2.08% |
| Complete database outage | 900.00 | 17.00 | -98.11% |
| Slow database | 900.00 | 27.33 | -96.96% |

## 5. Protected-Mode Variability

| Scenario | Metric | Mean | Std. dev. | Min | Max |
|---|---|---:|---:|---:|---:|
| Healthy | amplification | 7.00 | 0.00 | 7.00 | 7.00 |
| Healthy | p95_ms | 31.32 | 14.84 | 22.07 | 48.44 |
| Healthy | throughput | 563.57 | 157.17 | 388.33 | 692.08 |
| 10% database failure | amplification | 7.28 | 0.06 | 7.21 | 7.32 |
| 10% database failure | p95_ms | 30.99 | 3.05 | 28.92 | 34.50 |
| 10% database failure | throughput | 668.79 | 110.04 | 547.36 | 761.89 |
| 50% database failure | amplification | 9.54 | 0.13 | 9.41 | 9.67 |
| 50% database failure | p95_ms | 103.39 | 24.32 | 86.33 | 131.23 |
| 50% database failure | throughput | 236.72 | 38.75 | 201.51 | 278.23 |
| Complete database outage | amplification | 1.99 | 0.03 | 1.97 | 2.02 |
| Complete database outage | p95_ms | 95.38 | 4.61 | 91.16 | 100.30 |
| Complete database outage | throughput | 744.80 | 20.76 | 724.75 | 766.20 |
| Slow database | amplification | 2.84 | 0.01 | 2.83 | 2.85 |
| Slow database | p95_ms | 1914.84 | 2.18 | 1912.47 | 1916.77 |
| Slow database | throughput | 31.35 | 2.14 | 28.88 | 32.75 |

Observed ranges are not confidence intervals.

## 6. Resilience Mechanism Observability

| Scenario | Circuit rejections | Budget rejections |
|---|---:|---:|
| Healthy | 0.00 | 0.00 |
| 10% database failure | 0.00 | 0.00 |
| 50% database failure | 0.00 | 0.00 |
| Complete database outage | 163.00 | 0.00 |
| Slow database | 152.33 | 0.00 |

## 7. Benchmark Visualizations

### Invocation Amplification

![Invocation Amplification](../assets/benchmarks/docker/amplification.png)

### P95 Latency

![P95 Latency](../assets/benchmarks/docker/p95_ms.png)

### P99 Latency

![P99 Latency](../assets/benchmarks/docker/p99_ms.png)

### Retry Volume

![Retry Volume](../assets/benchmarks/docker/total_retries.png)

### Success Rate

![Success Rate](../assets/benchmarks/docker/success_rate.png)

### Completion Throughput

![Completion Throughput](../assets/benchmarks/docker/throughput.png)

### Database Invocations

![Database Invocations](../assets/benchmarks/docker/database_invocations.png)

### Bank API Invocations

![Bank API Invocations](../assets/benchmarks/docker/bank_api_invocations.png)

## 8. Experimental Findings

### Healthy and Partial-Failure Behavior

The recommended policy preserved observed success
rates in healthy and partial-failure scenarios.

Partial failures incurred additional latency and
lower completion throughput in protected mode.

### Severe Failure Containment

Protected execution reduced invocation amplification
and retry volume during complete database failure.

### Slow Dependency Containment

Protected execution reduced P95 time-to-fail and
invocation amplification during slow database trials.

Neither mode successfully completed root requests.
The protected request deadline is 1900 ms.
The observed time-to-fail is consistent with deadline
enforcement, but its independent contribution has not
been isolated experimentally.

This is not an improvement in successful request latency.

### Retry Budget Interpretation

No retry budget rejections were observed in these
comparative Docker experiments.

The results do not independently establish the
retry budget's contribution to failure containment.

## 9. Limitations

- Three trials per scenario and execution mode.
- Local containerized experimental environment.
- Closed-loop workload rather than open-loop arrivals.
- No claim of production-scale performance.
- No comprehensive mechanism ablation study.
- No formal confidence intervals for comparative effects.
- Immediate retries provide a simple reference baseline.
- Policy selection and validation used the same laboratory.
- No independent held-out topology validation.
- Individual mechanism contributions remain unestablished.
- Random failure realizations may differ across trials.
- Complete outages remain unavailable.
- Faster failed requests do not imply improved goodput.

## 10. Experimental Evidence

- [Baseline summary](../experiments/docker/comparative/baseline/all_summary.json)
- [Protected summary](../experiments/docker/comparative/protected/all_summary.json)
- [Recommended policy](../configs/policies/recommended.yaml)
- [System architecture](architecture.md)
- [Resilience design](resilience-design.md)

## 11. Regenerate This Report

From the repository root:

```bash
python scripts/generate_benchmark_docs.py
```

The generator reads existing experimental evidence.
It does not rerun experiments or modify raw results.
