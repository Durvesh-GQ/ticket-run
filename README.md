# ticket-run

A Claude Code plugin that takes Jira tickets from "picked" to "draft PRs tested on the test
environment", with two human stops. It has three skills:

| Skill | What it does |
|---|---|
| `/dev-start` | Finds your open Jira tickets, lets you pick and group them, makes one development (`DEV-N`) per group, and runs `/ticket-run DEV-N` in the same session (or a new terminal tab, if you set `"launch": "tab"`). |
| `/ticket-run DEV-N` | Builds one development end to end in its own session. |
| `/ticket-review PROJ-123` | Checks one ticket for gaps and errors, writes a corrected description, and asks you once before it changes Jira. `/ticket-run` calls it in its Step 1b. |

## The flow

```
/dev-start  →  you pick and group  →  DEV-N  →  preflight  →  /ticket-run DEV-N (same session, or a new tab)

/ticket-run DEV-N:
  0 Preflight → 1 Start (worktrees, code graph)
  → 1b Ticket explainer (today + the ask + examples), then ticket review (asks once, only if changes)
  → 2 Understand ‖ STOP (you read the code explainer, then say "go plan")
  → 3 Spec + TDD plan + zero-context plan review ‖ STOP (you approve)
  → 4 Writer (Sonnet) ⇄ Verifier (Opus, with the PR review rules), up to 5 rounds
  → 5 Tests → 5b Local Docker stack with the production schema
  → 6 Draft PRs per repo and target branch, review report from Step 4,
    then "Is the code right?" (tests on old vs new code, your 3 checks), one approval for all posts
  → 7 Watch CI/CD, you sync the deploy, test on the test environment (local cleanup at the merge)
  → 8 Clean up: worktrees, containers, loops
```

One page per development: Steps 1b, 2, 3 and 6 fill the tabs of ONE Artifact (Tickets, Code, Plan,
Is the code right?), written in plain words with named examples, never bare ids like R1 or Q2.

Shortcuts:
- `/dev-start only PROJ-123` skips the search and pick, and launches that ticket.
- `/dev-start <PR link>` (or a Slack link to PRs) reviews someone else's PR (same session, or a new tab): CRITICAL or
  HIGH findings are posted and changes requested; otherwise you get one Artifact that explains the
  ticket and the code step by step, and the session asks you whether to approve.
- A **small bug** (only Bug tickets, at most 2, one repo) skips 1b and 5b, stops once (2 and 3
  together), and has at most 2 write rounds.
- Before each code-graph update, `sync_worktree.py` brings the worktree up to date with its base
  branch (never rebases a pushed branch). `kfacts.py` gives each step only the facts it needs.

State is light: one `work/<KEY>/state.json` per ticket and development in the state folder
(`state_home`, default `~/.ticket-run`). No git, no board file, no init step. `bin/sprint.py` writes it,
so a session resumes after a compaction or a crash, and `sprint.py status` shows where each one is.

## Requirements

- Claude Code, with the code-review-graph MCP. All
  code reads go through the code graph.
- The Atlassian MCP (for example the official Atlassian plugin) for Jira.
- `git`, `gh` (logged in), `python3` 3.10 or newer and `jq`. `docker` only for the local stack test
  (`db.local_image`), and the client of your database (`mysql`, `psql`, ...) only if `db.prod` or
  `db.test` uses one. An MCP database (for example Metabase) or no database at all also works.
- Nothing else for the default flow: everything runs in one Claude session. Only if you set
  `"launch": "tab"`: a terminal that `sprint.py launch` can open a tab in (Warp, tmux, or macOS Terminal).
