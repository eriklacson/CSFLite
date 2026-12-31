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

# The reference data (CO-7, design §8). The operator can point this at another file (G-26). The default
# is the file the image ships, `/app/data/csf_lookup.csv`. A bad file stops the app at startup (F-9).
CSFLITE_CSF_LOOKUP = os.environ.get("CSFLITE_CSF_LOOKUP", "").strip() or str(BASE_DIR / "data" / "csf_lookup.csv")

# Where evidence files are stored (design §8, §9; CO-1). They are never static files and have no public URL
# (INV-11): only the download view serves them.
CSFLITE_MEDIA_ROOT = os.environ.get("CSFLITE_MEDIA_ROOT", "").strip() or "/data/evidence"
MEDIA_ROOT = CSFLITE_MEDIA_ROOT
STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"},
}

INSTALLED_APPS = [
    "django.contrib.sessions",
    "django.contrib.staticfiles",
    "csflite.assessments",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",  # static files only, never evidence (INV-11)
    "django.contrib.sessions.middleware.SessionMiddleware",
    "csflite.assessments.login.PublicModeLoginMiddleware",  # INV-17: public mode needs a signed-in session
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
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "csflite.assessments.context_processors.login",
            ]
        },
    },
]

# HTTPS rules, public mode only (INV-30, design §10). Public mode runs behind the operator's TLS proxy.
# A request is HTTPS only when the proxy sets `X-Forwarded-Proto: https`. Plain HTTP is redirected,
# except `/healthz`, which the container health check calls over plain HTTP. HSTS covers this host only.
# Local mode runs over plain HTTP on loopback, so none of this applies there.
if CSFLITE_PUBLIC:
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
    SECURE_SSL_REDIRECT = True
    SECURE_REDIRECT_EXEMPT = [r"^healthz$"]
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
    SECURE_HSTS_SECONDS = 365 * 24 * 60 * 60
    SECURE_HSTS_INCLUDE_SUBDOMAINS = False
    SECURE_HSTS_PRELOAD = False

# SQLite at a fixed path. No setting moves it (design §9). Migrations are a separate command, never run
# at startup (INV-25). Django's SQLite backend turns foreign key enforcement on for every connection (INV-23).
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": "/data/csflite.db",
    }
}

# Sessions live in the database, so they survive a restart (INV-32). A session lasts 12 hours from
# sign-in. The login view fixes its end time, so activity does not extend it.
SESSION_ENGINE = "django.contrib.sessions.backends.db"
SESSION_COOKIE_AGE = 12 * 60 * 60
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = "Lax"
SESSION_SAVE_EVERY_REQUEST = False
SESSION_EXPIRE_AT_BROWSER_CLOSE = False

# The `/login` rate limit counts wrong passwords here. The local-memory cache is shared by the whole app
# because Gunicorn runs one worker (standards §6, AD-3). It resets on restart.
CACHES = {"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache"}}

# Static files: the app's own stylesheet, served by WhiteNoise (design §7). The image build runs
# `collectstatic` into STATIC_ROOT (design §12). `/static/` needs no login, so the login page can load its
# stylesheet (INV-17). Evidence is never a static file (INV-11).
STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "staticfiles"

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
