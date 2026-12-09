"""Pytest configuration for :mod:`django_devmail`, independent of the Lidia project.

The app is evaluated as a reusable package, so its tests configure a minimal
Django project here instead of loading :mod:`lidia.conf.settings`.
"""

from django.conf import settings


def pytest_configure() -> None:
    settings.configure(
        SECRET_KEY="django-devmail-tests",
        ALLOWED_HOSTS=["testserver"],
        INSTALLED_APPS=[
            "django.contrib.staticfiles",
            "django_devmail.apps.DjangoDevmailConfig",
        ],
        MIDDLEWARE=["django.middleware.csrf.CsrfViewMiddleware"],
        TEMPLATES=[
            {
                "BACKEND": "django.template.backends.django.DjangoTemplates",
                "APP_DIRS": True,
                "OPTIONS": {
                    "context_processors": [
                        "django.template.context_processors.request",
                    ],
                },
            }
        ],
        STATIC_URL="/static/",
        USE_TZ=True,
    )
