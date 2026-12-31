"""Helpers for web tests that need local or public mode (plan T-21).

Settings are read once, when Django starts. To test a mode in-process, `use_mode` runs the real
`csflite/settings.py` again with that mode's environment, and overrides every setting whose value
differs. The tests never copy the settings logic, so they test what the settings file does.
"""

import os
import runpy
import secrets
import subprocess
import sys
from pathlib import Path
from unittest import mock

import pytest

PROJECT_ROOT = Path(__file__).resolve().parents[2]
SETTINGS_FILE = PROJECT_ROOT / "csflite" / "settings.py"

# The test database, the test key and the test host list stay as the test run set them.
KEEP = {"DATABASES", "SECRET_KEY", "ALLOWED_HOSTS", "INSTALLED_APPS", "LOGGING", "MEDIA_ROOT"}
HTTPS = {"HTTP_X_FORWARDED_PROTO": "https"}


def clean_env(**env):
    """The current environment without any CSFLITE_ variable, plus the given ones."""
    out = {k: v for k, v in os.environ.items() if not k.startswith("CSFLITE_") and k != "DJANGO_SETTINGS_MODULE"}
    out.setdefault("CSFLITE_SECRET_KEY", secrets.token_urlsafe(50))
    out.update(env)
    return out


def load_settings(**env):
    """Run `csflite/settings.py` with only the given CSFLITE_ variables. Returns its upper-case names."""
    with mock.patch.dict(os.environ, clean_env(**env), clear=True):
        values = runpy.run_path(str(SETTINGS_FILE), run_name="csflite_settings_probe")
    return {k: v for k, v in values.items() if k.isupper()}


def run_settings(code, **env):
    """Run `code` in a fresh Python process under `csflite.settings`, as the container would start."""
    full = clean_env(DJANGO_SETTINGS_MODULE="csflite.settings", PYTHONUNBUFFERED="1", **env)
    return subprocess.run(  # noqa: S603
        [sys.executable, "-c", code], cwd=PROJECT_ROOT, env=full, capture_output=True, text=True, timeout=60
    )


def use_mode(settings, **env):
    """Override every Django setting that the given environment changes."""
    from django.conf import settings as live
    from django.core.cache import cache

    for name, value in load_settings(**env).items():
        if name in KEEP:
            continue
        if not hasattr(live, name) or getattr(live, name) != value:
            setattr(settings, name, value)
    cache.clear()


@pytest.fixture
def media_root(settings, tmp_path):
    """A temporary folder for evidence, so a test never writes to /data. Every evidence test uses it."""
    settings.MEDIA_ROOT = str(tmp_path / "evidence")
    return tmp_path / "evidence"


@pytest.fixture(name="run_settings")
def run_settings_fixture():
    """`run_settings` as a fixture, so test files need not import this file."""
    return run_settings


@pytest.fixture(name="load_settings")
def load_settings_fixture():
    return load_settings


@pytest.fixture
def password():
    return f"canary-{secrets.token_hex(16)}"


@pytest.fixture
def public_mode(settings, password):
    use_mode(settings, CSFLITE_PUBLIC="true", CSFLITE_PASSWORD=password)
    return password


@pytest.fixture
def local_mode(settings):
    use_mode(settings)


@pytest.fixture
def https_client():
    """A client whose every request arrives as HTTPS through the operator's proxy (INV-30)."""
    from django.test import Client

    return Client(**HTTPS)
