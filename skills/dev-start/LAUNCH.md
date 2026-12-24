# /dev-start — launch and resume reference

Read this file ONLY when you open a session tab (step 7 of SKILL.md) or the user asks to resume one.

## What the START part does NOT do

- show the board, find stale sessions, or record post-PR states (merged, released, done);
- write code, merge, deploy, or comment on Jira; PR reviews run only in PR mode (`REVIEW.md`), in their own tab;
- limit how many sessions run at the same time (there is no parallel limit).

## Commands

```
python3 $S launch DEV-N                 # default: make the workspace; this session runs /ticket-run DEV-N
python3 $S launch DEV-N --tab           # new terminal tab running /ticket-run DEV-N
python3 $S launch DEV-N --no-prompt     # opens Claude empty, when the user wants to give the prompt
python3 $S launch DEV-N --dry-run       # print the shell command only
python3 $S resume KEY                   # reopen a dead session (tab mode), or print the command (here mode)
```

## Launch facts

- A launched session (new tab) runs with `--dangerously-skip-permissions`. If
  `$SPRINT/ticket-settings.json` exists, `launch` passes it with `--settings`, so its deny list still
  blocks the dangerous commands (template: `bin/ticket-settings.example.json`).
- This /dev-start session does not load `ticket-settings.json`, so obey its deny list as rules: no
  force-push, no push to protected branches, no `gh pr merge`/`gh pr ready`, no `kubectl`/`helm`/cloud
  CLI, no history rewrite, no CI trigger, no dashboard or alert-rule writes. The ticket-run hard rules
  bind this session too.
- Sessions query production only through the read-only DB defaults file (`db` in the config), SELECT
  only.
- The tool clears the `CLAUDE*` variables and puts `--` before the prompt.
- Launch mode: the config key `launch` is `here` (default: no new tab, the current session goes on)
  or `tab`. `--here` and `--tab` override it for one call. Everything below about tabs applies to
  `tab` mode only.
- Terminal (tab mode): the config key `terminal` picks `warp`, `tmux` or `terminal`; `auto` tries them in that
  order. Warp opens the tab at `work/DEV-N`, and the sprint hook in `~/.zshrc` (see README) runs
  `launch/DEV-N.sh`. If `launch` says no Warp shell ran the script, check that hook.
- Tab names: `KEY · <title>` cut to 32 characters, or the `--label` text. Name a tab by its full title
  in messages to the user.
- Both `launch` and `resume` refuse when a Claude process for that key already runs. They cannot
  see a development running inside a /dev-start session: check `dev-list` status first.
- Never launch, edit or comment on a ticket that belongs to someone else.
