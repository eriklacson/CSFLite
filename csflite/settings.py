"""Django settings for CSFLite.

Every setting an operator can change comes from a `CSFLITE_` environment variable. No file holds a
secret value (INV-18). Step 2 of plan phase4-web-interface adds the startup guards.
"""

import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

SECRET_KEY = os.environ.get("CSFLITE_SECRET_KEY", "")
DEBUG = os.environ.get("CSFLITE_DEBUG", "false").strip().lower() == "true"

ALLOWED_HOSTS: list[str] = []

INSTALLED_APPS = [
    "csflite.assessments",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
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

DATABASES: dict = {}

LANGUAGE_CODE = "en-us"
TIME_ZONE = "UTC"
USE_I18N = False
USE_TZ = True

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
