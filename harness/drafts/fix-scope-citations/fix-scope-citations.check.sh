#!/usr/bin/env bash
# Check script for plan fix-scope-citations. Usage: check.sh T-1
# Exit 0 only if the named task's check passes. Run from anywhere inside the repo.
# Compares against a fixed base commit, so it still tests the real change after merge.
set -u
cd "$(git rev-parse --show-toplevel)" || exit 2
TASK="${1:-}"

python3 -I - "$TASK" <<'PY'
import re, subprocess, sys
from pathlib import Path

task = sys.argv[1]
BASE = "4fce48b1cb26957058e8a9de279198d2f2cf979e"
GAPS = "docs/specs/standards-gaps.md"
STD = "docs/specs/standards.md"
SCOPE = "docs/scopes/fix-scope-citations.scope.md"
OLD = re.compile(r'scope "(In scope|Out of scope|Out of scope for Phase 4|What carries over unchanged|What is retired|Acceptance|What Phase 4 is)"')
# Files where old headings may still be named on purpose.
OLD_ALLOWED = {"docs/specs/phase-4/web-interface-scope.md"}


def fail(msg):
    print(f"FAIL {task}: {msg}")
    sys.exit(1)


def run(*cmd):
    return subprocess.run(list(cmd), capture_output=True, text=True)


def row(path, rid):
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        if line.startswith(f"| {rid} |"):
            return line
    fail(f"no {rid} row in {path}")


if task == "T-1":
    if run("git", "cat-file", "-e", BASE).returncode != 0:
        fail(f"base commit {BASE} not found")

    # SC-1: the three rows cite the new IDs.
    for path, rid, want in ((GAPS, "G-1", "scope §5 NG-2"), (GAPS, "G-3", "scope §4 D-4"), (STD, "CO-4", "scope §5 NG-8")):
        line = row(path, rid)
        if want not in line:
            fail(f"{rid} in {path} does not cite '{want}'")
        if OLD.search(line):
            fail(f"{rid} in {path} still cites an old heading")

    # SC-2: no old-heading citation left in docs/, outside the allowed files and the check records.
    hits = []
    for f in run("git", "ls-files", "docs/").stdout.split():
        if f in OLD_ALLOWED or f.startswith("docs/specs/checks/") or not f.endswith(".md"):
            continue
        for n, line in enumerate(Path(f).read_text(encoding="utf-8").splitlines(), 1):
            if OLD.search(line):
                hits.append(f"{f}:{n}")
    if hits:
        fail("old scope headings still cited: " + ", ".join(hits))

    # SC-3: only the three lines changed, and only the listed files.
    changed = set(run("git", "diff", "--name-only", BASE, "--", "docs/").stdout.split())
    changed |= set(run("git", "diff", "--name-only", "--", "docs/").stdout.split())
    changed |= set(run("git", "ls-files", "--others", "--exclude-standard", "docs/").stdout.split())
    extra = sorted(changed - {GAPS, STD, SCOPE})
    if extra:
        fail("files in docs/ changed that this plan does not list: " + ", ".join(extra))
    for path, expected in ((GAPS, 2), (STD, 1)):
        diff = run("git", "diff", "-U0", BASE, "--", path).stdout
        minus = [l for l in diff.splitlines() if l.startswith("-") and not l.startswith("---")]
        plus = [l for l in diff.splitlines() if l.startswith("+") and not l.startswith("+++")]
        if len(minus) != expected or len(plus) != expected:
            fail(f"{path}: expected {expected} changed line(s), found -{len(minus)} +{len(plus)}")

else:
    print("usage: check.sh T-1")
    sys.exit(2)

print(f"PASS {task}")
PY
