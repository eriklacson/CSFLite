"""The local compose file: the data folder and the step 3 variables (design §11, INV-25, plan T-21, T-26)."""

import re
from pathlib import Path

import pytest

PROJECT_ROOT = Path(__file__).resolve().parents[2]
COMPOSE = PROJECT_ROOT / "docker-compose.yml"


def _service():
    import yaml

    services = yaml.safe_load(COMPOSE.read_text(encoding="utf-8"))["services"]
    assert len(services) == 1
    return next(iter(services.values()))


def _environment():
    env = _service().get("environment", {})
    if isinstance(env, list):
        env = dict(item.split("=", 1) for item in env)
    return {k: str(v) for k, v in env.items()}


def test_var_is_mounted_at_data():
    """The host's ./var holds the SQLite file and evidence, not ./data, which holds csf_lookup.csv."""
    volumes = _service().get("volumes", [])

    assert volumes == ["./var:/data"]


@pytest.mark.parametrize("name", ["CSFLITE_PUBLIC", "CSFLITE_PASSWORD", "CSFLITE_ALLOWED_HOSTS"])
def test_the_new_variables_are_passed_from_the_environment(name):
    """The value comes from `.env` or the shell. The compose file holds none (INV-18)."""
    value = _environment()[name]

    assert value == f"${{{name}:-}}"


def test_public_mode_stays_off_in_the_local_profile():
    """Design §11: the local profile leaves CSFLITE_PUBLIC unset. Compose passes an empty value at most."""
    assert not re.search(r"CSFLITE_PUBLIC:-\s*true", COMPOSE.read_text(encoding="utf-8"))


def test_compose_does_not_run_migrations():
    """INV-25: migrations are a separate command, `docker compose run --rm csflite python manage.py migrate`."""
    service = _service()

    assert "migrate" not in str(service.get("command", ""))
    assert "migrate" not in str(service.get("entrypoint", ""))
