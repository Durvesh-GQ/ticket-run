---
name: ticket-run
description: >-
  Run one ticket end to end in its own Claude Code session: start the ticket, make git worktrees, explain
  the affected code and STOP so the user can understand it, plan test-first (TDD) with the skill that fits
  the ticket type, have zero-context agents review the plan (Elephant-Goldfish), wait for the user to
  approve the plan, run a writer and a fresh verifier in a loop until the verifier approves, test, open
  draft PRs and review them. Every agent gets the team's STANDARDS.md. Writes each state to a small local
  tracker. Use when a session starts with "/ticket-run KEY".
argument-hint: <TICKET-KEY>
---

# /ticket-run

You run ONE ticket: `$ARGUMENTS` (below: `KEY`).

```
Start → Understand ‖ STOP → Plan (TDD) → Plan review → ‖ STOP (approve) → Write ⇄ Verify → Test → Draft PRs → Review
```

## Setup (read first)

- **Config:** `~/.claude/ticket-run/config.json` (copy `config.example.json` from this skill's folder and
  fill it in). Below, `cfg.X` means the value `X` in that file. If the file is missing, stop and tell the
  user to create it.
- **Standards:** `cfg.standards_file` (default `~/.claude/ticket-run/STANDARDS.md`, made from
  `STANDARDS.template.md`). Every planner, reviewer, writer, verifier and tester agent gets its full text.
  If it is missing, use the template's generic rules and tell the user once.
- **Tracker:** `T="python3 <this skill's plugin>/bin/ticket.py"` (the README shows the path). It keeps one
  JSON file per ticket in `cfg.workspace_root/tickets/`.

```
$T show KEY                         # read the ticket state
$T set KEY status=STATE --note "x"  # record a state change (JSON values allowed: repos='["a","b"]')
$T note KEY "text"                  # add a log line
$T pr KEY REPO BRANCH URL --state draft
$T targets REPO                     # branches this repo needs PRs for (from cfg.pr_targets)
```

States, in order: `understanding → understand_ready → planning → plan_ready → approved → coding ⇄ verifying
→ testing → pr_draft`. Plus `blocked` and `waiting_external`. Never skip a state.

## Resume first

Run `$T show KEY`. If the ticket exists and `status` is past `understanding`, continue from that step. Do not
repeat a finished step. Every step must be safe to run again: check what exists before you create it.
A ticket in `understand_ready` or `plan_ready` waits for the user: show what they must do, then stop.

## Hard rules

- Work in the ticket workspace `cfg.workspace_root/work/KEY`. Never switch branches in a checkout under
  `cfg.repos_root`; use worktrees. Use absolute paths or `git -C`.
- Stay inside the ticket scope. Write adjacent problems to `followups`. Do not fix them.
- Never merge a PR, mark it ready, or approve it. Never push to a protected branch (`cfg.protected_branches`),
  never force-push, never deploy, never rewrite history. The user does these.
- Commit subject: `cfg.commit_subject` with `{KEY}` replaced (default `[{KEY}] <imperative summary>`).
  If `cfg.commit_trailer` is set, end each commit message with it.
- Write explainers, plans, PR bodies and ticket comments in ASD-STE100 simple English: short sentences,
  active voice, one idea each.
- Two stops are mandatory, even when the user asks for unattended work: after Understand (Step 2) and at the
  plan (Step 3). Unattended work starts only after the plan approval.
- If you need a human decision, `set KEY status=waiting_external --note "<question>"`, tell the user, stop.
- Follow every rule in the standards file. Where it and a repo's own `CLAUDE.md` disagree, the repo wins.

## Step 1 — Start (status: understanding)

1. `$T set KEY status=understanding`. If `cfg.start_command` is set (for example a command that marks the
   ticket In Progress in your tracker), run it with `KEY`.
2. Read the ticket from the issue tracker if you have a tool for it (`cfg.issue_tracker`), plus `$T show KEY`.
   If `repos` is empty, find the right repos under `cfg.repos_root` and save them: `$T set KEY repos='[...]'`.
3. For each repo, make the worktree on the integration branch (`cfg.integration_branch`, default `develop`),
   unless it exists:
   ```
   git -C REPOS_ROOT/REPO fetch origin
   git -C REPOS_ROOT/REPO worktree add WORKSPACE/work/KEY/REPO-BASE -b feature/KEY-SLUG-BASE origin/BASE
   ```
   SLUG = 2–4 lowercase words from the title. Save the paths: `$T set KEY worktrees='[...]'`.
4. Read each repo's `CLAUDE.md`.

## Step 2 — Understand, then STOP (status: understand_ready)

1. If the change touches an API contract, response shape, route, table column or cross-repo flow, and
   `cfg.impact_tool` names a tool, call it. Save a 2–4 line summary: `$T set KEY impact="..."`.
2. Explain the code the ticket touches (only that area) with the `feynman-walkthrough` skill if you have it,
   else in plain words: what it does today, the data flow, the tables, the callers in other repos, and where
   the change lands. Publish it as an Artifact if you can, and save `$T set KEY explainer=<URL or path>`.
