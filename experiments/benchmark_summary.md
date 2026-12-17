# RetryGuard Performance Benchmark

## Experimental Setup

- Six independent HTTP microservices
- 100 gateway requests per experiment
- Concurrency: 10
- Two retries per dependency
- Five failure scenarios
- Localhost execution

## Observed Results

| Scenario | Success % | Req/s | P50 ms | P95 ms | P99 ms | Invocations | Retries | Amplification |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Healthy | 100 | 288.04 | 27.4 | 73.05 | 92.04 | 700 | 0 | 7x |
| 10% failure | 100 | 321.00 | 24.97 | 55.39 | 64.26 | 722 | 22 | 7.22x |
| 50% failure | 100 | 267.89 | 26.94 | 83.42 | 102.00 | 923 | 186 | 9.23x |
| 100% failure | 0 | 33.78 | 291.07 | 346.76 | 369.62 | 8500 | 5000 | 85x |
| Slow database | 0 | 1.66 | 6020.85 | 6040.45 | 6042.78 | 8500 | 5000 | 85x |

## Key Findings

1. Retries recovered all gateway requests during the
   observed 10% and 50% database failure experiments.

2. Complete database failure generated 85 service
   invocations per original gateway request.

3. Complete failure increased traffic by 12.14 times
   relative to healthy execution.

4. A slow database reduced throughput by 99.42%.

5. Slow database P99 latency increased by 65.65 times.

6. All 5400 database operations completed successfully
   during the slow database experiment, despite all
   100 gateway requests failing.

7. Healthy dependencies experienced collateral load.

## Limitations

- Each scenario was executed once.
- Measurements were collected on localhost.
- Random failure injection was not seeded.
- CPU and memory utilization were not measured.
- Latency percentiles include failed requests.
- Results are not production performance guarantees.
- Additional repeated benchmarks are required.

## Next Phase

Implement resilience mechanisms and compare their
effectiveness against these baseline measurements.
