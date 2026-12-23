"""The Django project loads (plan phase4-web-interface, T-6 and T-7).

Each test imports the code under test inside the test, so a missing module fails the test rather than
stopping collection.
"""

import importlib
import secrets


def test_test_settings_load():
    settings = importlib.import_module("csflite.settings_test")

    assert settings.SECRET_KEY
    assert settings.ROOT_URLCONF == "csflite.urls"
    assert "csflite.assessments" in settings.INSTALLED_APPS


def test_test_settings_take_the_key_from_the_environment(monkeypatch):
    key = secrets.token_urlsafe(50)
    monkeypatch.setenv("CSFLITE_SECRET_KEY", key)
    settings = importlib.reload(importlib.import_module("csflite.settings_test"))

    assert settings.SECRET_KEY == key


def test_test_settings_generate_a_key_when_none_is_set(monkeypatch):
    monkeypatch.delenv("CSFLITE_SECRET_KEY", raising=False)
    settings = importlib.reload(importlib.import_module("csflite.settings_test"))

    assert len(settings.SECRET_KEY) >= 50


def test_django_starts_with_the_test_settings():
    import django
    from django.conf import settings

    django.setup()

    assert settings.SETTINGS_MODULE == "csflite.settings_test"
    assert "csflite.assessments" in settings.INSTALLED_APPS
