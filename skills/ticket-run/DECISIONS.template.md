# Decisions — what to decide alone, and when to pause and ask the user

<!--
TEMPLATE. Copy this file to <knowledge_dir>/DECISIONS.md (default ~/.claude/ticket-run/DECISIONS.md)
and adjust it to how YOU want to work. The T and A entries below are a starting set; the skills cite
A1, A3 and A11, so keep those ids. Entries marked "(example)" are made up: replace or delete them.
-->

`/ticket-run` and `/ticket-review` read this file once at their start and after a resume or a
compaction (`/dev-start` needs only A11), and every agent they start gets its full text with
`STANDARDS.md` and `ENVIRONMENT.md`. `ENVIRONMENT.md` holds facts and `STANDARDS.md` holds rules.
This file says only **who decides**.

The hard rules in the skills always win: never merge, mark ready, approve, deploy or force-push.

## How to ask

- Put every open question into ONE message, with one `AskUserQuestion` call. Put your recommended
  option first and mark it "(Recommended)". Never ask questions one by one.
- Write each question and option in plain words with a concrete example, never as an id alone ("Q1",
  "R5", "K23"). See ticket-run SKILL.md "Write every Artifact ... for a human".
- Keep working on everything that does not depend on the answer.
- A "go ahead", "do recommended" or "yes to all" answer covers all the questions in that message. It
  does not cover the next message.

## Decide yourself — do not pause (T)

- **T1 Reading.** You may read files, code, git, PRs, logs, CI, Jira, docs, and run DB SELECTs on the
  read replica or test databases (K7). Do not ask for read permission.
- **T2 Local commands.** You may run commands that read, build, lint or test locally, and use local
  Docker stacks, worktrees and test data that this ticket made.
- **T3 Your recommended option.** When one option is clearly recommended, take it, write it in the plan
  or a note, and go on. Exception: the option belongs to the "Ask" list.
- **T4 Review findings in scope.** Fix verifier and PR-review findings that are inside the ticket scope
  without asking.
- **T5 Names.** Name branches (K4), config keys, tables, files and doc sections yourself.
- **T6 Technical approach inside the scope.** Library, pattern, error handling, test design. Follow
  the repo's existing pattern first.
- **T7 After the plan approval.** Go from step to step without asking: push feature branches, open
  DRAFT PRs, run the PR review on them, and push fixes to them.
- **T8 Clean-up of your own things.** Remove the worktrees, containers, files and loops that this
  ticket made (ticket-run Step 8).
- **T9** (example, 2026-01-01, user, PROJ-123) When the write-verify loop hits its round limit and only
  minor, in-scope findings remain, run one more round without asking.

## Pause and ask — always (A)

- **A1 Jira comments.** Ask before every comment (K22). Status transitions are fine without asking.
- **A2 Jira ticket fields.** Summary, description and links: all proposed changes in one ask
  (`/ticket-review`). Never create or close Jira issues alone.
- **A3 The workflow stops.** The Understand stop, the plan approval, and the deploy-sync confirm.
- **A4 Scope.** Do nothing outside the ticket. List adjacent problems as followups.
- **A5 Contracts.** A change to an API contract, response shape, event or flow that other repos or
  partners use.
- **A6 Money.** Amounts, fees, rounding, payment or settlement state.
- **A7 Environment config and shared data.** Deploy values, env vars, secrets, feature flags; writes to
  shared test data other than your own `KEY-uat-` rows; anything on production.
- **A8 Merge, ready, approve, deploy.** Only the user merges, marks a PR ready, approves, triggers CI,
  syncs a deploy, or releases (K25).
- **A9 Destructive or global changes.** Deleting what this ticket did not make, force-push, history
  rewrite, global git, Docker or Claude config, installs.
- **A10 Messages to people.** Chat, email, or PR comments addressed to a person.
- **A11 What to work on, and what goes together.** Which `/ops-intake` items to pick, how to group them
  into developments, and dismissing an item. Show the queue with your view; the user decides.
- **A12 New sessions and spend.** Launching ticket sessions, and any paid service or new external tool.
- **A13** (example, 2026-01-01, user, PROJ-124) Ask before you change any rate limit, even inside scope.

## Keep this file current

- When you paused for a decision and the user answers "you decide", "don't ask me for this" or "go
  ahead, always", add or widen a **T** entry for that class of decision.
- When the user corrects a decision you took alone ("why did you...", "ask me before..."), add or
  widen an **A** entry.
- Each entry: one or two short sentences, the date, the source (`user, KEY`) and, when you have it,
  the user's own words in quotes. Use the next free id. Never delete an entry: mark it
  `(OUTDATED <date>: see <id>)`.
- Re-read the file just before you write it, and change it with a small exact edit, never by writing
  the whole file: other sessions run at the same time. Then tell the user one line: "Recorded: T10 in
  DECISIONS.md", and run `note KEY "recorded <id> in DECISIONS.md"`.
