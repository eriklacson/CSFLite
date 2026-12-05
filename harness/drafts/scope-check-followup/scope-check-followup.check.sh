#!/usr/bin/env bash
# Check script for plan scope-check-followup. Usage: check.sh T-1 ... T-3
# Exit 0 only if the named task's check passes. Run from anywhere inside the repo.
# Compares against a fixed base commit, so it still tests the real change after merge.
# Mutation runs happen in a temporary copy. The real repo is never touched.
set -u
cd "$(git rev-parse --show-toplevel)" || exit 2
TASK="${1:-}"

python3 -I - "$TASK" <<'PY'
import re, shutil, subprocess, sys, tempfile
from pathlib import Path

task = sys.argv[1]
BASE = "3e8bbe3465297e7302feff2eea31c9bec4571261"
TESTS = "harness/loop/tests/test_scope_check.py"
PLANLIB = "harness/loop/planlib.py"
SCOPE = "docs/scopes/scope-check-followup.scope.md"
AGENTS = "AGENTS.md"
RULES = "harness/rules.md"
CHANGEABLE = {TESTS, AGENTS, RULES, SCOPE}
UNCHANGED = [PLANLIB, "harness/loop/approve.sh", "harness/loop/mark-done.sh", "harness/loop/scope-check.sh"]
OLD_WORDING = re.compile(
    r"only warns about a plan without a valid scope|which warns, but does not fail, on a plan with no valid scope"
)
# Repo-wide searches skip this plan's own scope (it quotes the old wording), the check
# records, and the plans folders (CHK-0008 #1).
SEARCH_SKIP = (SCOPE, "docs/specs/checks/", "harness/plans/", "harness/drafts/")


def fail(msg):
    print(f"FAIL {task}: {msg}")
    sys.exit(1)


def run(*cmd, cwd=None):
    return subprocess.run(list(cmd), capture_output=True, text=True, cwd=cwd)


def read(path):
    try:
        return Path(path).read_text(encoding="utf-8")
    except FileNotFoundError:
        fail(f"{path} not found")


def test_body(name):
    m = re.search(rf"^def {name}\(.*?(?=^def |\Z)", read(TESTS), re.M | re.S)
    if not m:
        fail(f"{name} not found in {TESTS}")
    return m.group(0)


def pytest(root, name, extra_root=None):
    """Run one test file entry from `root`. Returns the exit code."""
    cmd = ["poetry", "run", "python", "-m", "pytest", "-q", "-o", "addopts=", "-p", "no:cacheprovider",
           f"{root}/{TESTS}", "-k", name, "--rootdir", str(root)]
    return run(*cmd)


def mutation(name, old, new):
    """The test must pass on the real tree and fail when `old` is replaced by `new` in a temporary copy."""
    real = pytest(Path.cwd(), name)
    if real.returncode != 0:
        fail(f"{name} fails on the real tree:\n" + (real.stdout + real.stderr)[-1500:])
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        shutil.copytree("harness/loop", root / "harness" / "loop", ignore=shutil.ignore_patterns("__pycache__", ".pytest_cache"))
        (root / "docs" / "scopes").mkdir(parents=True)
        shutil.copy("docs/scopes/template.scope.md", root / "docs" / "scopes" / "template.scope.md")
        target = root / PLANLIB
        text = target.read_text(encoding="utf-8")
        if text.count(old) != 1:
            fail(f"mutation pattern not found exactly once in {PLANLIB}: {old!r}")
        target.write_text(text.replace(old, new), encoding="utf-8")
        mutated = pytest(root, name)
        if mutated.returncode == 0:
            fail(f"{name} still PASSES with the fix removed, so it does not guard the fix")


def only_listed_changes():
    changed = set(run("git", "diff", "--name-only", BASE).stdout.split())
    changed |= set(run("git", "ls-files", "--others", "--exclude-standard").stdout.split())
    changed = {f for f in changed if not f.startswith("harness/plans/") and not f.startswith("harness/drafts/")}
    extra = sorted(changed - CHANGEABLE)
    if extra:
        fail("files changed that this plan does not list: " + ", ".join(extra))
    for f in UNCHANGED:
        if run("git", "diff", "--quiet", BASE, "--", f).returncode != 0:
            fail(f"{f} changed, but this plan changes no code")


def other_tests_unchanged(allowed):
    """Only the named tests may differ from the base commit."""
    old = run("git", "show", f"{BASE}:{TESTS}").stdout
    def tests(text):
        return {m.group(1): m.group(0) for m in re.finditer(r"^def (test_\w+)\(.*?(?=^def |\Z)", text, re.M | re.S)}
    a, b = tests(old), tests(read(TESTS))
    if set(a) != set(b):
        fail("tests were added or removed: " + ", ".join(sorted(set(a) ^ set(b))))
    changed = sorted(n for n in a if a[n] != b[n] and n not in allowed)
    if changed:
        fail("other tests changed: " + ", ".join(changed))


only_listed_changes()

if task == "T-1":
    name = "test_approve_refuses_template_scope"
    body = test_body(name)
    if "ready for plan" not in body:
        fail("the test does not set the template's status to 'ready for plan'")
    if "template itself" not in body:
        fail("the test does not assert the 'template itself' message")
    other_tests_unchanged({name})
    mutation(
        name,
        "    if scope.resolve() == TEMPLATE.resolve():\n",
        "    if False:\n",
    )

elif task == "T-2":
    name = "test_empty_row_id_fails"
    body = test_body(name)
    if "| |" not in body:
        fail("the test record has no row with an empty first cell")
    if "empty Row ID" not in body:
        fail("the test does not assert the 'empty Row ID' message")
    other_tests_unchanged({"test_approve_refuses_template_scope", name})
    mutation(
        name,
        "                if not row_id:\n",
        "                if False:\n",
    )

elif task == "T-3":
    other_tests_unchanged({"test_approve_refuses_template_scope", "test_empty_row_id_fails"})
    row = next((l for l in read(AGENTS).splitlines() if l.startswith("| scopes |")), "")
    if not row:
        fail("AGENTS.md has no scopes row")
    p11 = next((l for l in read(RULES).splitlines() if l.startswith("| P-11 |")), "")
    if not p11:
        fail("harness/rules.md has no P-11 row")
    for label, text in (("AGENTS.md scopes row", row), ("harness/rules.md P-11", p11)):
        if "not a file" not in text:
            fail(f"{label} does not say --all warns only when the scope_doc is not a file")
        if "outside the repo" not in text:
            fail(f"{label} does not say --all fails on a scope outside the repo")
    hits = []
    for f in run("git", "ls-files").stdout.split():
        if f.startswith(SEARCH_SKIP) or f == SCOPE or not f.endswith((".md", ".yaml", ".sh", ".py")):
            continue
        for n, line in enumerate(read(f).splitlines(), 1):
            if OLD_WORDING.search(line):
                hits.append(f"{f}:{n}")
    if hits:
        fail("old --all wording still present: " + ", ".join(hits))

else:
    print("usage: check.sh T-1 ... T-3")
    sys.exit(2)

print(f"PASS {task}")
PY
