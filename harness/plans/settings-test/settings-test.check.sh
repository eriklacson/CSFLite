#!/usr/bin/env bash
# Check script for plan settings-test. Usage: check.sh T-1 | T-2 | T-3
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
STUB = "settings-test"
BASE = "d7a0463270756c5af203d171cac2be3b47ca9c14"
SETTINGS = ".claude/settings.json"
TEST = "harness/loop/tests/test_settings.py"
SCOPE = f"docs/scopes/{STUB}.scope.md"
AGENTS, HREADME = "AGENTS.md", "harness/README.md"
ADR = "docs/specs/adr/ADR-0012-least-access-agent-settings.md"
ADR_INDEX = "docs/specs/adr/README.md"
JIG_TEST_SHA256 = "515c7fb624251de3e43309ac26e717fff220f557a6608d9c1330b1cd1fde3ef4"  # jig 7bdec6e
PYTEST = ["poetry", "run", "python", "-m", "pytest"]
CHANGEABLE = {TEST, AGENTS, HREADME, ADR, ADR_INDEX, SCOPE, "harness/plans/CURRENT"}
CHANGEABLE_DIRS = (f"harness/drafts/{STUB}/", f"harness/plans/{STUB}/")
NEW_TESTS = ["test_no_path_rules_for_glob_grep", "test_only_env_example_exception"]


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


def changed_files():
    names = run("git", "diff", "--name-only", BASE).stdout.split()
    names += run("git", "ls-files", "--others", "--exclude-standard").stdout.split()
    return sorted(set(names))


def only_allowed_changes():
    bad = [n for n in changed_files() if n not in CHANGEABLE and not n.startswith(CHANGEABLE_DIRS)]
    if bad:
        fail("files outside this plan changed: " + ", ".join(bad))
    if read(SETTINGS) != at_base(SETTINGS):
        fail(f"{SETTINGS} changed; this plan must not change it")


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
    new, old = read(TEST), at_base(TEST)
    if hashlib.sha256(new.encode("utf-8")).hexdigest() != JIG_TEST_SHA256:
        fail(f"{TEST} is not byte-identical to jig's at 7bdec6e")
    new_fns, old_fns = functions(new), functions(old)
    for name in NEW_TESTS:
        if name not in new_fns:
            fail(f"{name} not found in {TEST}")
    for name, body in old_fns.items():
        if new_fns.get(name) != body:
            fail(f"existing test {name} changed or was removed")
    settings = json.loads(read(SETTINGS))
    code, out = test_on(new, settings)
    if code != 0:
        fail(f"{TEST} fails on the current settings:\n{out}")

    def with_rule(key, rule):
        s = json.loads(json.dumps(settings))
        s["permissions"].setdefault(key, []).append(rule)
        return s

    # Each broken copy must fail the new test file. Where the base test file passed it, the gap was real.
    broken = [("deny", "Edit(!**)"), ("deny", "Edit(!*.key)"), ("deny", "Edit(!.env)"),
              ("deny", "Edit(!/harness/plans/**)"), ("ask", "Edit(!.env.example)"),
              ("allow", "Edit(!.env.example)"), ("deny", "Read(!secrets/**)"),
              ("allow", "Glob(docs/**)"), ("deny", "Grep(src/**)"), ("ask", "Glob(/harness/**)")]
    for key, rule in broken:
        s = with_rule(key, rule)
        code, out = test_on(new, s)
        if code == 0:
            fail(f"{TEST} passes with {rule} in the {key} list")
        if test_on(old, s)[0] != 0 and rule.startswith(("Edit(!**)", "Glob(docs")):
            fail(f"expected the base test file to miss {rule} in {key}, but it caught it; recheck the mutation")
    for key, rule in [("allow", "Glob(*)"), ("deny", "Grep(*)")]:
        code, out = test_on(new, with_rule(key, rule))
        if code != 0:
            fail(f"{TEST} fails on {rule}, which has no path:\n{out}")
    print(f"PASS {task}: the new tests pass on the current settings, catch every broken copy, and the old tests are unchanged")


