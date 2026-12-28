"""Django settings for CSFLite.

Every setting an operator can change comes from a `CSFLITE_` environment variable. No file holds a
secret value (INV-18). The startup guards stop the app with an error, never a warning (INV-14, INV-20, F-5).
"""

import os
from pathlib import Path

from django.core.exceptions import ImproperlyConfigured

BASE_DIR = Path(__file__).resolve().parent.parent

SECRET_KEY = os.environ.get("CSFLITE_SECRET_KEY", "").strip()
if not SECRET_KEY:
    raise ImproperlyConfigured(
        "CSFLITE_SECRET_KEY is not set. CSFLite will not start without it. See .env.example for how to make one."
    )


def _flag(name):
    """A yes/no setting. Only the word `true` turns it on."""
    return os.environ.get(name, "false").strip().lower() == "true"


DEBUG = _flag("CSFLITE_DEBUG")

# Public mode: the operator declares that the app is reachable beyond their own machine (design §10).
CSFLITE_PUBLIC = _flag("CSFLITE_PUBLIC")

# The one operator password, kept only in memory (INV-31). It is never logged or written to a file.
CSFLITE_PASSWORD = os.environ.get("CSFLITE_PASSWORD", "")
if CSFLITE_PUBLIC and not CSFLITE_PASSWORD.strip():
    raise ImproperlyConfigured(
        "CSFLITE_PUBLIC is true but CSFLITE_PASSWORD is not set. Set a password or turn off public mode."
    )
if CSFLITE_PUBLIC and DEBUG:
    raise ImproperlyConfigured("CSFLITE_DEBUG cannot be on when CSFLITE_PUBLIC is true. Turn debug off.")

# Loopback names unless the operator widens the list (INV-15). Widening it needs public mode (INV-14 c).
LOOPBACK_HOSTS = ["localhost", "127.0.0.1"]
ALLOWED_HOSTS = [h.strip() for h in os.environ.get("CSFLITE_ALLOWED_HOSTS", "").split(",") if h.strip()]
ALLOWED_HOSTS = ALLOWED_HOSTS or list(LOOPBACK_HOSTS)
if not CSFLITE_PUBLIC and set(ALLOWED_HOSTS) - set(LOOPBACK_HOSTS):
    raise ImproperlyConfigured(
        "CSFLITE_ALLOWED_HOSTS goes beyond localhost and 127.0.0.1, but CSFLITE_PUBLIC is not true. "
        "Turn on public mode and set CSFLITE_PASSWORD, or use loopback names only."
    )

INSTALLED_APPS = [
    "django.contrib.sessions",
    "csflite.assessments",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",  # INV-19: stays on for every POST route
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "csflite.urls"
WSGI_APPLICATION = "csflite.wsgi.application"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {"context_processors": ["django.template.context_processors.request"]},
    },
]

# SQLite at a fixed path. No setting moves it (design §9). Migrations are a separate command, never run
# at startup (INV-25). Django's SQLite backend turns foreign key enforcement on for every connection (INV-23).
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": "/data/csflite.db",
    }
}

# Sessions live in the database, so they survive a restart (INV-32).
SESSION_ENGINE = "django.contrib.sessions.backends.db"

LANGUAGE_CODE = "en-us"
TIME_ZONE = "UTC"
USE_I18N = False
USE_TZ = True

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# Logs go unbuffered to stdout, never to files (INV-26, standards §4). Nothing here logs request bodies.
LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {"plain": {"format": "{asctime} {levelname} {name}: {message}", "style": "{"}},
    "handlers": {"stdout": {"class": "logging.StreamHandler", "stream": "ext://sys.stdout", "formatter": "plain"}},
    "root": {"handlers": ["stdout"], "level": "INFO"},
    "loggers": {"django": {"handlers": ["stdout"], "level": "INFO", "propagate": False}},
}
