"""The database and sessions (design §9, §12, INV-23, INV-25, plan T-21, T-22)."""

import json
import re
import sqlite3
from pathlib import Path

import pytest

PROJECT_ROOT = Path(__file__).resolve().parents[2]

SHOW = (
    "import django, json\n"
    "django.setup()\n"
    "from django.conf import settings\n"
    "db = settings.DATABASES['default']\n"
    "print(json.dumps({'engine': db['ENGINE'], 'name': str(db['NAME']),\n"
    "                  'session_engine': settings.SESSION_ENGINE, 'apps': settings.INSTALLED_APPS}))\n"
)

# Start the WSGI app on an empty database file and serve a request, as Gunicorn would.
BOOT = (
    "import sys\n"
    "import csflite.settings as s\n"
    "s.DATABASES['default']['NAME'] = sys.argv[1]\n"
    "from django.core.wsgi import get_wsgi_application\n"
    "from django.test import Client\n"
    "get_wsgi_application()\n"
    "Client().get('/healthz', HTTP_HOST='localhost')\n"
    "Client().get('/assessments/new', HTTP_HOST='localhost')\n"
)


def _settings(run_settings, **env):
    r = run_settings(SHOW, **env)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout.strip().splitlines()[-1])


def test_the_database_is_sqlite_at_a_fixed_path(run_settings):
    s = _settings(run_settings)

    assert s["engine"] == "django.db.backends.sqlite3"
    assert s["name"] == "/data/csflite.db"


def test_no_variable_moves_the_database(run_settings):
    """Design §9: no setting changes the path."""
    s = _settings(run_settings, DATABASE_URL="sqlite:////elsewhere/x.db", CSFLITE_DATABASE="/elsewhere/x.db")

    assert s["name"] == "/data/csflite.db"


def test_sessions_are_kept_in_the_database(run_settings):
    s = _settings(run_settings)

    assert s["session_engine"] == "django.contrib.sessions.backends.db"
    assert "django.contrib.sessions" in s["apps"]


@pytest.mark.django_db
def test_sqlite_foreign_keys_are_on():
    """INV-23."""
    from django.db import connection

    with connection.cursor() as cursor:
        cursor.execute("PRAGMA foreign_keys")
        assert cursor.fetchone()[0] == 1


@pytest.mark.django_db
def test_the_session_table_exists_after_migrate():
    from django.contrib.sessions.models import Session

    assert Session.objects.count() == 0


def test_starting_the_app_runs_no_migrations(run_settings, tmp_path):
    """INV-25: the app boots and serves requests without creating any table."""
    db = tmp_path / "csflite.db"
    r = run_settings(BOOT.replace("sys.argv[1]", repr(str(db))))

    assert r.returncode == 0, r.stderr
    if db.exists():
        tables = sqlite3.connect(db).execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()
        assert tables == []


def test_no_code_calls_migrate():
    """INV-25: neither the app nor the container's start command runs `migrate`."""
    hits = []
    for path in (PROJECT_ROOT / "csflite").rglob("*.py"):
        if re.search(r"""call_command\(\s*["']migrate""", path.read_text(encoding="utf-8")):
            hits.append(str(path))
    cmd = [
        line
        for line in (PROJECT_ROOT / "Dockerfile").read_text(encoding="utf-8").splitlines()
        if line.startswith(("CMD", "ENTRYPOINT"))
    ]

    assert hits == []
    assert cmd
    assert not any("migrate" in line for line in cmd)
