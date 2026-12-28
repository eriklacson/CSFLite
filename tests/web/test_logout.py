"""`/logout`: POST only, CSRF-protected, public mode only (design §13, ADR-0013, plan T-21, T-24)."""

import pytest
from django.test import Client

HTTPS = {"HTTP_X_FORWARDED_PROTO": "https", "HTTP_HOST": "testserver"}


def _sign_in(client, password):
    r = client.post("/login", {"password": password})
    assert r.status_code == 302
    assert client.get("/").status_code == 200


@pytest.mark.usefixtures("local_mode")
@pytest.mark.parametrize("method", ["get", "post"])
def test_local_mode_has_no_logout(client, method):
    assert getattr(client, method)("/logout").status_code == 404


@pytest.mark.django_db
def test_logout_ends_the_session_and_returns_to_login(https_client, public_mode):
    from django.contrib.sessions.models import Session

    _sign_in(https_client, public_mode)
    r = https_client.post("/logout")

    assert r.status_code == 302
    assert r["Location"] == "/login"
    assert Session.objects.count() == 0
    r = https_client.get("/")
    assert r.status_code == 302
    assert r["Location"] == "/login"


@pytest.mark.django_db
def test_the_old_cookie_no_longer_works(https_client, public_mode):
    from django.conf import settings

    _sign_in(https_client, public_mode)
    old = https_client.cookies[settings.SESSION_COOKIE_NAME].value
    https_client.post("/logout")
    other = Client(**HTTPS)
    other.cookies[settings.SESSION_COOKIE_NAME] = old

    assert other.get("/").status_code == 302


@pytest.mark.django_db
def test_get_does_not_log_out(https_client, public_mode):
    _sign_in(https_client, public_mode)

    assert https_client.get("/logout").status_code == 405
    assert https_client.get("/").status_code == 200


@pytest.mark.django_db
def test_logout_without_a_csrf_token_is_refused(public_mode):
    c = Client(enforce_csrf_checks=True, **HTTPS)
    c.get("/login")
    token = c.cookies["csrftoken"].value
    c.post("/login", {"password": public_mode, "csrfmiddlewaretoken": token}, HTTP_ORIGIN="https://testserver")
    assert c.get("/").status_code == 200

    r = c.post("/logout", HTTP_ORIGIN="https://testserver")

    assert r.status_code == 403
    assert c.get("/").status_code == 200


@pytest.mark.django_db
def test_logout_with_a_csrf_token_works(public_mode):
    c = Client(enforce_csrf_checks=True, **HTTPS)
    c.get("/login")
    c.post(
        "/login",
        {"password": public_mode, "csrfmiddlewaretoken": c.cookies["csrftoken"].value},
        HTTP_ORIGIN="https://testserver",
    )
    # A sign-in rotates the CSRF token, as Django's own login does.
    page = c.get("/").content.decode()
    r = c.post("/logout", {"csrfmiddlewaretoken": c.cookies["csrftoken"].value}, HTTP_ORIGIN="https://testserver")

    assert 'action="/logout"' in page
    assert r.status_code == 302
    assert r["Location"] == "/login"
    assert c.get("/").status_code == 302


@pytest.mark.django_db
def test_logout_without_a_session_goes_to_login(https_client, public_mode):
    r = https_client.post("/logout")

    assert r.status_code == 302
    assert r["Location"] == "/login"
