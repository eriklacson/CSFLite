"""TD-1: test tools are dev dependencies only, so the image does not ship them."""

from pathlib import Path

import tomllib

PYPROJECT = Path(__file__).resolve().parents[2] / "pyproject.toml"


def test_pytest_is_not_a_runtime_dependency():
    poetry = tomllib.loads(PYPROJECT.read_text(encoding="utf-8"))["tool"]["poetry"]
    assert "pytest" not in poetry["dependencies"]
    assert "pytest" in poetry["group"]["dev"]["dependencies"]
