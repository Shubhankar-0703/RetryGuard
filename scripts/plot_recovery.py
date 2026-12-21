import argparse
import json

from pathlib import Path

import matplotlib.pyplot as plt


parser = argparse.ArgumentParser()

parser.add_argument(
    "--input",
    required=True
)

args = parser.parse_args()

path = Path(args.input)

rows = json.loads(path.read_text())

output = path.parent

times = [
    row["elapsed_seconds"]
    for row in rows
]

metrics = {
    "success_rate": "Success Rate (%)",
    "goodput": "Successful Requests/sec",
    "amplification": "Request Amplification",
    "p95_ms": "P95 Latency (ms)"
}

for metric, label in metrics.items():

    plt.figure(figsize=(12, 5))

    plt.plot(
        times,
        [row[metric] for row in rows],
        linewidth=1.8,
        marker="."
    )

    previous_phase = rows[0]["phase"]

    for row in rows:

        if row["phase"] != previous_phase:

            plt.axvline(
                row["elapsed_seconds"],
                linestyle="--",
                alpha=0.6,
                label=row["phase"]
            )

            previous_phase = row["phase"]

    plt.title(f"RetryGuard Recovery: {label}")
    plt.xlabel("Elapsed Time (seconds)")
    plt.ylabel(label)
    plt.grid(alpha=0.25)
    plt.legend()
    plt.tight_layout()

    destination = output / f"{metric}.png"

    plt.savefig(destination, dpi=180)
    plt.close()

    print("Saved:", destination)


plt.figure(figsize=(12, 5))

for state in ["closed", "open", "half_open"]:

    plt.step(
        times,
        [
            row["circuit_states"][state]
            for row in rows
        ],
        where="post",
        label=state
    )

plt.title("Circuit Breaker State Evolution")
plt.xlabel("Elapsed Time (seconds)")
plt.ylabel("Circuit Breakers")
plt.legend()
plt.grid(alpha=0.25)
plt.tight_layout()

plt.savefig(
    output / "circuit_states.png",
    dpi=180
)

plt.close()
