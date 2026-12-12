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
