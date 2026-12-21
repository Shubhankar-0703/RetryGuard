# Final Experimental Policy Selection

## Recommended policy

Candidate 004

## Alternative policy

Candidate 012

## Evidence

- Six sustained-load recovery experiments.
- Three trials per candidate.
- 30-second healthy, outage and recovery phases.
- Concurrency of 10.
- Both candidates recovered automatically in all trials.
- Both achieved mean outage amplification near 1.006x.

## Selection rationale

Candidate 004 was selected for its Pareto-optimal
screening performance and lower observed variability
in recovery availability.

Candidate 012 achieved slightly higher average recovery
availability but exhibited greater variability.

## Limitations

- Only three sustained-load trials per candidate.
- Experiments were conducted on a local machine.
- Workload generation used closed-loop concurrency.
- Recovery measurements have window-level resolution.
- Statistical superiority has not been established.
- Complete database outages still prevent successful
  end-to-end requests.
- These settings are experimental, not universal
  production recommendations.