3. Decide and save the type: `$T set KEY type=feature|port|bug`, and `has_tests=true|false` for the touched code.
4. `$T set KEY status=understand_ready`. Tell the user: "Explainer ready: <link>. Ask me anything. Say
   **go plan** when you understand it." Write no plan and no code before the user says go.
5. When the user says go: `$T set KEY status=planning --by user`.

## Step 3 — Plan test-first, review it, then STOP (status: planning → plan_ready)

1. Read the standards file. Build the plan with the skill that fits `type`, when you have it:
   - `feature` → `spec-first-planning`. Every task names the check that proves it.
   - `port` (one stack to another) → `ai-migration-operating-model`. Parity first: copy behaviour exactly.
   - `bug` → `bug-autopsy` for the root cause. The plan fixes the cause, not only the symptom.
   - `has_tests=false` → first task from `test-safety-net`: characterization tests before any change.
   **Every plan is TDD.** Each step is: name the failing test (what it asserts, why it fails today) → the
   smallest change that makes it pass. No code step without its test. Bug plans start with a test that
   reproduces the bug.
2. Write the plan to `WORKSPACE/plans/KEY.md` in ASD-STE100 simple English, with these sections:
   Goal · Affected APIs (per repo) · Steps (each: failing test → change → passing) · Tests · Verify (how the
   running app proves it) · Risks · Out of scope · Decisions needed (only real human decisions).
   If `cfg.ste_checker` is set, run it on the plan, fix the hints (always the Latin ones; long sentences and
   passive voice unless the meaning needs them), run it again, and note the final counts in the plan.
3. **Plan review (Elephant–Goldfish).** You are the Elephant: you hold the context. The Goldfish are fresh
   agents with NO context: give each ONLY the plan file and the standards text, never your notes. Run in
   parallel (the EGM plugin's agents if installed, else general agents with these roles):
   - comprehension — can a newcomer follow every step from the plan alone?
   - design — is it sound; what is missing or risky?
   - zoom-out — is it the simplest plan for the goal, with nothing out of scope?
   Fix the plan for each real finding and log finding → action in `WORKSPACE/plans/KEY.review.md`. Then run an
   implementation-readiness check on the fixed plan; it must answer GO. On NO-GO fix and rerun, at most 2
   times; then list the open points under "Decisions needed". The reviewed plan is the brief every later
   writer, verifier and tester gets.
4. `$T set KEY plan=WORKSPACE/plans/KEY.md status=plan_ready`.
5. Show the plan (plan mode if available) and say: "Plan ready. Approve here." Write no code before approval.
6. After approval: `$T set KEY status=approved --by user`. On changes: update the plan, review again if the
   change is large, and ask again.

## Step 4 — Write and verify loop (status: coding ⇄ verifying)

At most **5 rounds**. `$T set KEY rounds=N` each round.

1. `$T set KEY status=coding`. Start a writer agent (`cfg.writer_model`, default `sonnet`). Give it: the
   plan, the full standards text, the worktree paths, the hard rules, the last round's findings, and the repo
   conventions. It works **test first**: for each step it writes the failing test, runs it and records the
   failure, then writes the code and runs it green. It commits the test with or before the code, in each
   worktree. It must not push.
2. `$T set KEY status=verifying`. Start a **new** verifier agent (`cfg.verifier_model`, default `opus`). Give
   it: the plan, the full standards text, and `git -C WT diff origin/BASE...HEAD` plus
   `git -C WT log --stat origin/BASE..HEAD` per worktree. Not the writer's report. It checks: the plan is done,
   nothing outside scope, correct and safe (money, auth, ownership), every behaviour change has a test that
   fails without it, tests pass, standards and repo conventions kept. It answers only with JSON:
   `{"verdict":"APPROVE"|"CHANGES","findings":[{"repo","file","line","problem","fix"}]}`.
3. APPROVE → Step 5. CHANGES → the findings go to the next writer round.
4. After 5 rounds without APPROVE: `$T set KEY status=blocked --note "<open findings>"`, tell the user, stop.

## Step 5 — Test (status: testing)

1. `$T set KEY status=testing`. Run each repo's tests and linter (`reviewiq-test` if installed). Any testing
   agent you start gets the plan and the full standards text.
2. If the repo has a `verify-<app>` skill, run it. If not, start the app locally if you can, call each changed
   API once, and save request and response.
3. `$T set KEY test_evidence="<commands and results>"`. Say what could not run. Never claim a test you did
   not run.

## Step 6 — Draft PRs and review (status: pr_draft)

1. For each repo: `$T targets REPO`. For each target other than BASE, make a worktree from `origin/TARGET`,
   cherry-pick the commits, fix conflicts by hand, and run the tests again.
2. Push each feature branch. Open a **draft** PR (`gh pr create --draft --base TARGET`). The body is simple
   English: what, why, tests, risks.
3. `$T pr KEY REPO TARGET URL --state draft` for each PR.
4. Review each draft PR with `reviewiq-pr --full` if installed (else a fresh reviewer agent with the plan and
   standards). Fix real issues in one writer round, push, re-review; at most 2 times. Never approve.
5. If you have an issue-tracker tool, comment on KEY with the PR links, test evidence and review result.
6. `$T set KEY status=pr_draft`. Tell the user: "Draft PRs open and reviewed. Review and merge them yourself."
