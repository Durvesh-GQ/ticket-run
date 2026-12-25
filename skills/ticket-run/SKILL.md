---
name: ticket-run
description: >-
  Run one development end to end in its own session: one or more Jira tickets that the user picked through
  /ops-intake and grouped as DEV-N, built as one change. Make worktrees, explain the
  affected code and STOP so the user can understand it, then plan with the skill that fits the ticket type,
  wait for the user to approve the plan, run a Sonnet writer and an Opus verifier in a loop until Opus
  approves, test and verify, open draft PRs and review them. Writes every step to the state folder.
  Use when a session starts with "/ticket-run DEV-N" (or "/ticket-run PROJ-123" for a single ticket),
  usually launched by /dev-start. Not for work that has no state file.
argument-hint: <DEV-N>
---

# /ticket-run

You run ONE development: `$ARGUMENTS`, for example `DEV-3`. A development is one or more Jira tickets
that the user picked through `/ops-intake` and grouped in `/dev-start` (`sprint.py dev-new`). You
build them as ONE change: one workspace, one explainer, one spec and plan, one write and verify loop,
one local stack, one set of PRs per repo and target, one test-environment run.

- **KEY** = the development id (`DEV-3`). Use it for every `sprint.py` command, the workspace
  `$SPRINT/work/KEY`, Docker project names and the plan file. `sprint.py` copies the status,
  PRs and links to each member ticket.
- **KEYS** = its Jira tickets (`tickets` in `show KEY`). Use them for Jira reads, transitions and
  comments, ticket reviews, branch names, commit subjects and PR titles.
- A session started with a ticket key (`/ticket-run PROJ-123`): KEY and KEYS are that one key.

The main session watches your progress only through the storage, so write every state change with the
tool below. Never skip a state.

This skill runs other agent-skills in order. The two human stops (Step 2 and Step 3) always hold.

```
Preflight → Start → Ticket explainer + review (‖ ASK once, only if changes) → Understand ‖ STOP → Plan (by type) ‖ STOP → Write ⇄ Verify → Test → Local Docker stack (dbmap schema) → Draft PRs → Test-env deploy loop ‖ ASK deploy synced → Test-env test → Clean up (close-ready) → PR review
```

## Paths and config

All paths come from the config `~/.config/ticket-run/config.json` (or `$TICKET_RUN_CONFIG`). The
template is `config.example.json` in this folder. If the config is missing, tell the user to copy the
template and fill it in, and stop.

- `SPRINT` = `state_home` (default `~/.ticket-run`): the state folder. Each development has
  `$SPRINT/work/KEY/state.json` (written only through `sprint.py`) and its workspace in the same folder.
- `BIN` = the `bin/` folder of this plugin (or `$SPRINT/bin` if you copied the tools there).
- `TR` = this skill's folder. `KB` = `knowledge_dir` (default `~/.claude/ticket-run`).
- `REPOS` = `repos_root` (default `~/Projects`): your git clones.
- `AS` = `agent_skills_root`: your clone of github.com/dhanesh/agent-skills.
- Databases: `db.prod` and `db.test` in the config say how each is reached (`kind`: a SQL client
  command, `mcp` such as Metabase, or `none`). Run a read with `python3 $TR/db_query.py prod "<SELECT>"`;
  for `mcp` it names the MCP tool to call. `db.schema` (dbmap, live, migrations, none) and
  `db.local_image` drive Step 5b. A database of kind `none` means: skip that check and say so.
- The integration branch (`integration_branch`, default `develop`) is called `develop` below.

## Storage tool

```
S=$BIN/sprint.py
python3 $S show KEY                      # read the ticket file
python3 $S set KEY status=STATE --note "text"
python3 $S set KEY field=value           # JSON values allowed: worktrees='["..."]'
python3 $S note KEY "text"               # add a log line
python3 $S heartbeat KEY                 # run at least once per step and once per loop round
python3 $S pr KEY REPO BRANCH URL --state draft
python3 $S targets REPO                  # branches this repo needs PRs for (pr_targets in the config)
```

Write ONLY your own development file and its member ticket files. Never edit another
development or a ticket outside KEYS.

## Knowledge base — read it at every step

Three files in `$KB` steer every step. Each starts as a template in `$TR` (`ENVIRONMENT.template.md`,
`STANDARDS.template.md`, `DECISIONS.template.md`): the user copies each one to `$KB` under the real
name (`ENVIRONMENT.md`, `STANDARDS.md`, `DECISIONS.md`) and fills it in. If a real file is missing,
the preflight fails: tell the user to copy and fill in the template.
- `ENVIRONMENT.md`: facts K1, K2, ... (branches, DB access, logs, CI/CD, hosts, Jira).
- `STANDARDS.md`: how code is planned, written, tested and reviewed, with the user decisions (S ids).
- `DECISIONS.md`: what you decide alone (T) and when you pause and ask the user (A).

Load only what a step needs:
- `ENVIRONMENT.md`: at the start of each step, print only that step's facts from the table below with
  `python3 $TR/kfacts.py <ids>` (for example `kfacts.py K1-K6`). Read another fact by id when you need
  it. Read the whole file only to add a fact.
