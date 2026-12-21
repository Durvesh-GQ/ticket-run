# Step 1 — Start (status: understanding)

1. Read the development: `python3 $S show KEY` (`tickets`, `intake_items`, `repos`, `depends_on`) and
   each member ticket file (`notes`, `touches`). For each of KEYS, move the Jira ticket to In Progress if
   it is not there yet (a transition needs no approval, A1). Post no comment.
2. Read every ticket from Jira (description, comments, links). Note where the tickets overlap, depend on
   each other or conflict: Step 1b shows that to the user. If `repos` is empty, find the right repos
   and save them with `set KEY repos='[...]'`.
3. For each repo, make the develop worktree (skip it if it already exists):
   ```
   git -C $REPOS/REPO fetch origin
   git -C $REPOS/REPO worktree add $SPRINT/work/KEY/REPO-develop \
       -b BR-develop origin/develop
   ```
   BR = `feature/<KEYS joined by ->-<slug>` (K4), for example `feature/PROJ-123-PROJ-124-api-proxy`.
   With more than 3 tickets: `feature/<first key>-plus<N>-<slug>`. SLUG = 2–4 lowercase words from the
   development title. Save `set KEY branch=BR worktrees='[...]'`.
4. **Build the code graph (prerequisite for any code read).** For each worktree:
   `( cd <worktree> && code-review-graph build -q ) && code-review-graph status --repo <worktree>`.
   On a FAIL, `set KEY status=waiting_external --note "code graph: <error>"`, tell the user, and stop:
   no code is read without the graph.
5. Read each repo's `CLAUDE.md` and the relevant memory notes.
6. **Small bug?** If every ticket in KEYS is a Bug, there are at most 2 tickets, and `repos` has one
   repo: `set KEY size=small_bug --note "small bug: skip Steps 1b and 5b"` and go to Step 2.
   Otherwise `set KEY size=normal` and go to Step 1b.
