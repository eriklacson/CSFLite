"""The step 3 startup guards (INV-14 b and c, INV-20, F-5, plan T-21, T-22).

Each check starts a fresh Python process, as the container does, and expects it to exit with an error.
"""

import json
import secrets

import pytest

SHOW = (
    "import django, json\n"
    "django.setup()\n"
    "from django.conf import settings\n"
    "print(json.dumps({'public': settings.CSFLITE_PUBLIC, 'hosts': settings.ALLOWED_HOSTS}))\n"
)


@pytest.fixture
def starts(run_settings):
    """Start Django with the given environment. Returns what the settings hold."""

    def _starts(**env):
        r = run_settings(SHOW, **env)
        assert r.returncode == 0, r.stderr
        return json.loads(r.stdout.strip().splitlines()[-1])

    return _starts


@pytest.fixture
def refuses(run_settings):
    """Start Django with the given environment. It must exit with an error that names `name`."""

    def _refuses(name, **env):
        r = run_settings(SHOW, **env)
        assert r.returncode != 0, r.stdout
        assert "ImproperlyConfigured" in r.stderr
        assert name in r.stderr

    return _refuses


def test_local_mode_is_the_default(starts):
    assert starts() == {"public": False, "hosts": ["localhost", "127.0.0.1"]}


def test_public_turns_on_only_with_true(starts):
    assert starts(CSFLITE_PUBLIC="true", CSFLITE_PASSWORD=secrets.token_hex(8))["public"] is True
    assert starts(CSFLITE_PUBLIC="1")["public"] is False
    assert starts(CSFLITE_PUBLIC="")["public"] is False


@pytest.mark.parametrize("value", [None, "", "   "])
def test_public_mode_without_a_password_refuses_to_start(value, refuses):
    """INV-14 (b)."""
    env = {"CSFLITE_PUBLIC": "true"}
    if value is not None:
        env["CSFLITE_PASSWORD"] = value
    refuses("CSFLITE_PASSWORD", **env)


def test_the_guard_error_never_holds_the_password(run_settings):
    canary = f"canary-{secrets.token_hex(16)}"
    r = run_settings(SHOW, CSFLITE_ALLOWED_HOSTS="csflite.example.com", CSFLITE_PASSWORD=canary)

    assert r.returncode != 0
    assert canary not in r.stdout + r.stderr


def test_allowed_hosts_are_read_from_the_environment_in_public_mode(starts):
    hosts = starts(
        CSFLITE_PUBLIC="true",
        CSFLITE_PASSWORD=secrets.token_hex(8),
        CSFLITE_ALLOWED_HOSTS=" csflite.example.com , localhost ",
    )["hosts"]

    assert hosts == ["csflite.example.com", "localhost"]


def test_loopback_hosts_need_no_public_mode(starts):
    assert starts(CSFLITE_ALLOWED_HOSTS="127.0.0.1,localhost")["hosts"] == ["127.0.0.1", "localhost"]


# "0.0.0.0" here is a host name a request could send, not an address to bind.
WIDENED = ["csflite.example.com", "localhost,csflite.example.com", "*", "0.0.0.0"]  # noqa: S104


@pytest.mark.parametrize("hosts", WIDENED)
def test_widened_hosts_without_public_mode_refuse_to_start(hosts, refuses):
    """INV-14 (c)."""
    refuses("CSFLITE_ALLOWED_HOSTS", CSFLITE_ALLOWED_HOSTS=hosts)
    refuses("CSFLITE_ALLOWED_HOSTS", CSFLITE_ALLOWED_HOSTS=hosts, CSFLITE_PUBLIC="false")


def test_debug_in_public_mode_refuses_to_start(refuses):
    """INV-20."""
    refuses("CSFLITE_DEBUG", CSFLITE_PUBLIC="true", CSFLITE_PASSWORD=secrets.token_hex(8), CSFLITE_DEBUG="true")


def test_debug_in_local_mode_still_starts(starts):
    starts(CSFLITE_DEBUG="true")
