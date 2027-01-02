"""Code rules that CI checks and neither Ruff nor the tests do (plan T-79).

Usage: python tests/ci/check_rules.py all
       python tests/ci/check_rules.py <name> [<name> ...]

Each check returns a list of problems. Any problem means exit code 1. Ruff holds the two import bans,
CO-17 and CO-19 (`pyproject.toml`).
"""

import ast
import os
import re
import sys
from pathlib import Path

import tomllib

ROOT = Path(__file__).resolve().parents[2]
SKIP_DIRS = {".git", ".venv", "venv", "var"}

# CO-8. `PORT` is the one exception in Phase 4. `DJANGO_SETTINGS_MODULE` is Django's own variable.
OTHER_NAMES = {"PORT", "DJANGO_SETTINGS_MODULE"}

# CO-18. Packages that bring a task queue, a scheduler or Redis.
QUEUE_PACKAGES = {
    "apscheduler",
    "arq",
    "celery",
    "django-background-tasks",
    "django-celery-beat",
    "django-q",
    "django-q2",
    "django-rq",
    "dramatiq",
    "huey",
    "kombu",
    "procrastinate",
    "redis",
    "rq",
}

# INV-29. Words that claim an organization passed. "certificate" and "not compliance" do not match.
CLAIMS = re.compile(r"(?i)\b(compliant|certified|compliance (achieved|confirmed|verified))\b")


def _files(*patterns):
    return sorted(p for pattern in patterns for p in ROOT.glob(pattern) if p.is_file())


def migrations():
    """CO-14: the models and the migrations agree."""
    sys.path.insert(0, str(ROOT))
    os.environ["DJANGO_SETTINGS_MODULE"] = "csflite.settings_test"
    import django
    from django.conf import settings
    from django.core.management import call_command

    settings.DATABASES["default"]["NAME"] = ":memory:"
    django.setup()
    try:
        call_command("makemigrations", check=True, dry_run=True, verbosity=1)
    except SystemExit:
        return ["CO-14: a model change has no migration. Run `manage.py makemigrations`."]
    return []


def no_javascript_build():
    """CO-16: no `package.json` and no `node_modules`."""
    problems = []
    for folder, dirs, files in os.walk(ROOT):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
        found = [d for d in dirs if d == "node_modules"] + [f for f in files if f == "package.json"]
        problems += [f"CO-16: {Path(folder, name).relative_to(ROOT)} is not allowed" for name in found]
    return problems


def no_task_queues():
    """CO-18: the lock file holds no task-queue package."""
    lock = tomllib.loads((ROOT / "poetry.lock").read_text(encoding="utf-8"))
    locked = {p["name"].lower().replace("_", "-") for p in lock["package"]}
    return [f"CO-18: poetry.lock holds {name}" for name in sorted(locked & QUEUE_PACKAGES)]


def _variable_read(node):
    """The argument that names the variable, if `node` reads the environment. Otherwise None."""
    if isinstance(node, ast.Subscript) and ast.unparse(node.value) == "os.environ":
        return node.slice
    if isinstance(node, ast.Call) and node.args:
        called = ast.unparse(node.func)
        if called in {"os.environ.get", "os.environ.setdefault", "os.environ.pop", "os.getenv", "_flag"}:
            return node.args[0]
    return None


def env_prefix():
    """CO-8: every environment variable the app reads starts with `CSFLITE_`."""
    problems = []
    for path in _files("manage.py", "csflite/**/*.py", "tools/**/*.py"):
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            arg = _variable_read(node)
            if arg is None:
                continue
            where = f"{path.relative_to(ROOT)}:{node.lineno}"
            if isinstance(arg, ast.Constant):
                if not arg.value.startswith("CSFLITE_") and arg.value not in OTHER_NAMES:
                    problems.append(f"CO-8: {where} reads {arg.value}, which has no CSFLITE_ prefix")
            # `_flag(name)` in settings.py passes its argument on. Its callers are checked instead.
            elif ast.unparse(arg) != "name":
                problems.append(f"CO-8: {where} reads a variable whose name this check cannot see")
    return problems


def no_compliance_claims():
    """INV-29: nothing that reaches a screen or an export claims compliance or certification."""
    paths = _files("csflite/**/*.html", "csflite/**/*.py", "tools/**/*.py", "data/*.csv", "tests/fixtures/golden/*.csv")
    return [
        f"INV-29: {path.relative_to(ROOT)}:{number} claims compliance or certification"
        for path in paths
        for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1)
        if CLAIMS.search(line)
    ]


CHECKS = {
    "migrations": migrations,
    "no-javascript-build": no_javascript_build,
    "no-task-queues": no_task_queues,
    "env-prefix": env_prefix,
    "no-compliance-claims": no_compliance_claims,
}


def main(argv):
    names = list(CHECKS) if argv[1:] == ["all"] else argv[1:]
    if not names or any(n not in CHECKS for n in names):
        print(f"usage: check_rules.py all | {' | '.join(CHECKS)}", file=sys.stderr)
        return 2
    failed = False
    for name in names:
        problems = CHECKS[name]()
        failed = failed or bool(problems)
        print(f"{'FAIL' if problems else 'PASS'} {name}")
        for problem in problems:
            print(f"  {problem}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
