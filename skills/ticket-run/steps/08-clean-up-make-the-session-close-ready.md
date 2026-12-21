# Step 8 — Clean up, make the session close-ready (status stays `uat_verified`)

Step 7 item 1 already removed the Docker stack, `work/KEY/local/` and the develop worktree at the
develop merge. Here, remove what is left and check it all again.

Remove everything this ticket made that nobody needs after the session closes. Remove ONLY what this
ticket made: other ticket sessions run stacks and worktrees at the same time. Also run this step when
the user says "clean up" for a ticket that is `blocked` or dropped.

**Keep** (never delete): the ticket file, `plans/KEY.md` and `plans/KEY.review.md`, the knowledge in
the repos, the files in `$KB`, remote branches, PRs, Jira, the empty workspace folder `work/KEY`
(resume needs it), and the session transcript.

1. **Check that nothing is lost.** For each worktree in `worktrees`: `git -C WT status --porcelain`
   must be empty, and `git -C WT log @{u}..HEAD` must show no commit (everything is pushed). If not,
   stop, list what is not pushed, and ask the user. Do not delete that worktree.
2. **Stop what runs.** `CronDelete` this ticket's loop jobs; stop Monitors and background shells
   (`TaskStop`); stop local servers, port-forwards and `mockstar-mock` servers this ticket started; send
   `shutdown_request` to any subagent still alive.
3. **Docker, this ticket only.**
   - `docker compose -p ticket-<key> down -v --rmi local --remove-orphans` (Step 5b stack: containers,
     volumes, network, images built for it).
   - A cutover-proof local pair, if this ticket ran one: `docker compose ... down -v --rmi local`
     from the worktree where it ran.
   - Then check: `docker ps -a`, `docker volume ls`, `docker network ls` and `docker images` with a
     filter on `ticket-<key>` (and the pair's project name) must show nothing.
   - Never run `docker system prune`, `docker image prune -a`, `docker volume prune` or
     `docker builder prune`, and never remove shared base images (database, `redis`): other
     sessions use them.
4. **Worktrees and local branches.** For each worktree that passed item 1:
   `git -C $REPOS/REPO worktree remove <path>`, then `git -C $REPOS/REPO worktree prune`, then
   `git -C $REPOS/REPO branch -d <its feature branch>` (`-d`, never `-D`: git refuses an unmerged,
   unpushed branch). The remote branches stay for the open PRs. Then `set KEY worktrees='[]'`.
5. **Temporary files.** Delete `$SPRINT/work/KEY/local/` (the evidence is already in
   `test_evidence`), any `${TMPDIR:-/tmp}/KEY*` files, any secret this ticket wrote to a scratch file,
   the session scratchpad files, and a leftover `$SPRINT/launch/KEY.sh*`. For a cutover-proof run:
   close its ledger before its worktree goes (item 4), and put the ledger's figures in a note.
6. **Verify close-ready.** Check again that items 3–5 left nothing:
   `git -C $REPOS/REPO worktree list` shows no path under `work/KEY`, the Docker filters are empty,
   `work/KEY` holds nothing but what the Keep list allows, and no cron job, Monitor or background task
   of this session is alive.
7. **Report and record.** `set KEY session_closable=true --note "<what was removed; what was kept and
   why>"`. Tell the user in a few lines: what you removed, anything you deliberately left (and why),
   and "This session is close-ready. You can close tab `KEY · title`."

Your work ends here. After this, the main session records `released` and `done` when the user reports
them. A later fix for this ticket starts a new session with `sprint.py launch`, which makes fresh
worktrees.