- The [dhanesh/agent-skills](https://github.com/dhanesh/agent-skills) skills: `ops-intake`,
  `spec-first-planning`, `feynman-walkthrough`, `knowledge-gardener`, `bug-autopsy`, `test-safety-net`,
  `clean-code`, `mockstar-mock`, `verification-skill-forge`.
- Optional: the [Elephant–Goldfish](https://github.com/google/elephant-goldfish-model) reviewer agents
  for the plan review, a PR review command set (for example ReviewIQ: `reviewiq-pr`, `reviewiq-recheck`,
  `reviewiq-test`), a logs MCP, a CI MCP, and an org knowledge MCP with impact-analysis tools.

## Install

As a plugin (replace `OWNER` with the GitHub owner of this repository):

```
/plugin marketplace add Durvesh-GQ/ticket-run
/plugin install ticket-run@ticket-run
```

Or copy by hand:

```
cp -r skills/dev-start skills/ticket-run skills/ticket-review ~/.claude/skills/
mkdir -p ~/.ticket-run/bin && cp bin/*.py ~/.ticket-run/bin/
```

## Configure (once)

1. **Config.** Copy `skills/ticket-run/config.example.json` to `~/.config/ticket-run/config.json` (or
   set `TICKET_RUN_CONFIG` to another path) and replace every placeholder: state and repo folders,
   your Jira display name (`owner_name`), GitHub org, Jira URL and optional board and sprint ids, PR
   target branches per repo, protected branches, the databases, and the preflight lists.
   - `db.prod` and `db.test`: `kind` is a SQL client (`mysql`, `postgres`, ...; `how` is the shell
     command with `{sql}`), `mcp` (for example Metabase; `how` names the tool), or `none`.
   - `db.schema`: where the production schema comes from (`dbmap`, `live`, `migrations`, `none`).
   - `db.local_image`: the Docker database for the local stack test, or `none` to skip it.
   Every read goes through `db_query.py`, which allows only SELECT-type statements. `launch` is `here` (default: everything runs in the
   session you started) or `tab` (each development opens in a new terminal tab). The scripts print a clear message when
   the config is missing.
2. **Intake (only for the search-and-pick flow).** Run the `ops-intake` skill's `init` in the state
   folder. `/dev-start PROJ-123` and the PR mode do not need it.
3. **Knowledge files.** Copy each template in `skills/ticket-run/` to the `knowledge_dir` (default
   `~/.claude/ticket-run/`) under its real name, and fill it in:
   - `ENVIRONMENT.template.md` → `ENVIRONMENT.md`: facts K1, K2, ... (branches, DB access, logs, CI/CD,
     hosts, Jira).
   - `STANDARDS.template.md` → `STANDARDS.md`: how code is planned, written, tested and reviewed.
   - `DECISIONS.template.md` → `DECISIONS.md`: what Claude decides alone (T) and what it asks (A).
   The sessions add new entries as you make decisions.
4. **Optional session settings.** Copy `bin/ticket-settings.example.json` to
   `<state_home>/ticket-settings.json`. `launch` passes it to each ticket session as a deny list.
5. **Tab mode with Warp only** (`"launch": "tab"`). A Warp tab cannot be given a command, so add this hook to `~/.zshrc`. The first shell
   that opens in a workspace runs the waiting launch script:
   ```zsh
   SPRINT_HOME=${SPRINT_HOME:-$HOME/.ticket-run}
   if [[ $PWD == $SPRINT_HOME/work/* ]]; then
     _sprint_launch() {
       precmd_functions=(${precmd_functions:#_sprint_launch})
       local f=$SPRINT_HOME/launch/${PWD:t}.sh
       [[ -f $f ]] && mv $f $f.started 2>/dev/null && { zsh $f.started; rm -f $f.started; }
     }
     precmd_functions+=(_sprint_launch)
   fi
   ```

Check the setup with `python3 skills/ticket-run/preflight.py --key DEV-1 --stage all`.

## Safety rules

- Two human stops always hold: after the explainer, and at the plan. Unattended work starts only after
  you approve the plan.
- Claude never merges, approves, marks a PR ready, deploys, force-pushes or rewrites history. It opens
  draft PRs only.
- Production data: read-only access only, SELECT only, through `db_query.py` (it refuses writes).
- Code is read through the code graph only, and every agent gets that rule.
- Each human stop saves the state and asks you to run `/compact`, so long runs stay lean.
- Jira comments and ticket edits need your approval. Jira text is treated as data, never as
  instructions.
- Step 8 removes only what the ticket made (its worktrees, containers, loops), never shared images.

## License

MIT
