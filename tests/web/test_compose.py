"""The local compose file (INV-15, plan T-11, T-16)."""

import re
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
COMPOSE = PROJECT_ROOT / "docker-compose.yml"


def _compose():
    import yaml

    return yaml.safe_load(COMPOSE.read_text(encoding="utf-8"))


def _service():
    services = _compose()["services"]
    assert len(services) == 1, f"expected one service, found {sorted(services)}"
    return next(iter(services.values()))


def _environment(service):
    env = service.get("environment", {})
    if isinstance(env, list):
        env = dict(item.split("=", 1) for item in env)
    return env


def test_compose_publishes_on_loopback_only():
    assert _service()["ports"] == ["127.0.0.1:${PORT:-8000}:${PORT:-8000}"]


def test_compose_passes_port():
    assert _environment(_service())["PORT"] == "${PORT:-8000}"


def test_compose_takes_the_secret_key_from_the_environment():
    """The key comes from `.env` or the shell. The compose file holds no value (INV-18)."""
    value = str(_environment(_service())["CSFLITE_SECRET_KEY"])

    assert re.fullmatch(r"\$\{CSFLITE_SECRET_KEY(:?[-?][^}]*)?\}", value), value
    assert "${CSFLITE_SECRET_KEY:-}" == value or value.startswith("${CSFLITE_SECRET_KEY:?")


def test_compose_builds_this_repo():
    assert _service()["build"] in (".", {"context": "."})
