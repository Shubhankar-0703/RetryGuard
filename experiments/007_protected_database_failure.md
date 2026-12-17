# Experiment 007 - Protected Database Failure

## Objective

Evaluate the effectiveness of the combined resilience
engine during a complete database outage.

## Configuration

- Execution mode: protected
- Microservices: 6
- Original gateway requests: 5
- Execution: sequential
- Database failure probability: 100%
- Circuit breaker failure threshold: 5
- Retry budget ratio: 0.2
- Initial retry tokens: 5
- End-to-end deadline: 2000 ms
- Exponential backoff and jitter enabled

## Observed Service Metrics

| Service | Received | Successful | Failed | Retries |
|---|---:|---:|---:|---:|
| Gateway | 5 | 0 | 5 | 3 |
| Orders | 5 | 0 | 5 | 6 |
| Inventory | 5 | 0 | 5 | 3 |
| Payment | 5 | 0 | 5 | 3 |
| Database | 10 | 0 | 10 | 0 |
| Bank API | 5 | 5 | 0 | 0 |

## Results

- Total original requests: 5
- Total service invocations: 35
- Total retries: 15
- Observed amplification: 7.00x
- Previously measured baseline amplification: 85.00x
- Amplification reduction: 91.76%
- Retry reduction per original request: 94.00%
- Database traffic reduction per original request: 96.30%
- Bank API traffic reduction per original request: 88.89%

## Circuit Breaker Results

Five dependency circuits opened:

- Gateway -> Orders
- Orders -> Inventory
- Orders -> Payment
- Inventory -> Database
- Payment -> Database

Payment -> Bank API remained closed.

Total blocked circuit admissions: 20.

No retries were denied by retry budgets during this experiment.

## Recovery

Database failure injection was disabled.

All resilience states were manually reset.

A subsequent gateway request completed successfully
with one attempt and HTTP status 200.

## Automated Verification

273 tests passed in 0.78 seconds.

## Conclusion

The protected execution mode substantially reduced
retry amplification during a complete database outage.

The system contained unnecessary downstream traffic
without incorrectly opening the healthy bank API circuit.

## Limitations

This was a preliminary five-request experiment.

The baseline was measured in an earlier experiment.
Results are normalized per original gateway request.

The experiment does not establish statistical significance,
production-scale performance or improved availability.

Automatic circuit recovery was not demonstrated because
resilience state was manually reset.

Individual resilience mechanisms require separate
controlled experiments.
