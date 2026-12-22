# RetryGuard — System Architecture

## 1. Architectural Overview

RetryGuard combines static distributed system analysis,
live failure simulation, configurable resilience mechanisms,
and experimental policy optimization.

The architecture separates five major responsibilities:

- Configuration and user interaction.
- Static dependency analysis.
- Distributed runtime simulation.
- Resilience policy enforcement.
- Experimentation and optimization.

## 2. Microservice Dependency Architecture

```mermaid
flowchart TD
    C[Client] --> G[Gateway :8000]
    G -->|2000 ms / 2 retries| O[Orders :8001]
    O -->|1500 ms / 2 retries| I[Inventory :8002]
    O -->|3000 ms / 2 retries| P[Payment :8003]
    I -->|1000 ms / 2 retries| D[Database :8004]
    P -->|1000 ms / 2 retries| D
    P -->|3000 ms / 2 retries| B[Bank API :8005]

    classDef app fill:#dbeafe,stroke:#2563eb,color:#172554
    classDef leaf fill:#fef3c7,stroke:#d97706,color:#78350f
    classDef client fill:#f1f5f9,stroke:#64748b,color:#0f172a

    class G,O,I,P app
    class D,B leaf
    class C client
```

The modeled system is a directed acyclic graph with six
service vertices and six dependency edges.

Gateway is the entrypoint.

Database and Bank API are simulated leaf services.
They do not represent external production infrastructure.

The database is shared by Inventory and Payment,
creating multiple dependency paths to the same service.

Every dependency edge permits two retries, corresponding
to a maximum of three attempts before additional
resilience constraints are applied.

The configured edge timeouts are not end-to-end
request deadlines.

Source configuration:
[services.yaml](../configs/services.yaml).

## 3. Software Component Architecture

```mermaid
flowchart TD
    U[CLI and Experiment Scripts]
    Y[YAML Configuration]
    A[Static Analysis Engine]
    L[Distributed Laboratory]
    R[Resilience Engine]
    M[Metrics and Statistics]
    O[Optimization Engine]
    E[Experimental Results]

    U --> A
    U --> L
    Y --> A
    Y --> L
    A --> E
    L --> R
    L --> M
    M --> E
    O --> L
    M --> O
    O --> E
```

This diagram describes conceptual component relationships,
rather than a complete Python import graph.

### 3.1 Static Analysis Engine

| Module | Responsibility |
|---|---|
| config.py | Configuration loading and validation |
| graph.py | Dependency graph construction and traversal |
| analyzer.py | Failure impact analysis |
| amplification.py | Worst-case invocation estimation |
| report.py | Analysis result presentation |
| cli.py | Command-line interface |

### 3.2 Distributed Laboratory

| Module | Responsibility |
|---|---|
| service.py | FastAPI service construction |
| client.py | Baseline dependency execution |
| resilient_client.py | Protected dependency execution |
| runner.py | Individual service startup |
| registry.py | Service address resolution |
| lifecycle.py | Laboratory process management |
| metrics.py | Service-level measurements |
| collector.py | Distributed metrics collection |
| load_generator.py | Concurrent request generation |
| comparative.py | Comparative benchmark execution |
| statistics.py | Statistical aggregation |
| benchmark_report.py | Benchmark result presentation |
| sustained.py | Sustained workload execution |
| recovery.py | Recovery measurement |

### 3.3 Resilience Engine

| Module | Responsibility |
|---|---|
| retry_policy.py | Retry eligibility and backoff |
| circuit_breaker.py | Dependency admission control |
| retry_budget.py | Retry resource constraints |
| deadline.py | Request deadline management |
| manager.py | Resilience component coordination |
| settings.py | Resilience configuration |
| recommender.py | Static resilience recommendations |
| optimizer.py | Theoretical retry-limit comparison |
| report.py | Resilience result presentation |

### 3.4 Optimization Engine

| Module | Responsibility |
|---|---|
| search_space.py | Policy candidate generation |
| engine.py | Experimental search orchestration |
| evaluator.py | Candidate screening |
| pareto.py | Multi-objective dominance analysis |
| validation.py | Full policy validation |

## 4. Docker Deployment Architecture

