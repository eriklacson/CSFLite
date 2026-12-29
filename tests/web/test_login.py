"""The public-mode login (design §10, INV-17, INV-19, INV-31, INV-32, F-12, standards §6, plan T-21, T-23).

Public-mode requests arrive as HTTPS through the proxy (`https_client`), so these tests hold once the
HTTPS redirect exists (T-25).
"""

import logging
from datetime import timedelta

import pytest
from django.test import Client

HTTPS = {"HTTP_X_FORWARDED_PROTO": "https", "HTTP_HOST": "testserver"}
WRONG = "Wrong password."


def _session_ids():
    from django.contrib.sessions.models import Session

    return set(Session.objects.values_list("session_key", flat=True))


def _signed_in(client):
    return client.get("/", **HTTPS).status_code == 200


# --- local mode ----------------------------------------------------------------------------------


@pytest.mark.usefixtures("local_mode")
@pytest.mark.parametrize("method", ["get", "post"])
def test_local_mode_has_no_login_page(client, method):
    assert getattr(client, method)("/login").status_code == 404


@pytest.mark.django_db
@pytest.mark.usefixtures("local_mode")
def test_local_mode_needs_no_login(client):
    r = client.get("/")

    assert r.status_code == 200
    assert b"CSFLite is running" in r.content


# --- public mode: no session ---------------------------------------------------------------------


@pytest.mark.django_db
@pytest.mark.usefixtures("public_mode")
@pytest.mark.parametrize("path", ["/", "/assessments/new", "/no-such-page"])
def test_every_page_redirects_to_login(https_client, path):
    """INV-17."""
    r = https_client.get(path)

    assert r.status_code == 302
    assert r["Location"] == "/login"


@pytest.mark.django_db
@pytest.mark.usefixtures("public_mode")
def test_a_post_without_a_session_is_refused(https_client):
    r = https_client.post("/", {"x": "1"})

    assert r.status_code == 302
    assert r["Location"] == "/login"


@pytest.mark.django_db
@pytest.mark.usefixtures("public_mode")
@pytest.mark.parametrize("https", [True, False])
def test_healthz_needs_no_session(client, https):
    """INV-17 exemption (G-10). The health check calls it over plain HTTP from inside the container."""
    r = client.get("/healthz", **(HTTPS if https else {}))

    assert r.status_code == 200
    assert r.content == b"ok"


@pytest.mark.django_db
@pytest.mark.usefixtures("public_mode")
def test_the_login_page_shows_a_password_form(https_client):
    r = https_client.get("/login")
    body = r.content.decode()

    assert r.status_code == 200
    assert 'type="password"' in body
    assert 'name="password"' in body
    assert 'method="post"' in body.lower()
    assert "csrfmiddlewaretoken" in body


# --- public mode: signing in ---------------------------------------------------------------------


@pytest.mark.django_db
def test_the_right_password_signs_in(https_client, public_mode):
    r = https_client.post("/login", {"password": public_mode})

    assert r.status_code == 302
    assert r["Location"] == "/"
    assert _signed_in(https_client)


@pytest.mark.django_db
@pytest.mark.usefixtures("public_mode")
@pytest.mark.parametrize("typed", ["not-the-password", "", "   "])
def test_a_wrong_or_blank_password_shows_the_form_again(https_client, typed):
    """F-12: status 200, "Wrong password.", no session."""
    r = https_client.post("/login", {"password": typed})

    assert r.status_code == 200
    assert WRONG in r.content.decode()
    assert 'name="password"' in r.content.decode()
    assert _session_ids() == set()
    assert not _signed_in(https_client)


@pytest.mark.django_db
def test_a_password_that_only_starts_right_is_wrong(https_client, public_mode):
    r = https_client.post("/login", {"password": public_mode + "x"})

    assert r.status_code == 200
    assert not _signed_in(https_client)


@pytest.mark.django_db
@pytest.mark.usefixtures("public_mode")
def test_a_post_with_no_password_field_is_wrong(https_client):
    r = https_client.post("/login", {})

    assert r.status_code == 200
    assert WRONG in r.content.decode()


@pytest.mark.django_db
def test_the_check_uses_constant_time_compare(https_client, public_mode, monkeypatch):
    """INV-31."""
    from django.utils.crypto import constant_time_compare as real

    seen = []

    def spy(a, b):
        seen.append(True)
        return real(a, b)

    import csflite.assessments.views as views

    monkeypatch.setattr(views, "constant_time_compare", spy)
    https_client.post("/login", {"password": public_mode})

    assert seen


@pytest.mark.django_db
def test_signing_in_starts_a_new_session_id(https_client, public_mode):
    """INV-31: a session ID from before the login is not kept."""
    from django.conf import settings

    session = https_client.session
    session["before"] = "login"
    session.save()
    before = session.session_key
    https_client.cookies[settings.SESSION_COOKIE_NAME] = before

    https_client.post("/login", {"password": public_mode})
    after = https_client.cookies[settings.SESSION_COOKIE_NAME].value

    assert after != before
    assert before not in _session_ids()
    assert _signed_in(https_client)


@pytest.mark.django_db
def test_a_session_lasts_12_hours_from_sign_in(https_client, public_mode):
    """INV-32: the end time is fixed at sign-in, so later activity cannot extend it."""
    from django.utils import timezone

    https_client.post("/login", {"password": public_mode})
    session = https_client.session
    expected = timezone.now() + timedelta(hours=12)

    assert abs((session.get_expiry_date() - expected).total_seconds()) < 60
    assert isinstance(session.get("_session_expiry"), str), "expiry must be a fixed time, not a length"


