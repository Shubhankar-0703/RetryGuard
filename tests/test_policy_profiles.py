from pathlib import Path

import pytest
import yaml

from retryguard.resilience.settings import ResilienceSettings


@pytest.mark.parametrize(
    "profile, threshold",
    [
        ("recommended", 15),
        ("alternative", 20)
    ]
)
def test_policy_profile(profile, threshold):

    path = Path(
        f"configs/policies/{profile}.yaml"
    )

    config = yaml.safe_load(
        path.read_text()
    )

    settings = ResilienceSettings(
        **config["settings"]
    )

    assert settings.enabled
    assert settings.failure_threshold == threshold
    assert settings.recovery_timeout == 0.5
    assert settings.deadline_ms == 1900
    assert settings.retry_ratio == 1.0
    assert settings.base_delay_ms == 25


def test_profiles_differ_only_in_threshold():

    recommended = yaml.safe_load(
        Path(
            "configs/policies/recommended.yaml"
        ).read_text()
    )["settings"]

    alternative = yaml.safe_load(
        Path(
            "configs/policies/alternative.yaml"
        ).read_text()
    )["settings"]

    differences = {
        key
        for key in recommended
        if recommended[key] != alternative[key]
    }

    assert differences == {"failure_threshold"}
