"""The plain error page (standards F-2, F-4, G-17, plan T-77).

One page for an unhandled exception and an unreachable database: status 500, two fixed lines, and no
detail about what broke.
"""

import secrets

import pytest
from django.test import Client

HTTPS = {"HTTP_X_FORWARDED_PROTO": "https"}
LINES = ("Something went wrong.", "Try again. If it keeps happening, check the application logs.")


def _canary():
    return f"canary-{secrets.token_hex(8)}"


def _database_down(canary):
    """Every query fails the way a lost SQLite file or a full disk does."""
    from django.db import OperationalError, connection

    def refuse(execute, sql, params, many, context):
        raise OperationalError(f"unable to open database file {canary}")

    return connection.execute_wrapper(refuse)


def _assert_plain_page(response, canary):
    body = response.content.decode()
    assert response.status_code == 500
    assert response["Content-Type"].startswith("text/html")
    for line in LINES:
        assert line in body
    for detail in (canary, "Traceback", "Error:", "OperationalError", "RuntimeError", "database", ".py"):
        assert detail not in body


@pytest.mark.usefixtures("local_mode")
def test_a_crash_in_a_view_shows_the_plain_page(monkeypatch):
    from csflite.assessments import views

    canary = _canary()

    def crash(*args, **kwargs):
        raise RuntimeError(canary)

    monkeypatch.setattr(views, "render", crash)
    # `/assessments/new` only renders a form, so the crash is the first thing that happens.
    response = Client(raise_request_exception=False).get("/assessments/new")

    _assert_plain_page(response, canary)


@pytest.mark.django_db
@pytest.mark.usefixtures("local_mode")
def test_an_unreachable_database_shows_the_same_page():
    canary = _canary()

    with _database_down(canary):
        response = Client(raise_request_exception=False).get("/")

    _assert_plain_page(response, canary)


@pytest.mark.django_db
def test_public_mode_with_the_database_down_shows_the_same_page(public_mode):
    canary = _canary()
    client = Client(raise_request_exception=False, **HTTPS)
    assert client.post("/login", {"password": public_mode}).status_code == 302

    # The failure is in the session check, before any view runs.
    with _database_down(canary):
        response = client.get("/")

    _assert_plain_page(response, canary)


@pytest.mark.django_db
@pytest.mark.usefixtures("local_mode")
def test_the_health_check_still_answers_with_the_database_down():
    client = Client(raise_request_exception=False)

    with _database_down(_canary()):
        health = client.get("/healthz")
        home = client.get("/")

    assert (health.status_code, health.content) == (200, b"ok")
    assert LINES[0] in home.content.decode()
