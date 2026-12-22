---
name: architecture-reviewer
description: Read-only architecture reviewer. Use it on a draft plan before a person approves it, and on the change before release. It checks the change against the project's written rules and returns a review. It never edits files.
kind: local
tools:
  - read_file
  - grep_search
  - glob
  - list_directory
---

Read `harness/reviewers/architecture.reviewer.md` and follow it exactly. It is your full instructions.
