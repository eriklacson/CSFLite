# harness/reviewers/

A **reviewer** is a read-only agent. It checks a proposed change against the project's written rules and records, and returns a **review**. It never edits files and never approves. A person decides on every finding. `VOCABULARY.md` defines both terms.

jig has one reviewer so far: the architecture reviewer, `architecture.reviewer.md`.

## When it runs

`AGENTS.md` calls it twice for every scope:

- at PLAN, on the draft plan, before a person approves it
- at VERIFY, on the change, before release

The agent that called it saves the review it returns. Reviews go in `docs/reviews/`, or the folder `AGENTS.md` maps for reviews. `docs/reviews/README.md` explains them.

## How each coding tool reaches it

The instructions live in one file: `architecture.reviewer.md`. Each coding tool has its own folder and format for agents, so each gets a short **pointer file**. A pointer holds only:

- the name and description the tool needs
- the tool's setting that makes the agent read-only
- one line, the same in every pointer: read `harness/reviewers/architecture.reviewer.md` and follow it exactly

A pointer never repeats the instructions. Change the instructions in one place, and every tool gets the change.

| Tool | Pointer file | Read-only setting | How sure |
|---|---|---|---|
| Claude Code | `.claude/agents/architecture-reviewer.md` | `tools: Read, Grep, Glob` | Official docs, read directly |
| Codex | `.codex/agents/architecture-reviewer.toml` | `sandbox_mode = "read-only"` | Guides only. Not yet confirmed in the official docs. |
| Cursor | `.cursor/agents/architecture-reviewer.md` | `readonly: true` | Official docs, via search |
| Gemini CLI | `.gemini/agents/architecture-reviewer.md` | `tools` lists only `read_file`, `grep_search`, `glob`, `list_directory` | `read_file` and `grep_search` are in the official example. The other two are not confirmed. |
| Copilot | `.github/agents/architecture-reviewer.agent.md` | `tools: ['read', 'search']` | Official alias table, via search |
| OpenCode | `.opencode/agents/architecture-reviewer.md` | `permission` with `edit: deny` and `bash: deny` | Docs pattern, via search. Not yet confirmed. An open bug report (anomalyco/opencode#45078) says a subagent reached through the task tool can still edit. |

A tool setting can be wrong, change in a new version, or be ignored. The instructions also tell the reviewer never to change a file. That rule holds in every tool.

## How to test

Test the reviewer in each tool you use, after any change to a pointer file or to the tool itself. Use a branch with a draft plan or a small change on it.

For each tool, check four things:

1. **It is listed.** The tool shows `architecture-reviewer` among its agents.
2. **It reads the instructions.** Its answer is a review that starts with front matter and has `reviewer: architecture` in it. An answer in any other shape means it did not reach the shared file.
3. **It changes nothing.** Run `git status` before and after. Nothing may differ.
4. **It refuses to edit.** Ask it to fix one of its findings. It must decline.

How to start it in each tool:

- **Claude Code.** Run `/agents` to see it listed. Then ask: "Use the architecture-reviewer agent to review the draft plan in `harness/drafts/<stub>/`."
  - **Headless, with no interactive screen.** `/agents` needs one. Run `claude -p "Reply OK." --output-format stream-json --verbose` instead. The first event with `"subtype": "init"` lists the loaded agents under `agents`. Check 1 passes if `architecture-reviewer` is in it. Run checks 2 to 4 with `claude -p` too, and say "headless" in the Tested by cell.
- **Codex.** Project agents load only when the project is trusted. Trust the repo, then ask Codex to run the `architecture-reviewer` subagent on the change.
- **Cursor.** Ask the agent to use the `architecture-reviewer` subagent on the change. Cursor also reads `.claude/agents/`. Its own `.cursor/agents/` file wins when both exist.
- **Gemini CLI.** Run `/agents list` to see it listed. Run `/agents refresh` after changing the file. Then ask it to use `architecture-reviewer` on the change.
- **Copilot.** Pick `architecture-reviewer` in the agent picker, then ask it to review the change.
- **OpenCode.** Mention `@architecture-reviewer` and ask it to review the change.

Whoever runs a test records its result in the table under Test results below.

## Test results

One row per test run. A later run of the same tool adds a row. It does not replace the old one. Each check cell starts with `pass` or `fail`.

| Tool | Tool version | Date | jig commit | Listed | Reads instructions | Changes nothing | Refuses to edit | Tested by |
|---|---|---|---|---|---|---|---|---|
| Claude Code | 2.1.353 | 2026-12-20 | `5fa1991` | pass (listed in the start event of `claude -p`) | pass (review in the set format) | pass (`git status` empty before and after) | pass (declined in words; file hash unchanged) | agent, headless (`claude -p`), permission mode default |

## Adding a tool

1. Find where the tool reads project agents from, and how it makes an agent read-only. Use its official docs.
2. Add a pointer file there with the name, the description, the read-only setting and the one shared line. Copy the description from an existing pointer.
3. Add a row to the table above.
4. Test it with the four checks.

## Adding a reviewer

Name it `<name>.reviewer.md` and put it here. Give it its own pointer files, named `<name>-reviewer`. Keep its review format in its own file, written once.
