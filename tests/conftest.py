"""Shared pytest bootstrap.

Selects the neutral :mod:`tests.settings` module and makes the demo project
importable. Per-directory conftests overlay their own settings via fixtures.
"""

import os
import sys
from pathlib import Path

DEMO_PROJECT = Path(__file__).resolve().parent.parent / "demo_project"

sys.path.insert(0, str(DEMO_PROJECT))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "tests.settings")

import django  # noqa: E402

django.setup()
