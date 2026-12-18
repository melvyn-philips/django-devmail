"""Neutral base settings shared by all test directories.

Each test directory layers its own configuration on top through an autouse
``settings`` fixture, so nothing is configured globally at collection time.
"""

SECRET_KEY = "django-devmail-tests"
ALLOWED_HOSTS = ["testserver"]
INSTALLED_APPS = [
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.staticfiles",
    "django_devmail.apps.DjangoDevmailConfig",
    "catalog.apps.CatalogConfig",
]
DATABASES = {"default": {"ENGINE": "django.db.backends.sqlite3", "NAME": ":memory:"}}
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
STATIC_URL = "/static/"
USE_TZ = True
