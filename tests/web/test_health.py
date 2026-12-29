"""The placeholder home page, `/healthz` and the host check (plan T-11, T-13)."""

import pytest


@pytest.mark.django_db
def test_home_page_answers(client):
    assert client.get("/").status_code == 200


def test_healthz_returns_ok(client):
    r = client.get("/healthz")

    assert r.status_code == 200
    assert r.content == b"ok"
    assert r["Content-Type"].startswith("text/plain")


@pytest.mark.django_db
@pytest.mark.parametrize("host", ["localhost", "127.0.0.1"])
def test_loopback_hosts_are_answered(client, host):
    assert client.get("/healthz", HTTP_HOST=host).status_code == 200
    assert client.get("/", HTTP_HOST=host).status_code == 200


@pytest.mark.parametrize("host", ["evil.example", "csflite.example.com"])
def test_other_hosts_get_400(client, host):
    assert client.get("/healthz", HTTP_HOST=host).status_code == 400
    assert client.get("/", HTTP_HOST=host).status_code == 400
