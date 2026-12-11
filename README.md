# ticket-run

A Claude Code plugin that runs one ticket end to end, with two human stops:

```
/ticket-run KEY
Start → Understand ‖ STOP → Plan (TDD) → Plan review → ‖ STOP (you approve) → Write ⇄ Verify → Test → Draft PRs → Review
```

- **Understand, then stop.** Claude explains the code the ticket touches. You ask questions, then say `go plan`.
- **Test-first plan.** Every step names its failing test first, then the smallest change that makes it pass.
- **Plan review (Elephant–Goldfish).** Fresh agents with no context read only the plan and your standards:
  comprehension, design, scope. Claude fixes the plan, then a readiness check must say GO. Then you approve.
- **Writer ⇄ verifier loop.** A writer agent codes test-first; a fresh verifier agent checks the diff against
  the plan and your standards, and returns APPROVE or CHANGES. Up to 5 rounds.
- **Your standards in every agent.** Each planner, reviewer, writer, verifier and tester gets your
  `STANDARDS.md` in full.
- **Draft PRs only.** Claude never merges, approves, deploys or pushes to protected branches.

## Install

```
/plugin marketplace add Durvesh-GQ/ticket-run
/plugin install ticket-run@ticket-run
```

## Set up (once)

1. Create the config:
   ```
   mkdir -p ~/.claude/ticket-run
   cp <plugin dir>/skills/ticket-run/config.example.json ~/.claude/ticket-run/config.json
   ```
   Fill in: `workspace_root` (where worktrees, plans and ticket state go), `repos_root` (where your repos are
   cloned), `integration_branch`, `pr_targets` (which branches each repo needs PRs for), `protected_branches`,
   and the optional tools.
2. Create your standards:
   ```
   cp <plugin dir>/skills/ticket-run/STANDARDS.template.md ~/.claude/ticket-run/STANDARDS.md
   ```
   Fill in Part 1 with your team's rules (branches, CI/CD, secrets, migrations, code style, data access).
   Part 2 has generic rules you can keep.
3. The ticket tracker is `bin/ticket.py` in the plugin folder (plain Python 3, no packages). The skill calls it
   to record each step, so another session or a human can see where a ticket is:
   `python3 <plugin dir>/bin/ticket.py show KEY`.

`<plugin dir>` is where Claude Code installed the plugin (run `/plugin` to see it).

## Config keys

| Key | What it does |
|---|---|
| `workspace_root` | Folder for `work/KEY` worktrees, `plans/KEY.md`, and `tickets/KEY.json` |
| `repos_root` | Folder with your git clones |
| `integration_branch` | Branch the first worktree starts from (default `develop`) |
| `pr_targets` | Per repo (or `_default`): branches that get a draft PR |
| `protected_branches` | Branches Claude must never push to |
| `commit_subject` / `commit_trailer` | Commit message format; `{KEY}` is replaced |
| `issue_tracker` | Which tracker tool to read and comment on (or `none`) |
| `start_command` | Optional command run at start (for example one that sets the ticket In Progress) |
| `standards_file` | Path to your `STANDARDS.md` |
| `impact_tool` | Optional tool to call before changing an API, table or cross-repo flow |
| `ste_checker` | Optional command that lints plans for simple English |
| `writer_model` / `verifier_model` | Agent models (default `sonnet` / `opus`) |

## Works better with (optional)

The skill uses these when they are installed, and falls back to plain agents when not:

- [dhanesh/agent-skills](https://github.com/dhanesh/agent-skills): `spec-first-planning`, `ai-migration-operating-model`,
  `bug-autopsy`, `test-safety-net`, `feynman-walkthrough`, `clean-code`, `mockstar-mock`.
- [google/elephant-goldfish-model](https://github.com/google/elephant-goldfish-model): the EGM reviewer agents for the plan review.
- A PR review skill (for example ReviewIQ) for `reviewiq-pr` / `reviewiq-test`.
- An issue-tracker plugin (for example the Atlassian plugin for Jira) and the `gh` CLI for PRs.

## License

MIT