@pytest.mark.usefixtures("public_mode")
def test_session_cookie_settings_in_public_mode():
    """INV-32. The CSRF cookie keeps Django's defaults."""
    from django.conf import settings

    assert settings.SESSION_COOKIE_HTTPONLY is True
    assert settings.SESSION_COOKIE_SAMESITE == "Lax"
    assert settings.SESSION_COOKIE_AGE == 43200
    assert settings.SESSION_SAVE_EVERY_REQUEST is False
    assert settings.SESSION_EXPIRE_AT_BROWSER_CLOSE is False
    assert settings.CSRF_COOKIE_HTTPONLY is False
    assert settings.CSRF_COOKIE_SAMESITE == "Lax"


@pytest.mark.django_db
def test_the_session_cookie_is_httponly_and_lax(https_client, public_mode):
    from django.conf import settings

    https_client.post("/login", {"password": public_mode})
    cookie = https_client.cookies[settings.SESSION_COOKIE_NAME]

    assert cookie["httponly"]
    assert cookie["samesite"] == "Lax"
    assert cookie["max-age"] in (43200, 43199, "43200", "43199")


@pytest.mark.django_db
def test_a_session_is_stored_in_the_database(public_mode):
    """INV-32: a session is a database row, so it outlives the process. The smoke check restarts the container."""
    first = Client(**HTTPS)
    first.post("/login", {"password": public_mode})
    second = Client(**HTTPS)
    second.cookies = first.cookies

    assert _signed_in(second)
    assert len(_session_ids()) == 1


# --- CSRF (INV-19) -------------------------------------------------------------------------------


@pytest.mark.parametrize("mode", ["local_mode", "public_mode"])
def test_csrf_middleware_is_on(request, mode):
    from django.conf import settings

    request.getfixturevalue(mode)

    assert "django.middleware.csrf.CsrfViewMiddleware" in settings.MIDDLEWARE


@pytest.mark.django_db
def test_a_login_without_a_csrf_token_is_refused(public_mode):
    c = Client(enforce_csrf_checks=True, **HTTPS)
    r = c.post("/login", {"password": public_mode}, HTTP_ORIGIN="https://testserver")

    assert r.status_code == 403
    assert not _signed_in(c)


@pytest.mark.django_db
def test_a_login_with_a_csrf_token_works(public_mode):
    c = Client(enforce_csrf_checks=True, **HTTPS)
    c.get("/login")
    token = c.cookies["csrftoken"].value
    r = c.post("/login", {"password": public_mode, "csrfmiddlewaretoken": token}, HTTP_ORIGIN="https://testserver")

    assert r.status_code == 302
    assert _signed_in(c)


# --- rate limit (standards §6) -------------------------------------------------------------------


@pytest.mark.django_db
def test_the_11th_wrong_password_in_a_minute_gets_429(https_client, public_mode):
    for _ in range(10):
        assert https_client.post("/login", {"password": "wrong"}).status_code == 200

    assert https_client.post("/login", {"password": "wrong"}).status_code == 429


@pytest.mark.django_db
def test_after_the_limit_even_the_right_password_gets_429(https_client, public_mode):
    """The password is not checked once the limit is reached."""
    for _ in range(10):
        https_client.post("/login", {"password": "wrong"})

    r = https_client.post("/login", {"password": public_mode})

    assert r.status_code == 429
    assert _session_ids() == set()


@pytest.mark.django_db
def test_the_limit_counts_across_the_whole_app(public_mode):
    for _ in range(10):
        Client(**HTTPS).post("/login", {"password": "wrong"}, REMOTE_ADDR="192.0.2.1")

    assert Client(**HTTPS).post("/login", {"password": "wrong"}, REMOTE_ADDR="192.0.2.2").status_code == 429


@pytest.mark.django_db
def test_right_passwords_do_not_count(https_client, public_mode):
    for _ in range(11):
        assert https_client.post("/login", {"password": public_mode}).status_code == 302


@pytest.mark.django_db
def test_the_limit_ends_with_the_minute(https_client, public_mode, monkeypatch):
    import time

    now = 1_800_000_000.0
    monkeypatch.setattr(time, "time", lambda: now)
    for _ in range(10):
        https_client.post("/login", {"password": "wrong"})
    assert https_client.post("/login", {"password": "wrong"}).status_code == 429

    now += 60
    assert https_client.post("/login", {"password": public_mode}).status_code == 302


@pytest.mark.usefixtures("public_mode")
def test_the_count_is_kept_in_the_local_memory_cache():
    from django.conf import settings

    assert settings.CACHES["default"]["BACKEND"] == "django.core.cache.backends.locmem.LocMemCache"


# --- logs (INV-18, INV-31, standards §4) ---------------------------------------------------------


@pytest.mark.django_db
def test_a_failed_login_is_logged_without_the_typed_value(https_client, public_mode, caplog):
    typed = f"canary-{public_mode[-8:]}-typed"
    with caplog.at_level(logging.DEBUG):
        https_client.post("/login", {"password": typed})

    assert "login failed" in caplog.text
    assert typed not in caplog.text


@pytest.mark.django_db
def test_the_password_never_appears_in_logs(https_client, public_mode, caplog):
    """A canary password, right and wrong, at DEBUG level."""
    with caplog.at_level(logging.DEBUG):
        https_client.get("/login")
        https_client.post("/login", {"password": public_mode + "-wrong"})
        https_client.post("/login", {"password": public_mode})
        https_client.get("/")
        for _ in range(11):
            https_client.post("/login", {"password": public_mode + "-wrong"})

    assert public_mode not in caplog.text