def same_test_as_jig():
    if hashlib.sha256(read(TEST).encode("utf-8")).hexdigest() != JIG_TEST_SHA256:
        fail(f"{TEST} no longer matches jig's at 7bdec6e")


def t2():
    only_allowed_changes()
    same_test_as_jig()
    agents, hreadme = read(AGENTS), read(HREADME)
    for n in ["default permission mode", "Every rule there that names a path"]:
        if n not in agents:
            fail(f"{AGENTS} does not say '{n}'")
    for n in ["Every file rule there", "need no prompt. Any other edit asks first."]:
        if n in agents:
            fail(f"{AGENTS} still says '{n}'")
    if "the folder Claude Code was started in" not in hreadme:
        fail(f"{HREADME} does not say a leading / means 'the folder Claude Code was started in'")
    r = run(*PYTEST, "-q", "-o", "addopts=", "-p", "no:cacheprovider", "harness/loop/tests")
    if r.returncode != 0:
        fail("harness tests fail:\n" + (r.stdout + r.stderr)[-1500:])
    print(f"PASS {task}: the docs say when an edit asks first and what a leading / means, and all harness tests pass")


def t3():
    only_allowed_changes()
    same_test_as_jig()
    if run("git", "cat-file", "-e", f"{BASE}:{ADR}").returncode == 0:
        fail(f"{ADR} already existed at the base commit")
    others = [p.name for p in Path("docs/specs/adr").glob("ADR-0012-*.md") if p.as_posix() != ADR]
    if others:
        fail("another ADR uses number 0012: " + ", ".join(others))
    adr = read(ADR)
    if not adr.startswith("# ADR-0012: Agent Tool Settings Follow Least Access"):
        fail(f"{ADR} must start with '# ADR-0012: Agent Tool Settings Follow Least Access'")
    sections = ["## Status", "## Date", "## Context", "## Decision", "## Consequences",
                "## Alternatives Considered", "## Relationship to other ADRs"]
    pos = [adr.find(s + "\n") for s in sections]
    if -1 in pos:
        fail(f"{ADR} is missing section(s): " + ", ".join(s for s, p in zip(sections, pos) if p == -1))
    if pos != sorted(pos):
        fail(f"{ADR} sections are out of order")
    status = adr[pos[0]:pos[1]]
    date = adr[pos[1]:pos[2]]
    if "Accepted" not in status:
        fail(f"{ADR} status is not Accepted")
    if "2026-12-12" not in date:
        fail(f"{ADR} date is not 2026-12-12")
    decision = adr[pos[3]:pos[4]]
    for n in ["`Edit(docs/**)`", "`Edit(/harness/drafts/**)`", "`.env*`", "`*.key`", "`*.pem`", "`*.secret`",
              "`Edit(!.env.example)`", "`Edit(/harness/plans/**)`", "`Edit(path)`", "harness/loop/tests/test_settings.py"]:
        if n not in decision:
            fail(f"{ADR} Decision does not mention {n}")
    consequences = adr[pos[4]:pos[5]]
    for n in ["`Bash(python *)`", "`acceptEdits`", "started in"]:
        if n not in consequences:
            fail(f"{ADR} Consequences does not mention {n}")
    alternatives = adr[pos[5]:pos[6]]
    for n in ["`Edit(*)`", "Rejected"]:
        if n not in alternatives:
            fail(f"{ADR} Alternatives Considered does not mention {n}")
    if "ADR-0010" not in adr[pos[6]:]:
        fail(f"{ADR} does not relate itself to ADR-0010")
    row = "| [0012](ADR-0012-least-access-agent-settings.md) | Agent tool settings follow least access |"
    index = read(ADR_INDEX).splitlines()
    if row not in index:
        fail(f"{ADR_INDEX} has no row: {row}")
    if index.index(row) != index.index(next(l for l in index if l.startswith("| [0011]"))) + 1:
        fail(f"the 0012 row must come right after the 0011 row in {ADR_INDEX}")
    print(f"PASS {task}: ADR-0012 has every section, records the decision, and the ADR index lists it")


{"T-1": t1, "T-2": t2, "T-3": t3}.get(task, lambda: (print(f"unknown task '{task}'"), sys.exit(2)))()
PY
