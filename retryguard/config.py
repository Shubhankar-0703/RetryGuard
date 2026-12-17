import yaml
from pathlib import Path


def load_config(file_path: str) -> dict:
    """
    Load a RetryGuard YAML configuration file.
    """

    path = Path(file_path)

    if not path.is_file():
        raise FileNotFoundError(
            f"Configuration file not found: {file_path}"
        )

    with path.open("r", encoding="utf-8") as file:
        config = yaml.safe_load(file)

    if not isinstance(config, dict):
        raise ValueError(
            "Configuration must be a dictionary"
        )

    if "system" not in config:
        raise ValueError(
            "Missing system section"
        )

    if "services" not in config:
        raise ValueError(
            "Missing services section"
        )

    return config