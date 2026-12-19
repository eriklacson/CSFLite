#!/usr/bin/env bash
# Check script for plan plan-path. Usage: check.sh T-1 | T-2 | T-3 | T-4
# Exit 0 only if the named task's check passes. Run from anywhere inside the repo.
# Compares against a fixed base commit, so it still tests the real change after merge.
# Mutation runs happen in a temporary copy. The real repo is never touched.
set -u
cd "$(git rev-parse --show-toplevel)" || exit 2
TASK="${1:-}"

python3 -I - "$TASK" <<'PY'
import hashlib, json, re, subprocess, sys, tempfile
from pathlib import Path

task = sys.argv[1]
STUB = "plan-path"
BASE = "1797461e33c909063a90404a4e689182361e989d"
SETTINGS = ".claude/settings.json"
TEST = "harness/loop/tests/test_settings.py"
SCOPE = f"docs/scopes/{STUB}.scope.md"
AGENTS = "AGENTS.md"
ADR = "docs/specs/adr/ADR-0012-least-access-agent-settings.md"
JIG_TEST_SHA256 = "9732dc21d3c1c92b6b1eccd5127e0f3b570bcc239508f5839dd2b54260884eb4"  # jig bf8a1df
PYTEST = ["poetry", "run", "python", "-m", "pytest"]
CHANGEABLE = {SETTINGS, TEST, AGENTS, ADR, SCOPE, "harness/plans/CURRENT"}
CHANGEABLE_DIRS = (f"harness/drafts/{STUB}/", f"harness/plans/{STUB}/")
NEW_TEST = "test_folder_rules_cannot_climb_out"
GUARD = "Bash(bash harness/plans/*..*)"
MARK = "**2026-12-19 (plan-path).**"


def fail(msg):
    print(f"FAIL {task}: {msg}")
    sys.exit(1)


def run(*cmd):
    return subprocess.run(list(cmd), capture_output=True, text=True)


def read(path):
    try:
        return Path(path).read_text(encoding="utf-8")
    except FileNotFoundError:
        fail(f"{path} not found")


def at_base(path):
    r = run("git", "show", f"{BASE}:{path}")
    if r.returncode != 0:
        fail(f"cannot read {path} at base {BASE}: {r.stderr.strip()}")
    return r.stdout


def base_settings():
    return json.loads(at_base(SETTINGS))


def expected_settings():
    """The base settings with the guard added at the end of the ask list."""
    s = base_settings()
    s["permissions"]["ask"] = s["permissions"]["ask"] + [GUARD]
    return s


def changed_files():
    names = run("git", "diff", "--name-only", BASE).stdout.split()
    names += run("git", "ls-files", "--others", "--exclude-standard").stdout.split()
    return sorted(set(names))


def only_allowed_changes():
    bad = [n for n in changed_files() if n not in CHANGEABLE and not n.startswith(CHANGEABLE_DIRS)]
    if bad:
        fail("files outside this plan changed: " + ", ".join(bad))


def same_test_as_jig():
    if hashlib.sha256(read(TEST).encode("utf-8")).hexdigest() != JIG_TEST_SHA256:
        fail(f"{TEST} is not byte-identical to jig's at bf8a1df")


def settings_as_planned():
    try:
        real = json.loads(read(SETTINGS))
    except json.JSONDecodeError as e:
        fail(f"{SETTINGS} is not valid JSON: {e}")
    if real != expected_settings():
        fail(f"{SETTINGS} differs from the planned settings:\n" + json.dumps(real["permissions"], indent=2))
    if list(real["permissions"]) != ["allow", "ask", "deny"]:
        fail(f"{SETTINGS} lists must be in the order allow, ask, deny")


def functions(text):
    """Map each top-level test function name to its full text, decorators included."""
    out = {}
    for m in re.finditer(r"^((?:@[^\n]*\n)*)def (\w+)\(.*?(?=^@|^def |\Z)", text, re.M | re.S):
        out[m.group(2)] = m.group(0).rstrip()
    return out


