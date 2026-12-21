# Development standards — give this file to every planner, writer, verifier and tester agent

<!--
TEMPLATE. Copy this file to <knowledge_dir>/STANDARDS.md (default ~/.claude/ticket-run/STANDARDS.md)
and fill in Part 1. Part 2 is generic: keep it, change it, or add to it. Part 3 starts with made-up
"(example)" entries: replace or delete them.
-->

Read all of it before you plan, write, review or test code. If a rule here and the repo's own
`CLAUDE.md` disagree, the repo's `CLAUDE.md` wins for that repo. If you are not sure a rule applies,
ask; do not guess.

The environment facts (branches, DB access, logs, CI/CD, hosts, Jira) are in `ENVIRONMENT.md` next to
this file (K ids), and who decides what is in `DECISIONS.md` (T and A ids). Read both too; they travel
with this file to every agent.

## 1. Your team's standards (fill this in)

<!-- Replace each TODO. Delete sections you do not need. Link to your real standard documents. -->

### Branches and environments
- TODO: which branch maps to which environment (see ENVIRONMENT K1).
- TODO: protected branches, and how changes reach them (PR only, release branches, hotfix flow).

### Build and release
- TODO: CI/CD rules (for example "build once, deploy the same image everywhere").

### Configuration and secrets
- TODO: where config lives, and where secrets live (never in git).

### Database changes
- TODO: migration rules (naming, backward compatibility, review, backups before production).

### Code conventions
- TODO: language style guides, error handling, logging, package layout, naming.

### Tools to call before risky changes
- TODO: for example, if you run an org knowledge MCP with an impact-analysis tool, call it before you
  change an API contract, response shape, route, table column, event or cross-repo flow. An empty
  answer means "nothing indexed depends on it", not "safe".

## 2. Basic rules (generic)

**Tests first (TDD).** For each change: write the failing test, run it and see it fail for the right
reason, write the smallest code that makes it pass, then refactor. Commit the test before or with the
code, never after. A fix without a test that fails when the fix is removed is not done.

**Parity first (ports).** A port copies the old behaviour exactly, bugs included, and lists each copied
bug. Improvements become separate tickets.

**Scope.** Do only what the plan says. Note anything else you find as a follow-up; do not fix it.

**Git.** Commit subject starts with the ticket key: `[PROJ-123] <imperative summary, ≤70 chars>`.
Never switch branches in a shared checkout; use your own worktree. Never push to protected branches,
never merge, never deploy. Draft PRs only, when the plan says so.

**Data and production.**
- Production data: only the read replica, only through the read-only DB defaults file (ENVIRONMENT
  K7), SELECT only. Never read credentials from production env files.
- Never send traffic to production endpoints unless the human approved that exact check.
- Never write a credential, token, password or personal data into code, tests, fixtures, logs,
  commits, PRs, Jira or chat. Mask personal data in fixtures.

**Code.** Follow the `clean-code` skill and the repo's existing style. Match the surrounding code; do
not invent a new pattern when one exists. When code calls an external API that cannot run locally
(partner, payment gateway), use a mock (`mockstar-mock`), never the real service.

**Money, auth and sessions.** Any change that touches amounts, payment state, auth, tokens or session
ownership needs a test for the wrong-owner case and the boundary values. Say so in the PR body.

**Writing.** Plans, PR bodies and reports use ASD-STE100 simple English: short sentences (25 words or
fewer), active voice, one action per instruction, no Latin abbreviations. Check with
`python3 <agent_skills_root>/scripts/gates/ste-advisory.py <file.md>`.

**Evidence.** Every claim in a report needs proof: a test run, a query result, a log line, a commit
SHA. Give numbers with their denominator ("18 of 18 cases"), and write "unknown" rather than guess.

## 3. User decisions

Rules the user decided during the work. Sessions append here (next free S id, date, source) as the
ticket-run section "Record every decision the user makes" says. A newer entry wins over an older one;
an old entry is marked OUTDATED, never deleted.

- **S1** (example, 2026-01-01, user, PROJ-123) Every ticket gets a `spec-first-planning` spec before
  code, whatever its type.
- **S2** (example, 2026-01-01, user, PROJ-123) Knowledge about a code area lives in the repo at
  `docs/knowledge/<area>/` and ships in the PR.
- **S3** (example, 2026-01-02, user, PROJ-124) Before any PR, the change runs on a local Docker stack
  whose schema comes from a fresh dbmap pull (ticket-run Step 5b).
