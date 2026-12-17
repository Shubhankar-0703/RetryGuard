import pytest

from retryguard.config import (
    load_config,
    validate_config,
    ConfigurationError
)


@pytest.fixture
def config():
    return load_config("configs/services.yaml")


def test_valid_configuration(config):
    assert validate_config(config) is None


def test_missing_file():
    with pytest.raises(FileNotFoundError):
        load_config("missing.yaml")


def test_empty_configuration():
    with pytest.raises(ConfigurationError):
        validate_config({})


def test_invalid_system(config):
    config["system"] = []

    with pytest.raises(ConfigurationError):
        validate_config(config)


def test_invalid_services(config):
    config["services"] = []

    with pytest.raises(ConfigurationError):
        validate_config(config)


def test_invalid_entrypoint(config):
    config["system"]["entrypoint"] = "unknown"

    with pytest.raises(ConfigurationError):
        validate_config(config)


def test_invalid_dependency_type(config):
    config["services"]["gateway"]["dependencies"] = "orders"

    with pytest.raises(ConfigurationError):
        validate_config(config)


def test_negative_retries(config):
    config["services"]["gateway"]["dependencies"][0]["retries"] = -1

    with pytest.raises(ConfigurationError):
        validate_config(config)


def test_boolean_retries(config):
    config["services"]["gateway"]["dependencies"][0]["retries"] = True

    with pytest.raises(ConfigurationError):
        validate_config(config)


def test_invalid_timeout(config):
    config["services"]["gateway"]["dependencies"][0]["timeout_ms"] = 0

    with pytest.raises(ConfigurationError):
        validate_config(config)


def test_duplicate_dependency(config):
    dependencies = config["services"]["gateway"]["dependencies"]
    dependencies.append(dependencies[0].copy())

    with pytest.raises(ConfigurationError):
        validate_config(config)


def test_self_dependency(config):
    config["services"]["gateway"]["dependencies"].append({
        "service": "gateway"
    })

    with pytest.raises(ConfigurationError):
        validate_config(config)


def test_duplicate_yaml_keys(tmp_path):
    path = tmp_path / "duplicate.yaml"

    path.write_text(
        "services:\n"
        "  gateway: {}\n"
        "  gateway: {}\n"
    )

    with pytest.raises(ConfigurationError, match="Duplicate YAML key"):
        load_config(str(path))


def test_invalid_yaml(tmp_path):
    path = tmp_path / "invalid.yaml"
    path.write_text("system: [invalid")

    with pytest.raises(ConfigurationError):
        load_config(str(path))