```mermaid
flowchart TD
    H[Host CLI and Benchmark Client]

    subgraph Network[retryguard-network - Bridge]
        G[Gateway :8000]
        O[Orders :8001]
        I[Inventory :8002]
        P[Payment :8003]
        D[Database :8004]
        B[Bank API :8005]

        G --> O
        O --> I
        O --> P
        I --> D
        P --> D
        P --> B
    end

    H -->|Loopback published ports| G

    IMG[Shared image: retryguard:0.1.0]
    IMG -.-> G
    IMG -.-> O
    IMG -.-> I
    IMG -.-> P
    IMG -.-> D
    IMG -.-> B
```

All six containers use the same application image.

Each container selects its service identity through
its configured startup command.

Inter-service communication uses Docker DNS names,
rather than host loopback addresses.

### Network Isolation

The application binds to 0.0.0.0 inside each container.

Published host ports are restricted to 127.0.0.1.

All six services have published loopback ports to
support local experiments and metrics collection.

This limits ordinary remote host access but is not
a replacement for authentication or network security.

### Startup Dependencies

```mermaid
flowchart BT
    D[Database Healthy] --> I[Inventory]
    D --> P[Payment]
    B[Bank API Healthy] --> P
    I --> O[Orders]
    P --> O
    O --> G[Gateway]
```

The Compose configuration uses service_healthy
conditions to coordinate dependency startup.

Health check configuration:

| Parameter | Value |
|---|---|
| Interval | 5 seconds |
| Timeout | 3 seconds |
| Retries | 10 |
| Start period | 10 seconds |

Startup health checks do not guarantee successful
business requests or ongoing dependency availability.

Compose startup coordination does not replace
application-level resilience.

Automatic container restart is disabled so that
experimental lifecycle behavior remains explicit.

### Execution Modes

The default Compose execution mode is baseline.

Protected mode enables the configurable resilience
mechanisms using environment-based settings.

The recommended protected policy is the default
parameter set supplied by Compose.

Start the baseline laboratory:

    RETRYGUARD_MODE=baseline docker compose up -d --build --wait

Stop the laboratory:

    docker compose down --remove-orphans

Start the protected laboratory:

    RETRYGUARD_MODE=protected docker compose up -d --build --wait

Stop the laboratory after experimentation:

    docker compose down --remove-orphans

Source deployment configuration:
[compose.yaml](../compose.yaml).

## 5. Retry Amplification Architecture

For a uniform retry limit r, define a = r + 1.

The theoretical service invocation counts for one
root request are:

| Service | Formula | Two retries |
|---|---|---:|
| Gateway | 1 | 1 |
| Orders | a | 3 |
| Inventory | a squared | 9 |
| Payment | a squared | 9 |
| Database | 2 times a cubed | 54 |
| Bank API | a cubed | 27 |
| Total | 1 + a + 2a squared + 3a cubed | 103 |

```mermaid
flowchart TD
    G[Gateway: 1]
    O[Orders: 3]
    I[Inventory: 9]
    P[Payment: 9]
    D[Database: 54]
    B[Bank API: 27]

    G -->|3 attempts| O
    O -->|3 attempts per call| I
    O -->|3 attempts per call| P
    I -->|27 invocations| D
    P -->|27 invocations| D
    P -->|27 invocations| B
```

For 100 root requests:

| Retry limit | Total invocations | Amplification |
|---|---:|---:|
| 0 | 700 | 7x |
| 1 | 3500 | 35x |
| 2 | 10300 | 103x |

The theoretical model assumes every dependency edge
exhausts its configured attempts.

In contrast, the observed complete database outage
produced 85 service invocations per root request in
baseline mode.

The difference occurs because the simulated Bank API
remains healthy and does not exhaust its retry attempts.

Theoretical bounds and observed experimental
measurements must be interpreted separately.

## 6. Architectural Constraints

- Static analysis assumes an acyclic dependency graph.
- Runtime experiments model HTTP-based microservices.
- The database and Bank API are simulated services.
- Metrics collection is not an atomic distributed snapshot.
- Dependency health does not guarantee business success.
- Resilience settings are workload-dependent.
- Deadline propagation cannot guarantee remote cancellation.
- The laboratory is intended for controlled experimentation.

## 7. Related Documentation

- [Project README](../README.md)
- [Engineering Quality](engineering-quality.md)
- [Security Audit](security-audit.md)
- [Service Configuration](../configs/services.yaml)
- [Docker Compose Configuration](../compose.yaml)