def test_on(test_text, settings):
    """Run `test_text` against `settings` in a temporary copy. Returns (exit code, output)."""
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / ".claude").mkdir()
        (root / SETTINGS).write_text(json.dumps(settings, indent=2), encoding="utf-8")
        (root / TEST).parent.mkdir(parents=True)
        (root / TEST).write_text(test_text, encoding="utf-8")
        r = run(*PYTEST, "-q", "-o", "addopts=", "-p", "no:cacheprovider",
                str(root / TEST), "--rootdir", str(root))
        return r.returncode, (r.stdout + r.stderr)[-1500:]


def t1():
    only_allowed_changes()
    same_test_as_jig()
    new = read(TEST)
    new_fns, old_fns = functions(new), functions(at_base(TEST))
    if set(new_fns) - set(old_fns) != {NEW_TEST}:
        fail(f"expected exactly one new test, {NEW_TEST}; new ones: {sorted(set(new_fns) - set(old_fns))}")
    for name, body in old_fns.items():
        if new_fns.get(name) != body:
            fail(f"existing test {name} changed or was removed")
    code, out = test_on(new, base_settings())
    if code != 1:
        fail(f"{TEST} must fail (exit 1) on the base settings, got exit {code}:\n{out}")
    good = expected_settings()
    code, out = test_on(new, good)
    if code != 0:
        fail(f"{TEST} must pass on the planned settings, got exit {code}:\n{out}")
    s = json.loads(json.dumps(good))
    s["permissions"]["ask"].remove(GUARD)
    if test_on(new, s)[0] == 0:
        fail(f"{TEST} passes with the guard removed")
    print(f"PASS {task}: {TEST} matches jig's, fails on the base settings and without the guard, passes on the "
          "planned settings, and the old tests are unchanged")


def t2():
    only_allowed_changes()
    same_test_as_jig()
    settings_as_planned()
    r = run(*PYTEST, "-q", "-o", "addopts=", "-p", "no:cacheprovider", "harness/loop/tests")
    if r.returncode != 0:
        fail("harness tests fail:\n" + (r.stdout + r.stderr)[-1500:])
    print(f"PASS {task}: {SETTINGS} matches the plan and all harness tests pass")


def t3():
    only_allowed_changes()
    same_test_as_jig()
    settings_as_planned()
    agents = read(AGENTS)
    if "Any other command asks first" in agents:
        fail(f"{AGENTS} still says 'Any other command asks first'")
    for n in ["read-only", "`ls`", "classifier", "`..`", "`approve.sh` always asks", "even in auto mode",
              "Black, Ruff and Bandit"]:
        if n not in agents:
            fail(f"{AGENTS} does not say '{n}'")
    print(f"PASS {task}: AGENTS.md says which commands ask, and that a check path with .. asks first")


def t4():
    only_allowed_changes()
    same_test_as_jig()
    settings_as_planned()
    base, adr = at_base(ADR), read(ADR)
    p, b = adr.find(MARK), adr.find("## Alternatives Considered\n")
    first = adr.find("**2026-12-19.**")
    if p == -1:
        fail(f"{ADR} has no amendment starting '{MARK}'")
    if not (-1 < first < p < b):
        fail(f"the new amendment must come after the first one and before Alternatives Considered in {ADR}")
    if adr[:p] + adr[b:] != base:
        fail(f"{ADR} changed outside the new amendment")
    amend = adr[p:b]
    for n in ["`Bash(bash harness/plans/*..*)`", "`approve.sh`", "fixed list", "`Bash(python3 -c *)`",
              "Any other command asks first", "read-only", "classifier", "eriklacson/jig#12"]:
        if n not in amend:
            fail(f"the new amendment does not mention {n}")
    print(f"PASS {task}: ADR-0012 has a second dated amendment, and the rest of it is unchanged")


{"T-1": t1, "T-2": t2, "T-3": t3, "T-4": t4}.get(task, lambda: (print(f"unknown task '{task}'"), sys.exit(2)))()
PY
