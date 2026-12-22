# RetryGuard Docker Benchmark Report

## Experimental comparison

| Scenario | Metric | Baseline | Protected |
|---|---|---:|---:|
| healthy | success_rate | 100.0000 | 100.0000 |
| healthy | throughput | 730.2900 | 563.5667 |
| healthy | p95_ms | 22.6967 | 31.3233 |
| healthy | p99_ms | 25.7700 | 35.7633 |
| healthy | total_invocations | 700.0000 | 700.0000 |
| healthy | total_retries | 0.0000 | 0.0000 |
| healthy | amplification | 7.0000 | 7.0000 |
| healthy | database_invocations | 200.0000 | 200.0000 |
| healthy | bank_api_invocations | 100.0000 | 100.0000 |
| failure_10 | success_rate | 100.0000 | 100.0000 |
| failure_10 | throughput | 722.7900 | 668.7900 |
| failure_10 | p95_ms | 24.6833 | 30.9933 |
| failure_10 | p99_ms | 30.6533 | 45.7100 |
| failure_10 | total_invocations | 722.3333 | 728.3333 |
| failure_10 | total_retries | 22.3333 | 27.0000 |
| failure_10 | amplification | 7.2233 | 7.2833 |
| failure_10 | database_invocations | 222.3333 | 227.0000 |
| failure_10 | bank_api_invocations | 100.0000 | 100.6667 |
| failure_50 | success_rate | 100.0000 | 100.0000 |
| failure_50 | throughput | 583.9667 | 236.7233 |
| failure_50 | p95_ms | 30.3733 | 103.3867 |
| failure_50 | p99_ms | 38.5500 | 134.0133 |
| failure_50 | total_invocations | 923.3333 | 954.0000 |
| failure_50 | total_retries | 187.3333 | 207.6667 |
| failure_50 | amplification | 9.2333 | 9.5400 |
| failure_50 | database_invocations | 387.3333 | 408.0000 |
| failure_50 | bank_api_invocations | 112.0000 | 114.3333 |
| failure_100 | success_rate | 0.0000 | 0.0000 |
| failure_100 | throughput | 53.8433 | 744.7967 |
| failure_100 | p95_ms | 219.3733 | 95.3767 |
| failure_100 | p99_ms | 236.4667 | 119.4900 |
| failure_100 | total_invocations | 8500.0000 | 199.3333 |
| failure_100 | total_retries | 5000.0000 | 31.3333 |
| failure_100 | amplification | 85.0000 | 1.9933 |
| failure_100 | database_invocations | 5400.0000 | 31.3333 |
| failure_100 | bank_api_invocations | 900.0000 | 17.0000 |
| slow_database | success_rate | 0.0000 | 0.0000 |
| slow_database | throughput | 1.6600 | 31.3467 |
| slow_database | p95_ms | 6045.1767 | 1914.8367 |
| slow_database | p99_ms | 6048.3333 | 1917.1433 |
| slow_database | total_invocations | 8500.0000 | 284.0000 |
| slow_database | total_retries | 5000.0000 | 46.0000 |
| slow_database | amplification | 85.0000 | 2.8400 |
| slow_database | database_invocations | 5400.0000 | 70.3333 |
| slow_database | bank_api_invocations | 900.0000 | 27.3333 |

## Policy validation

| Scenario | Metric | Target | Mean | Worst | Result |
|---|---|---|---:|---:|---|
| healthy | success_rate | >= 100 | 100.0000 | 100.0000 | PASS |
| failure_10 | success_rate | >= 99 | 100.0000 | 100.0000 | PASS |
| failure_50 | success_rate | >= 95 | 100.0000 | 100.0000 | PASS |
| failure_50 | amplification | <= 10 | 9.5400 | 9.6700 | PASS |
| failure_50 | p95_ms | <= 500 | 103.3867 | 131.2300 | PASS |
| failure_100 | amplification | <= 5 | 1.9933 | 2.0200 | PASS |
| slow_database | p95_ms | <= 2000 | 1914.8367 | 1916.7700 | PASS |

Mean validation: 7/7

Strict validation: 7/7

## Limitations

- Local containerized experimental environment.
- Three trials per scenario.
- Randomized failure injection.
- Throughput includes unsuccessful requests.
- Results do not establish production guarantees.
