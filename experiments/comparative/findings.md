# Comparative Benchmark Findings

## Methodology

- Two execution modes
- Five database failure scenarios
- Three trials per scenario and mode
- 100 gateway requests per trial
- Concurrency of 10
- 30 total trials
- 3000 total gateway requests

## Key Results

- Complete outage amplification: 85x to 1.55x
- Complete outage amplification reduction: 98.18%
- Complete outage retry reduction: 99.96%
- Slow database amplification reduction: 98.07%
- Slow database P95 latency reduction: 80.19%
- Healthy success rate maintained at 100%
- 10% failure success rate maintained at 100%

## Identified Trade-offs

- Healthy throughput decreased by 4.54%.
- Backoff increased latency during minor failures.
- At 50% failure probability, protected success
  rate decreased from 100% to 4.33%.

## Engineering Diagnosis

Aggressive circuit opening and long recovery
timeouts are suspected contributors to the
availability degradation.

Individual mechanism contributions require
controlled isolation experiments.

## Limitations

- Localhost microservices environment.
- Only three trials per configuration.
- Randomized failures without paired seeds.
- Short-duration, closed-loop workload.
- Throughput includes failed requests.
- P95 values are averages of trial percentiles.
- Results do not establish production performance.

## Next Steps

- Inspect circuit breaker and retry budget metrics.
- Evaluate alternative resilience configurations.
- Optimize availability and amplification jointly.
- Validate automatic circuit recovery.
