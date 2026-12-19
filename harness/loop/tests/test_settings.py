"""Tests for .claude/settings.json: the file rules must be rules Claude Code actually matches.

Claude Code checks file edits against Edit(path) rules only. An Edit rule covers every tool that
edits files, Write included. A Write(path), NotebookEdit(path) or MultiEdit(path) rule is accepted
but matches nothing, so it protects nothing.

What the tests pin:
- No Write, NotebookEdit or MultiEdit rule with a path other than `*`.
- The deny list blocks edits to approved plans and to secret files.
- `Edit(!.env.example)` comes after `Edit(.env*)`, so `.env.example` stays editable. A `!` rule
  lifts only the deny rules before it.
- Least access: the only file-edit rules in the allow list are for docs/ and drafts.
- No Glob or Grep rule with a path other than `*`. Like Write(path), they match nothing.
- The only `!` rule is `Edit(!.env.example)` in the deny list. Any other, such as `Edit(!**)`,
  could lift the secret-file rules.
- No Bash allow rule pre-approves a whole program, such as `Bash(python *)` or `Bash(npm *)`. Such a
  rule lets the agent run any code with no prompt. Narrow rules, such as `Bash(poetry run pytest *)`,
  are fine.
- `approve.sh` always asks first, because a person approves plans. No allow rule names it.
- A Bash allow rule that ends in a folder and `*`, such as `Bash(bash harness/plans/*)`, has a
  matching ask rule for `..`, such as `Bash(bash harness/plans/*..*)`. Without it, `..` climbs out
  of the folder, for example to run `approve.sh` with no prompt.
"""

import json
import re
from pathlib import Path

import pytest

REAL = Path(__file__).resolve().parents[3]
SETTINGS = json.loads((REAL / ".claude" / "settings.json").read_text(encoding="utf-8"))
PERMS = SETTINGS.get("permissions", {})
ALLOW = PERMS.get("allow", [])
DENY = PERMS.get("deny", [])
ALL_RULES = ALLOW + PERMS.get("ask", []) + DENY

WRITE_TOOL_PATH_RULE = re.compile(r"^(Write|NotebookEdit|MultiEdit)\((?!\*\)$).+\)$")
FILE_EDIT_RULE = re.compile(r"^(Edit|Write|NotebookEdit|MultiEdit)(\(.*\))?$")
SEARCH_TOOL_PATH_RULE = re.compile(r"^(Glob|Grep)\((?!\*\)$).+\)$")
NEGATION_RULE = re.compile(r"^\w+\(\s*!")

DENIED = ["Edit(.env*)", "Edit(*.key)", "Edit(*.pem)", "Edit(*.secret)", "Edit(/harness/plans/**)"]
ALLOWED_EDITS = ["Edit(docs/**)", "Edit(/harness/drafts/**)"]

ASK = PERMS.get("ask", [])
BASH_RULE = re.compile(r"^Bash(\((.*)\))?$")
# Text before a rule's first `*` that names a whole program or launcher, so the rule runs any code.
BROAD_PREFIXES = {
    "",
    "python",
    "python3",
    "python -m",
    "python3 -m",
    "pytest",
    "pip",
    "pip3",
    "poetry",
    "poetry run",
    "poetry run python",
    "uv",
    "uv run",
    "npm",
    "npm run",
    "npx",
    "node",
    "bash",
    "sh",
    "zsh",
    "env",
    "sudo",
    "make",
    "docker",
    "git",
}
APPROVE_ASK = [
    "Bash(bash harness/loop/approve.sh *)",
    "Bash(harness/loop/approve.sh *)",
    "Bash(./harness/loop/approve.sh *)",
    "Bash(python3 -I harness/loop/planlib.py approve *)",
]


def test_no_path_rules_for_write_tools():
    bad = [r for r in ALL_RULES if WRITE_TOOL_PATH_RULE.match(r)]
    assert not bad, f"these rules match nothing; use Edit(path) in their place: {bad}"


@pytest.mark.parametrize("rule", DENIED)
def test_deny_rule_present(rule):
    assert rule in DENY


def test_env_example_exception_after_env_rule():
    assert "Edit(!.env.example)" in DENY
    assert "Edit(.env*)" in DENY
    assert DENY.index("Edit(!.env.example)") > DENY.index("Edit(.env*)")


def test_allow_list_grants_only_scoped_edits():
    edits = [r for r in ALLOW if FILE_EDIT_RULE.match(r)]
    assert sorted(edits) == sorted(ALLOWED_EDITS)


def test_no_path_rules_for_glob_grep():
    bad = [r for r in ALL_RULES if SEARCH_TOOL_PATH_RULE.match(r)]
    assert not bad, f"these rules match nothing: {bad}"


def test_only_env_example_exception():
    found = [(key, r) for key in ("allow", "ask", "deny") for r in PERMS.get(key, []) if NEGATION_RULE.match(r)]
    assert found == [("deny", "Edit(!.env.example)")]


def test_no_broad_bash_allow_rules():
    broad = []
    for rule in ALLOW:
        m = BASH_RULE.match(rule)
        if not m:
            continue
        pattern = m.group(2)
        if pattern is None or ("*" in pattern and pattern.split("*", 1)[0].rstrip(" :") in BROAD_PREFIXES):
            broad.append(rule)
    assert not broad, f"these rules let the agent run any code with no prompt: {broad}"


@pytest.mark.parametrize("rule", APPROVE_ASK)
def test_approve_asks_first(rule):
    assert rule in ASK


def test_allow_never_names_approve():
    bad = [r for r in ALLOW if "approve.sh" in r or "planlib.py" in r]
    assert not bad


def test_folder_rules_cannot_climb_out():
    missing = []
    for rule in ALLOW:
        m = BASH_RULE.match(rule)
        if not m or not m.group(2) or not re.search(r"/\*+$", m.group(2)):
            continue
        guard = f"Bash({m.group(2).rstrip('*')}*..*)"
        if guard not in ASK:
            missing.append(guard)
    assert not missing, f"add these ask rules, so `..` cannot climb out of the folder: {missing}"
