"""Pytest configuration for :mod:`django_devmail`.

The app is evaluated as a reusable package, so its tests run with a minimal
Django configuration layered over :mod:`tests.settings`.
"""

import pytest
from pytest_django.fixtures import Settings


@pytest.fixture(autouse=True)
def minimal_project(settings: Settings) -> None:
    settings.INSTALLED_APPS = [
        "django.contrib.staticfiles",
        "django_devmail.apps.DjangoDevmailConfig",
    ]
    settings.MIDDLEWARE = ["django.middleware.csrf.CsrfViewMiddleware"]
    settings.TEMPLATES = [
        {
            "BACKEND": "django.template.backends.django.DjangoTemplates",
            "APP_DIRS": True,
            "OPTIONS": {
                "context_processors": [
                    "django.template.context_processors.request",
                ],
            },
        }
    ]