- `DECISIONS.md`: read in full once at Step 1 (it decides every pause).
- `STANDARDS.md`: read in full at Step 3 and give it to the Step 4 writer and verifier and the Step 5
  testers. Other steps do not need it.
Read them again after a resume or a compaction, or when a file changed (`ls -l`; other sessions can
write them). Before any pause, check `DECISIONS.md`: a T class is decided alone, an A class is asked,
batched into one message. Give an agent only the facts of the step it works in, by the same command.
Cite the id when it drives a decision (for example "PR targets per K2", "took the recommended option
per T3").

The facts each step leans on most (ids from the template; your file can add more):

| Step | Facts |
|---|---|
| 0 Prerequisite check | K1, K7, K11, K12, K15, K23 |
| 1 Start, worktrees | K1–K6 |
| 1b Ticket review | K7–K13, K18–K22 |
| 2 Understand | K6–K13, K18–K20 |
| 3 Discover and plan | K1, K2, K7, K10, K18, K24, K26 |
| 4 Write and verify | K4, K5, K10, K24, K26 |
| 5 / 5b Test, local Docker stack | K7–K17, K19, K20, K24 |
| 6 PRs and PR review | K1–K5, K16, K21, K22, K25 |
| 7 Test-env deploy loop and test | K1, K7, K9, K11, K12, K14–K17, K19, K22, K25 |
| 8 Clean up | K6, K25 |

If a session learns a new environment fact (not a code fact: those go to `docs/knowledge/`), add it
to `ENVIRONMENT.md` as its file says, and tell the user.

## Resume first

Run `python3 $S show KEY`. If `status` is past `understanding`, continue from that step. Do not repeat a
finished step. Every step must be safe to run again: check what already exists before you create it.
A ticket in `ticket_ready`, `understand_ready` or `plan_ready` waits for the user: show what they must do, then stop.

## Record every decision the user makes

When the user decides something that holds beyond this one ticket, write it into the workflow files
in the same turn, before you go on. Do not wait for the end of the ticket.

| The decision is about | Write it to |
|---|---|
| a fact of the environment: branches, deploys, access, hosts, logs, tools, Jira | `$KB/ENVIRONMENT.md`, next free K id |
| how code is planned, written, tested or reviewed | `$KB/STANDARDS.md`, section "User decisions", next free S id |
| whether to decide alone or ask the user ("you decide", "ask me before...") | `$KB/DECISIONS.md`, as that file says |
| how the workflow runs: steps, stops, which skill runs when, states | the skill itself: `ticket-run/SKILL.md`, `ticket-review/SKILL.md` or `dev-start/SKILL.md` |
| only this ticket | the plan or the ticket file (`note KEY`), not the shared files |

- Each entry: the rule in one or two short sentences, the date, and the source ("user, KEY").
- A decision that changes an old entry: mark the old one `(OUTDATED <date>: see <new id>)` and add
  the new one. Never delete an entry.
- A skill change: edit only the lines that the decision changes, keep the rest.
- If you are not sure the decision holds beyond this ticket, ask the user in the same message as your
  next question. Do not ask a separate question for it.
- Several sessions can run at once. Re-read the file just before you write, and change it with a
  small exact edit, never by writing the whole file.
- Tell the user in one line what you wrote and where: "Recorded: K27 in ENVIRONMENT.md".
- Run `note KEY "recorded <id> in <file>"` so the main session sees it.

## Hard rules

- Your first action is the prerequisite check (Step 0). The tickets come from the development file.
- Never `cd` out of the workspace `$SPRINT/work/KEY`. Use absolute paths, `git -C`, or a
  subshell `( cd X && ... )`.
- **Code reads go through the code graph only** (code-review-graph MCP). Before each step that reads
  code, and after every commit or pull, update the graph:
  `build_or_update_graph_tool(repo_root=<worktree>)`. Just before each update, sync the worktree:
  `python3 $TR/sync_worktree.py <worktree> --base origin/<its target branch>`. It fast-forwards, or
  rebases local commits that are not pushed yet. It never rebases a pushed branch. Exit 0 with
  "REBASED": run the tests again before you go on. Exit 3 (pushed or uncommitted changes): `note KEY`
  the line and go on. Exit 2 (conflict, rebase aborted): `note KEY` it, tell the user, and go on on
  the old base. Then find and read code with the graph tools:
  `get_minimal_context_tool` first, then `semantic_search_nodes_tool` (`include_source=True`),
  `query_graph_tool` (callers, callees, imports, tests), `get_impact_radius_tool`, `get_review_context_tool`,
  `detect_changes_tool`. Always pass `repo_root` as the worktree's absolute path. No grep, glob, `cat`
  or whole-file `Read` to explore code, and no Explore agent. The one exception: `Read` with `offset` and
  `limit` on the exact lines you are about to edit (the Edit tool needs it). Give this rule to every
  agent you start. Docs, config, SQL dumps and logs are not code: read them as usual.
- Stay inside the ticket scope. Write adjacent problems to `followups`. Do not fix them.
- Never merge a PR, never mark a PR ready, never approve a PR, never push to a protected branch
  (`protected_branches` in the config), never force-push, never deploy, never run BFG or rewrite
  history. The user does these.
- Commit subject: the key of each ticket the commit serves, then the summary: `[PROJ-123] Add the route`,
  or `[PROJ-123][PROJ-124] Share the proxy check` when one commit serves two. Jira links a commit by the
  keys on its first line. Never use the DEV id there: Jira does not know it. End each commit message with
  the `Co-Authored-By:` trailer your Claude Code setup uses.
- Write explainers, plans, PR bodies and Jira comments in ASD-STE100 simple English: short sentences,
  one idea each.
- **Write every Artifact and every question for a human, not for an agent.**
  The user does not remember internal ids and cannot decode them.
  - Never lead with an id: no `R1`, `Q2`, `K23`, `T3`, `A5`, `S4`, `DEV-N` or a test class name as the
    thing the reader must understand. Say what it means in plain words first. An id may follow in small
    grey text, only so agents can trace it.
  - Explain with a concrete example: real names and real numbers ("Admission fee 15,000, 7,000 paid
    first, auto debit takes 8,000: should show paid 15,000"), not a formula or a rule alone.
  - Name 3 to 5 examples once, in the Step 1b ticket explainer (or the Step 2 explainer for a small bug),
    for example "Part-paid admission". Every later Artifact and question reuses the same names and
    numbers.
  - Group content by what the user or customer sees, not by requirement number or file.
  - A question says what is decided, the options in plain words with their effect on the example, and
    the recommended one. Never "Q1 (a)" alone.
- Two stops are mandatory, even when the user said to run unattended: after Understand (Step 2) and at
  the plan (Step 3). A small bug has one stop: Step 2 and Step 3 stop together at the plan, with the
  explainer. Unattended starts only after the plan approval. The ticket review (Step 1b) runs
  unattended: it first explains the tickets (today + ask) in one Artifact, adds the issues it finds to
  that Artifact, and asks once, only when it proposes changes to the Jira ticket.
- **Compact at every human stop.** You cannot run `/compact` yourself. At each stop (Step 2, Step 3,
  `waiting_external`, a FAIL in Step 0), first save the state with `set`/`note`, then end your message
  with one line: "State saved: run `/compact` now, then reply." After a compaction, read `show KEY`, the
  three knowledge files and the current step file again.
- Production data: read-only access only, SELECT only, through `db.prod` (`db_query.py` refuses writes) (K7).
- If you need a human decision, set `status=waiting_external` with the question in `--note`, tell the
  user in this window, and stop. The main session reports it.

## One page for the whole development

Everything the user reads for a development is in ONE Artifact. Step 1b creates it with every tab
(Tickets, Code, Plan, Is the code right?); Steps 2, 3 and 6 (after the AI review) fill their tab and publish the same page
again. Read `PAGE.md` at the first step that writes to it, and after a compaction.

## Steps — read one file per step

**Small bug**: every ticket in KEYS is a Bug, there are at most 2 tickets, and the change is in one
repo. Step 1 decides it and saves `set KEY size=small_bug`. A small bug skips Step 1b and Step 5b (do
not read their files), stops once (Step 2 and 3 together), and has at most 2 write and verify rounds.
Step 5b still runs if the plan changes a table, a migration, an API contract or a cross-repo flow.

Each step lives in its own file in `$TR/steps/`. Read ONLY the file of the step you are about to run,
and read it again after a resume or a compaction. Do not read the other step files.

| Step | What | Status | File |
|---|---|---|---|
| 0 | Prerequisite check | understanding | `steps/00-prerequisite-check.md` |
| 1 | Start | understanding | `steps/01-start.md` |
| 1b | Explain the tickets (today + ask), then review them (skip for a small bug) | understanding → ticket_ready only if it asks | `steps/01b-review-the-tickets.md` |
| 2 | Understand, then STOP | understand_ready | `steps/02-understand-then-stop.md` |
| 3 | Discover by type, spec, plan, then STOP | planning → plan_ready | `steps/03-discover-by-type-spec-plan-then-stop.md` |
| 4 | Write and verify loop | coding ⇄ verifying | `steps/04-write-and-verify-loop.md` |
| 5 | Test and verify | testing | `steps/05-test-and-verify.md` |
| 5b | Local stack test on Docker (skip for a small bug) | testing; required before Step 6 | `steps/05b-local-stack-test-on-docker.md` |
| 6 | Fan out, draft PRs, PR review | pr_draft | `steps/06-fan-out-draft-prs-review.md` |
| 7 | Test-env deploy loop, then test | pr_draft → merged → uat_deploying → argo_sync → uat_testing → uat_verified | `steps/07-test-env-deploy-loop-then-test.md` |
| 8 | Clean up, make the session close-ready | status stays `uat_verified` | `steps/08-clean-up-make-the-session-close-ready.md` |
