"""Every environment variable the code reads is listed in `.env.example` (CO-20).

Variables use the `CSFLITE_` prefix. `PORT` is the one Phase 4 exception (CO-8).
"""

import re
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
CODE = PROJECT_ROOT / "csflite"
ENV_EXAMPLE = PROJECT_ROOT / ".env.example"

NAME_IN_CODE = re.compile(r"""["'](CSFLITE_[A-Z0-9_]+)["']""")
NAME_IN_EXAMPLE = re.compile(r"^([A-Z][A-Z0-9_]*)=", re.MULTILINE)


def _read_in_code():
    names = set()
    for path in CODE.rglob("*.py"):
        names |= set(NAME_IN_CODE.findall(path.read_text(encoding="utf-8")))
    return names


def _listed():
    return set(NAME_IN_EXAMPLE.findall(ENV_EXAMPLE.read_text(encoding="utf-8")))


def test_code_reads_some_variables():
    """Guards the scan itself: an empty scan would make the next test pass for nothing."""
    assert "CSFLITE_SECRET_KEY" in _read_in_code()


def test_every_variable_the_code_reads_is_listed():
    assert sorted(_read_in_code() - _listed()) == []


def test_listed_variables_use_the_prefix():
    assert sorted(n for n in _listed() if not n.startswith("CSFLITE_") and n != "PORT") == []


def test_example_holds_no_values():
    """`.env.example` names variables. A value there could be a real secret (INV-18)."""
    lines = ENV_EXAMPLE.read_text(encoding="utf-8").splitlines()
    filled = [line for line in lines if NAME_IN_EXAMPLE.match(line) and line.split("=", 1)[1].strip()]
    assert filled == []
