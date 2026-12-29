"""HTTPS rules in public mode only (design §10, INV-30, SC-6, ADR-0011, plan T-21, T-25)."""

import pytest
from django.test import Client

HTTPS = {"HTTP_X_FORWARDED_PROTO": "https"}
HSTS = "Strict-Transport-Security"


# --- settings in both modes ----------------------------------------------------------------------


@pytest.mark.usefixtures("public_mode")
def test_public_mode_https_settings():
    from django.conf import settings

    assert settings.SECURE_SSL_REDIRECT is True
    assert settings.SECURE_PROXY_SSL_HEADER == ("HTTP_X_FORWARDED_PROTO", "https")
    assert settings.SESSION_COOKIE_SECURE is True
    assert settings.CSRF_COOKIE_SECURE is True
    assert settings.SECURE_HSTS_SECONDS == 31536000
    assert settings.SECURE_HSTS_INCLUDE_SUBDOMAINS is False
    assert settings.SECURE_HSTS_PRELOAD is False


@pytest.mark.usefixtures("local_mode")
def test_local_mode_has_none_of_the_https_rules():
    from django.conf import settings

    assert settings.SECURE_SSL_REDIRECT is False
    assert settings.SECURE_PROXY_SSL_HEADER is None
    assert settings.SESSION_COOKIE_SECURE is False
    assert settings.CSRF_COOKIE_SECURE is False
    assert settings.SECURE_HSTS_SECONDS == 0


# --- public mode: redirect -----------------------------------------------------------------------


@pytest.mark.django_db
@pytest.mark.usefixtures("public_mode")
@pytest.mark.parametrize("path", ["/", "/login", "/logout", "/no-such-page"])
def test_plain_http_redirects_to_https(client, path):
    r = client.get(path)

    assert r.status_code == 301
    assert r["Location"] == f"https://testserver{path}"


@pytest.mark.django_db
@pytest.mark.usefixtures("public_mode")
def test_a_forwarded_http_request_is_redirected_too(client):
    r = client.get("/", HTTP_X_FORWARDED_PROTO="http")

    assert r.status_code == 301


@pytest.mark.django_db
@pytest.mark.usefixtures("public_mode")
def test_healthz_is_not_redirected(client):
    r = client.get("/healthz")

    assert r.status_code == 200
    assert r.content == b"ok"


@pytest.mark.django_db
@pytest.mark.usefixtures("public_mode")
@pytest.mark.parametrize("path", ["/healthz/", "/healthzx", "/x/healthz"])
def test_only_healthz_itself_is_exempt(client, path):
    assert client.get(path).status_code == 301


# --- public mode: HSTS and Secure cookies --------------------------------------------------------


@pytest.mark.django_db
@pytest.mark.usefixtures("public_mode")
@pytest.mark.parametrize("path", ["/login", "/", "/healthz"])
def test_https_responses_carry_hsts(https_client, path):
    r = https_client.get(path)

    assert r[HSTS] == "max-age=31536000"


@pytest.mark.django_db
@pytest.mark.usefixtures("public_mode")
def test_plain_healthz_carries_no_hsts(client):
    assert HSTS not in client.get("/healthz")


@pytest.mark.django_db
def test_cookies_are_secure(public_mode):
    from django.conf import settings

    c = Client(**HTTPS)
    login_page = c.get("/login")
    signed_in = c.post("/login", {"password": public_mode})

    assert login_page.cookies["csrftoken"]["secure"] is True
    assert signed_in.cookies[settings.SESSION_COOKIE_NAME]["secure"] is True


# --- local mode ----------------------------------------------------------------------------------


@pytest.mark.django_db
@pytest.mark.usefixtures("local_mode")
@pytest.mark.parametrize("headers", [{}, HTTPS])
def test_local_mode_does_not_redirect_or_send_hsts(client, headers):
    r = client.get("/", **headers)

    assert r.status_code == 200
    assert HSTS not in r
