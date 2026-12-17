from retryguard.config import load_config
from pprint import pprint


def main():

    config = load_config(
        "configs/services.yaml"
    )

    print("\n===== RETRYGUARD =====")

    print("\nSystem name:")
    print(config["system"]["name"])

    print("\nEntrypoint:")
    print(config["system"]["entrypoint"])

    print("\nTotal services:")
    print(len(config["services"]))

    print("\nRegistered services:")

    for service in config["services"]:
        print(f"- {service}")

    print("\nComplete configuration:")

    pprint(config)


if __name__ == "__main__":
    main()