# Experiment 001: Cascading Database Failure

## Objective

Validate scenario-specific retry amplification
using real HTTP microservices.

## Configuration

- Services: 6
- Gateway requests: 1
- Retries per dependency: 2
- Maximum attempts: 3
- Database failure probability: 100%
- Artificial latency: 0 ms

## Results

| Service | Received | Successful | Failed | Retries |
|---|---:|---:|---:|---:|
| Gateway | 1 | 0 | 1 | 2 |
| Orders | 3 | 0 | 3 | 12 |
| Inventory | 9 | 0 | 9 | 18 |
| Payment | 9 | 0 | 9 | 18 |
| Database | 54 | 0 | 54 | 0 |
| Bank API | 9 | 9 | 0 | 0 |
| Total | 85 | 9 | 76 | 50 |

## Findings

- Healthy theoretical baseline: 7 invocations
- Predicted failure scenario: 85 invocations
- Observed invocations: 85
- Scenario prediction error: 0%
- System amplification: 85x
- Traffic relative to healthy baseline: 12.14x
- Database traffic increase: 27x
- Healthy Bank API traffic increase: 9x
- Theoretical worst-case upper bound: 103 invocations

## Recovery

Database failure probability restored to 0%.
Gateway successfully processed a subsequent request.

## Limitations

Single-request experiment on localhost.
Results do not establish performance under concurrent load.
