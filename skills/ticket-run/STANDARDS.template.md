# Development standards — given to every planner, reviewer, writer, verifier and tester agent

Copy this file to `~/.claude/ticket-run/STANDARDS.md` (or the path in `standards_file` in your config) and
fill in Part 1. Part 2 is generic; keep it, change it, or add to it.

If a rule here and a repo's own `CLAUDE.md` disagree, the repo's `CLAUDE.md` wins for that repo.
If you are not sure a rule applies, ask; do not guess.

## Part 1 — Your team's standards (fill this in)

<!-- Replace each TODO. Delete sections you do not need. Link to your real standard documents where you can. -->

### Branches and environments
- TODO: which branch maps to which environment (for example `develop` = test, `staging` = staging, `main` = production).
- TODO: protected branches, and how changes reach them (PR only, release branches, hotfix flow).

### Build and release
- TODO: CI/CD rules (for example "build once, deploy the same image everywhere").

### Configuration and secrets
- TODO: where config lives, and where secrets live (never in git).

### Database changes
- TODO: migration rules (naming, backward compatibility, review, backups before production).

### Code conventions
- TODO: language style guides, error handling, logging, package layout, naming.

### Data access
- TODO: which data agents may read (for example a read-only replica, through a credentials file outside the repo),
  and what they must never touch.

### Tools to call before risky changes
- TODO: for example an impact-analysis tool before changing an API contract or table.

## Part 2 — Basic rules (generic)

**Tests first (TDD).** For each change: write the failing test, run it and see it fail for the right reason,
write the smallest code that makes it pass, then refactor. Commit the test with or before the code, never
after. A fix is not done until a test fails without it.

**Parity first (ports).** A port copies the old behaviour exactly, bugs included, and lists each copied bug.
Improvements become separate tickets.

**Scope.** Do only what the plan says. Note anything else as a follow-up; do not fix it.

**Git.** Ticket key in the commit subject. Never switch branches in a shared checkout; use a worktree.
Never push to protected branches, never merge, never deploy. Draft PRs only.

**Production and data.** Never send traffic to production unless a human approved that exact check.
Never write a credential, token, password or personal data into code, tests, fixtures, logs, commits or PRs.
Mask personal data in fixtures.

**Code.** Match the repo's existing style and patterns; do not invent a new pattern when one exists.
Mock external services that cannot run locally; never call the real one from tests.

**Money, auth and sessions.** Any change to amounts, payment state, auth, tokens or ownership needs a test
for the wrong-owner case and the boundary values.

**Writing.** Plans, PR bodies and reports use ASD-STE100 simple English: short sentences (25 words or fewer),
active voice, one action per instruction, no Latin abbreviations.

**Evidence.** Every claim needs proof: a test run, a query result, a log line, a commit SHA. Give numbers
with their denominator ("18 of 18 cases"). Write "unknown" rather than guess.
