#!/usr/bin/env bash
# Check script for plan bash-rules. Usage: check.sh T-1 | T-2 | T-3 | T-4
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
STUB = "bash-rules"
BASE = "f95cbc2c11840ac05dc14a16f2a749a8652ec916"
SETTINGS = ".claude/settings.json"
TEST = "harness/loop/tests/test_settings.py"
SCOPE = f"docs/scopes/{STUB}.scope.md"
AGENTS = "AGENTS.md"
ADR = "docs/specs/adr/ADR-0012-least-access-agent-settings.md"
JIG_TEST_SHA256 = "6bec28f05da9c99a81e1305952a6efc36bc8b806470de23ce1a9e93190981db5"  # jig 427dd6e
PYTEST = ["poetry", "run", "python", "-m", "pytest"]
CHANGEABLE = {SETTINGS, TEST, AGENTS, ADR, SCOPE, "harness/plans/CURRENT"}
CHANGEABLE_DIRS = (f"harness/drafts/{STUB}/", f"harness/plans/{STUB}/")
NEW_TESTS = ["test_no_broad_bash_allow_rules", "test_approve_asks_first", "test_allow_never_names_approve"]
REMOVED = ["Bash(poetry *)", "Bash(npm *)", "Bash(npx *)", "Bash(pytest *)", "Bash(python *)"]
ADDED = ["Bash(poetry run pytest *)", "Bash(poetry run python -m pytest *)", "Bash(poetry run black --check *)",
         "Bash(poetry run ruff check *)", "Bash(poetry run bandit *)",
         "Bash(bash harness/loop/scope-check.sh *)", "Bash(harness/loop/scope-check.sh *)",
         "Bash(bash harness/loop/mark-done.sh *)", "Bash(harness/loop/mark-done.sh *)", "Bash(bash harness/plans/*)"]
ASK = ["Bash(bash harness/loop/approve.sh *)", "Bash(harness/loop/approve.sh *)", "Bash(./harness/loop/approve.sh *)",
       "Bash(python3 -I harness/loop/planlib.py approve *)"]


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
    """The base settings with the plan's changes: removed rules out, new allow rules in their place, ask list added."""
    s = base_settings()
    p = s["permissions"]
    allow = p["allow"]
    at = allow.index(REMOVED[0])
    allow = [r for r in allow if r not in REMOVED]
    allow[at:at] = ADDED
    new = {}
    for key, value in p.items():
        if key == "deny":
            new["ask"] = list(ASK)
        new[key] = allow if key == "allow" else value
    s["permissions"] = new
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
        fail(f"{TEST} is not byte-identical to jig's at 427dd6e")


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
    for name in NEW_TESTS:
        if name not in new_fns:
            fail(f"{name} not found in {TEST}")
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

    def changed(key, add=None, remove=None):
        s = json.loads(json.dumps(good))
        lst = s["permissions"].setdefault(key, [])
        if remove:
            lst.remove(remove)
        if add:
            lst.append(add)
        return s

    broad = ["Bash", "Bash(*)", "Bash(python *)", "Bash(python3 *)", "Bash(python3:*)", "Bash(python3 -m *)",
             "Bash(npm *)", "Bash(npm run *)", "Bash(npx *)", "Bash(node *)", "Bash(poetry *)", "Bash(poetry run *)",
             "Bash(poetry run python *)", "Bash(pytest *)", "Bash(bash *)", "Bash(sh *)", "Bash(uv run *)",
             "Bash(git *)", "Bash(sudo *)", "Bash(env *)", "Bash(docker *)", "Bash(make *)", "Bash(pip *)"]
    for rule in broad:
        if test_on(new, changed("allow", add=rule))[0] == 0:
            fail(f"{TEST} passes with {rule} in the allow list")
    for rule in ASK:
        if test_on(new, changed("ask", remove=rule))[0] == 0:
            fail(f"{TEST} passes when the ask rule {rule} is missing")
    for rule in ["Bash(bash harness/loop/approve.sh *)", "Bash(python3 harness/loop/planlib.py *)"]:
        if test_on(new, changed("allow", add=rule))[0] == 0:
            fail(f"{TEST} passes when the allow list names {rule}")
    print(f"PASS {task}: {TEST} matches jig's, fails on the base settings, passes on the planned ones, "
          "catches every broad or missing rule, and the old tests are unchanged")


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
    for n in ["Black, Ruff and Bandit", "`scope-check.sh`", "`mark-done.sh`", "five git commands",
              "only decides whether to ask", "`approve.sh` always asks", "can still write any file", "sandbox"]:
        if n not in agents:
            fail(f"{AGENTS} does not say '{n}'")
    print(f"PASS {task}: AGENTS.md says which commands run without a prompt and what shell rules can and cannot do")


def t4():
    only_allowed_changes()
    same_test_as_jig()
    settings_as_planned()
    base, adr = at_base(ADR), read(ADR)
    if "## Amendments" in base:
        fail(f"{ADR} already had an Amendments section at the base commit")
    a, b = adr.find("## Amendments\n"), adr.find("## Alternatives Considered\n")
    c = adr.find("## Consequences\n")
    if a == -1:
        fail(f"{ADR} has no '## Amendments' section")
    if not (c < a < b):
        fail(f"'## Amendments' must sit between Consequences and Alternatives Considered in {ADR}")
    if adr[:a] + adr[b:] != base:
        fail(f"{ADR} changed outside the Amendments section")
    amend = adr[a:b]
    for n in ["**2026-12-19.**", "`Bash(python *)`", "`approve.sh`", "sandbox", "harness/loop/tests/test_settings.py",
              "bash-rules"]:
        if n not in amend:
            fail(f"the Amendments section does not mention {n}")
    print(f"PASS {task}: ADR-0012 has a dated amendment for the shell rules, and the rest of it is unchanged")


{"T-1": t1, "T-2": t2, "T-3": t3, "T-4": t4}.get(task, lambda: (print(f"unknown task '{task}'"), sys.exit(2)))()
PY
