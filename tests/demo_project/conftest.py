"""Pytest configuration for the demo project.

Layers the real :mod:`demo_project.settings` over :mod:`tests.settings` so the
demo is exercised as configured, except for settings the test runner owns.
"""

import pytest
from pytest_django.fixtures import Settings

from demo_project import settings as demo_settings

TEST_RUNNER_OWNED = {"DATABASES", "DEBUG", "ALLOWED_HOSTS"}


@pytest.fixture(autouse=True)
def demo_project_settings(settings: Settings) -> None:
    for name, value in vars(demo_settings).items():
        if name.isupper() and name not in TEST_RUNNER_OWNED:
            setattr(settings, name, value)
