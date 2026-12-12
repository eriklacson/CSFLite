#!/usr/bin/env bash
# Check script for plan permission-rules. Usage: check.sh T-1 | T-2 | T-3
# Exit 0 only if the named task's check passes. Run from anywhere inside the repo.
# Compares against a fixed base commit, so it still tests the real change after merge.
# Test runs against other settings happen in a temporary copy. The real repo is never touched.
set -u
cd "$(git rev-parse --show-toplevel)" || exit 2
TASK="${1:-}"

python3 -I - "$TASK" <<'PY'
import json, re, subprocess, sys, tempfile
from pathlib import Path

task = sys.argv[1]
STUB = "permission-rules"
BASE = "ce65e3ab55d8d3966b2ddf0876a5fae823b8fa33"
SETTINGS = ".claude/settings.json"
TEST = "harness/loop/tests/test_settings.py"
SCOPE = f"docs/scopes/{STUB}.scope.md"
DOCS = ["AGENTS.md", "harness/README.md"]
CHANGEABLE = {SETTINGS, TEST, SCOPE, *DOCS, "harness/plans/CURRENT"}
CHANGEABLE_DIRS = (f"harness/drafts/{STUB}/", f"harness/plans/{STUB}/")
OLD_RULES = re.compile(r"Write\((\.env|\*\.key|\*\.pem|\*\.secret|/harness/|docs/)")
SEARCH_SKIP = (SCOPE, TEST, "harness/drafts/", "harness/plans/")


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


def base_settings():
    r = run("git", "show", f"{BASE}:{SETTINGS}")
    if r.returncode != 0:
        fail(f"cannot read {SETTINGS} at base {BASE}: {r.stderr.strip()}")
    return json.loads(r.stdout)


def expected_settings():
    s = base_settings()
    swap = {
        "Write(docs/**)": "Edit(docs/**)",
        "Write(/harness/drafts/**)": "Edit(/harness/drafts/**)",
        "Write(.env*)": "Edit(.env*)",
        "Write(*.key)": "Edit(*.key)",
        "Write(*.pem)": "Edit(*.pem)",
        "Write(*.secret)": "Edit(*.secret)",
    }
    p = s["permissions"]
    p["allow"] = [swap.get(r, r) for r in p["allow"] if r != "Edit"]
    deny = [swap.get(r, r) for r in p["deny"] if r != "Write(/harness/plans/**)"]
    deny.insert(deny.index("Edit(.env*)") + 1, "Edit(!.env.example)")
    p["deny"] = deny
    return s


def changed_files():
    names = run("git", "diff", "--name-only", BASE).stdout.split()
    names += run("git", "ls-files", "--others", "--exclude-standard").stdout.split()
    return sorted(set(names))


def only_allowed_changes():
    bad = [n for n in changed_files() if n not in CHANGEABLE and not n.startswith(CHANGEABLE_DIRS)]
    if bad:
        fail("files outside this plan changed: " + ", ".join(bad))


def test_on(settings):
    """Run the settings test against `settings` in a temporary copy. Returns (exit code, output)."""
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / ".claude").mkdir()
        (root / SETTINGS).write_text(json.dumps(settings, indent=2), encoding="utf-8")
        (root / TEST).parent.mkdir(parents=True)
        (root / TEST).write_text(read(TEST), encoding="utf-8")
        r = run("poetry", "run", "python", "-m", "pytest", "-q", "-o", "addopts=", "-p", "no:cacheprovider",
                str(root / TEST), "--rootdir", str(root))
        return r.returncode, (r.stdout + r.stderr)[-1500:]


def t1():
    only_allowed_changes()
    code, out = test_on(base_settings())
    if code != 1:
        fail(f"{TEST} must fail (exit 1) on the base settings, got exit {code}:\n{out}")
    code, out = test_on(expected_settings())
    if code != 0:
        fail(f"{TEST} must pass on the fixed settings, got exit {code}:\n{out}")
    for rule in ["Edit(.env*)", "Edit(!.env.example)", "Edit(*.key)", "Edit(*.pem)", "Edit(*.secret)",
                 "Edit(/harness/plans/**)"]:
        s = expected_settings()
        s["permissions"]["deny"].remove(rule)
        if test_on(s)[0] == 0:
            fail(f"{TEST} passes when deny rule {rule} is missing")
    for rule in ["Write(docs/**)", "NotebookEdit(docs/**)", "MultiEdit(/harness/drafts/**)", "Edit", "Edit(*)",
                 "Edit(tools/**)", "Write"]:
        s = expected_settings()
        s["permissions"]["allow"].append(rule)
        if test_on(s)[0] == 0:
            fail(f"{TEST} passes when the rule {rule} is present")
    s = expected_settings()
    deny = s["permissions"]["deny"]
    deny.remove("Edit(!.env.example)")
    deny.insert(deny.index("Edit(.env*)"), "Edit(!.env.example)")
    if test_on(s)[0] == 0:
        fail(f"{TEST} passes when Edit(!.env.example) comes before Edit(.env*), where it lifts nothing")
    print(f"PASS {task}: {TEST} fails on the base settings, passes on the fixed ones, and catches each missing or bad rule")


def t2():
    only_allowed_changes()
    try:
        real = json.loads(read(SETTINGS))
    except json.JSONDecodeError as e:
        fail(f"{SETTINGS} is not valid JSON: {e}")
    if real != expected_settings():
        fail(f"{SETTINGS} differs from the expected settings:\n" + json.dumps(real["permissions"], indent=2))
    r = run("poetry", "run", "python", "-m", "pytest", "-q", "-p", "no:cacheprovider", "harness/loop/tests")
    if r.returncode != 0:
        fail("harness tests fail:\n" + (r.stdout + r.stderr)[-1500:])
    print(f"PASS {task}: {SETTINGS} matches the plan and all harness tests pass")


def t3():
    only_allowed_changes()
    agents, hreadme = (read(d) for d in DOCS)
    for name, text, needs in [
        ("AGENTS.md", agents, ["`Edit(path)`", "`Write(path)`", "`.env*`", "`.env.example`"]),
        ("harness/README.md", hreadme, ["`Edit(/harness/plans/**)`"]),
    ]:
        for n in needs:
            if n not in text:
                fail(f"{name} does not mention {n}")
    hits = []
    for f in run("git", "ls-files").stdout.split() + run("git", "ls-files", "--others", "--exclude-standard").stdout.split():
        if f.startswith(SEARCH_SKIP) or not Path(f).is_file() or f == SETTINGS:
            continue
        try:
            text = Path(f).read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        if OLD_RULES.search(text):
            hits.append(f)
    if hits:
        fail("old Write(...) rules still quoted in: " + ", ".join(hits))
    if json.loads(read(SETTINGS)) != expected_settings():
        fail(f"{SETTINGS} no longer matches the plan")
    print(f"PASS {task}: the two docs describe Edit(path) rules and no file quotes the old Write(...) rules")


{"T-1": t1, "T-2": t2, "T-3": t3}.get(task, lambda: (print(f"unknown task '{task}'"), sys.exit(2)))()
PY
