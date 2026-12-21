import argparse
import time

from pathlib import Path

import yaml

from retryguard.lab.lifecycle import LabLifecycle
from retryguard.resilience.settings import ResilienceSettings


POLICIES = {
    "recommended": Path(
        "configs/policies/recommended.yaml"
    ),
    "alternative": Path(
        "configs/policies/alternative.yaml"
    )
}


def load_policy(name):

    path = POLICIES[name]

    with path.open() as file:
        config = yaml.safe_load(file)

    settings = ResilienceSettings(
        **config["settings"]
    )

    return config, settings


def main():

    parser = argparse.ArgumentParser(
        description="Run a validated RetryGuard policy"
    )

    parser.add_argument(
        "--policy",
        choices=list(POLICIES),
        default="recommended"
    )

    args = parser.parse_args()

    config, settings = load_policy(args.policy)

    print("Starting policy:", config["name"])
    print("Candidate:", config["candidate"])

    try:

        with LabLifecycle(
            settings,
            log_directory=f"logs/policies/{args.policy}"
        ):

            print("All services are healthy.")
            print("Press Ctrl+C to stop.")

            while True:
                time.sleep(1)

    except KeyboardInterrupt:

        print("\nRetryGuard lab stopped.")


if __name__ == "__main__":
    main()
