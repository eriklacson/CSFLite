"""Production settings (`csflite.settings`): the secret key, debug, allowed hosts and logs (plan T-11, T-12).

Each check starts a fresh Python process, because settings are read once, when Django starts.
"""

import json
import os
import secrets
import subprocess
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]

SHOW_SETTINGS = (
    "import django, json\n"
    "django.setup()\n"
    "from django.conf import settings\n"
    "print(json.dumps({'debug': settings.DEBUG, 'hosts': settings.ALLOWED_HOSTS}))\n"
)

REQUESTS_AND_LOGS = (
    "import logging\n"
    "import django\n"
    "django.setup()\n"
    "logging.getLogger().setLevel(logging.DEBUG)\n"
    "logging.getLogger('django').setLevel(logging.DEBUG)\n"
    "from django.test import Client\n"
    "c = Client()\n"
    "c.get('/assessments/new', HTTP_HOST='localhost')\n"
    "c.get('/healthz', HTTP_HOST='127.0.0.1')\n"
    "c.get('/healthz', HTTP_HOST='evil.example')\n"
)


def _run(code, **env):
    """Run `code` under `csflite.settings` with only the given CSFLITE_ variables set."""
    clean = {k: v for k, v in os.environ.items() if not k.startswith("CSFLITE_") and k != "DJANGO_SETTINGS_MODULE"}
    clean.update({"DJANGO_SETTINGS_MODULE": "csflite.settings", "PYTHONUNBUFFERED": "1"}, **env)
    return subprocess.run(  # noqa: S603
        [sys.executable, "-c", code], cwd=PROJECT_ROOT, env=clean, capture_output=True, text=True, timeout=60
    )


def _settings(**env):
    r = _run(SHOW_SETTINGS, CSFLITE_SECRET_KEY=secrets.token_urlsafe(50), **env)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout.strip().splitlines()[-1])


def test_no_secret_key_fails_startup():
    r = _run(SHOW_SETTINGS)

    assert r.returncode != 0
    assert "CSFLITE_SECRET_KEY" in r.stderr


def test_an_empty_secret_key_fails_startup():
    r = _run(SHOW_SETTINGS, CSFLITE_SECRET_KEY="")

    assert r.returncode != 0
    assert "CSFLITE_SECRET_KEY" in r.stderr


def test_debug_is_off_by_default():
    assert _settings()["debug"] is False


def test_debug_turns_on_only_with_true():
    assert _settings(CSFLITE_DEBUG="true")["debug"] is True
    assert _settings(CSFLITE_DEBUG="1")["debug"] is False


def test_only_loopback_hosts_are_allowed():
    assert sorted(_settings()["hosts"]) == ["127.0.0.1", "localhost"]


def test_logs_go_to_stdout_and_never_hold_the_secret_key():
    """standards §4: logs go to stdout and never contain a secret value (INV-18)."""
    canary = f"canary-{secrets.token_hex(16)}"
    r = _run(REQUESTS_AND_LOGS, CSFLITE_SECRET_KEY=canary)

    assert r.returncode == 0, r.stderr
    assert "Invalid HTTP_HOST header" in r.stdout
    assert canary not in r.stdout
    assert canary not in r.stderr
