from pathlib import Path

import yaml


class ConfigurationError(ValueError):
    """Raised when a RetryGuard configuration is invalid."""


class UniqueKeyLoader(yaml.SafeLoader):
    """Safe YAML loader that rejects duplicate mapping keys."""


def construct_mapping(loader, node):
    loader.flatten_mapping(node)
    mapping = {}

    for key_node, value_node in node.value:
        key = loader.construct_object(key_node)

        if key in mapping:
            raise ConfigurationError(
                f"Duplicate YAML key: {key}"
            )

        mapping[key] = loader.construct_object(value_node)

    return mapping


UniqueKeyLoader.add_constructor(
    yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG,
    construct_mapping
)


def validate_config(config: dict) -> None:

    if not isinstance(config, dict):
        raise ConfigurationError(
            "Configuration must be a mapping"
        )

    system = config.get("system")
    services = config.get("services")

    if not isinstance(system, dict):
        raise ConfigurationError(
            "Missing or invalid system section"
        )

    if not isinstance(services, dict) or not services:
        raise ConfigurationError(
            "Services must be a non-empty mapping"
        )

    name = system.get("name")
    entrypoint = system.get("entrypoint")

    if not isinstance(name, str) or not name.strip():
        raise ConfigurationError("Invalid system name")

    if not isinstance(entrypoint, str):
        raise ConfigurationError("Invalid entrypoint")

    if entrypoint not in services:
        raise ConfigurationError(
            f"Unknown entrypoint: {entrypoint}"
        )

    for service, details in services.items():

        if not isinstance(service, str) or not service.strip():
            raise ConfigurationError("Invalid service name")

        if not isinstance(details, dict):
            raise ConfigurationError(
                f"Invalid configuration for {service}"
            )

        dependencies = details.get("dependencies", [])

        if not isinstance(dependencies, list):
            raise ConfigurationError(
                f"Dependencies must be a list: {service}"
            )

        seen = set()

        for dependency in dependencies:

            if not isinstance(dependency, dict):
                raise ConfigurationError(
                    f"Invalid dependency in {service}"
                )

            target = dependency.get("service")
            retries = dependency.get("retries", 0)
            timeout = dependency.get("timeout_ms", 1000)

            if not isinstance(target, str) or target not in services:
                raise ConfigurationError(
                    f"Unknown dependency: {service} -> {target}"
                )

            if target == service:
                raise ConfigurationError(
                    f"Self-dependency detected: {service}"
                )

            if target in seen:
                raise ConfigurationError(
                    f"Duplicate dependency: {service} -> {target}"
                )

            seen.add(target)

            if type(retries) is not int or retries < 0:
                raise ConfigurationError(
                    f"Invalid retry count: {service} -> {target}"
                )

            if type(timeout) is not int or timeout <= 0:
                raise ConfigurationError(
                    f"Invalid timeout: {service} -> {target}"
                )


def load_config(file_path: str) -> dict:

    path = Path(file_path)

    if not path.is_file():
        raise FileNotFoundError(
            f"Configuration file not found: {file_path}"
        )

    try:
        with path.open("r", encoding="utf-8") as file:
            config = yaml.load(file, Loader=UniqueKeyLoader)

    except yaml.YAMLError as error:
        raise ConfigurationError(
            f"Invalid YAML: {error}"
        ) from error

    validate_config(config)

    return config
