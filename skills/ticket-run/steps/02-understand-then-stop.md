# Step 2 — Understand, then STOP (status: understand_ready)

0. Work from the reviewed brief (Step 1b.6). For a small bug (no Step 1b), work from the Jira tickets.

**Knowledge base.** Every repo keeps its knowledge as an OKF bundle in `docs/knowledge/` (one
subject per code area, not per ticket, for example `refund-report`). New knowledge goes only there,
in the develop worktree, and ships in the PR. An optional shared folder `$SPRINT/knowledge/` is
read-only: read it if it exists, never write to it.

1. **Recall old knowledge first** (before you explain anything):
   a. Re-point old pins. In each worktree's `docs/knowledge/`, find explainer `sources:` with
      `type: git` whose `locator` path no longer exists, but which belong to the same repo. Set the
      locator to this worktree's path. Keep the pinned SHA. Without this, a pin to an old ticket's
      deleted worktree stays UNKNOWN and drift is never seen.
   b. Run the `knowledge-gardener` skill's sweep over every worktree's `docs/knowledge/` and over
      `$SPRINT/knowledge/` (if it exists):
      `python3 <knowledge-gardener>/assets/garden.py json <roots...>`. `NO_BUNDLES` is fine: note it.
   c. Pick the relevant subjects: those whose explainer, FAQ or postmortem names the repos, APIs,
      tables, jobs or paths this ticket touches. Read them in full. For a relevant STALE subject,
      read `okf.py diff` and do not trust the segments that the changed files touch. Refresh it in
      Step 2.3 (repo bundles only). Do not touch subjects that are not relevant.
   d. Also read the sprint history for the same area: other `$SPRINT/work/*/state.json` whose `repos` or
      `touches` overlap (their `notes`, `followups`, `log`, PR links), their `plans/*.md`, and
      `git -C <worktree> log origin/develop --oneline -i --grep=<area words>`.
   e. Save what is useful as `set KEY prior='[{"kind":"done|edge_case|fact|followup","text":"...","source":"<path or ticket or SHA>"}]'`:
      - `done`: work that already exists. Do not plan it again.
      - `edge_case`: a trap or a case an earlier session found. The plan must cover each one.
      - `fact`: a flow, table or decision that saves research.
      - `followup`: an open followup from another ticket that this ticket touches.
      Mark a fact that comes from a STALE segment "(stale: check)". If `done` items cover part or all
      of the ticket, say so first at the STOP in item 5.
2. If the change touches an API contract, response shape, route, table column or cross-repo flow, and
   you have an org knowledge MCP with an impact or flow tool, call it for the change and the flow
   around it. Save a 2–4 line summary: `set KEY impact="..."`. Without such a tool, write the summary
   from the code graph (`get_impact_radius_tool`) and say which callers you could not see.
3. Run the `feynman-walkthrough` skill on the code the tickets touch, as ONE explainer for the
   development. It also says which part of the code each of KEYS changes and where they meet. Scope:
   the code the tickets touch — only that area, not the whole repo. Its explainer must cover: what the
   code does today, the request/data flow, the tables, the callers in other repos, where the ticket's
   change will land, and a section **"What earlier work found"** with the `prior` items and their
   sources.
   - Persist it as an OKF bundle in the main repo's develop worktree:
     `<worktree>/docs/knowledge/<subject>/` (with `okf.py init --root <worktree>/docs/knowledge
     --source <each worktree>`). If a relevant subject already exists, update it and re-pin
     (`okf.py pin`). Do not make a second subject for the same area.
   - Commit the bundle on the feature branch: `[<KEYS>] Add knowledge: <subject>`.
   - It goes in the **Code** tab of the development page (`PAGE.md`), not a new Artifact. Do not repeat
     the Tickets tab. A small bug has no Step 1b: create the page here and fill its Tickets tab too.
   - Use the Step 1b examples by name (for a small bug, name them here first). No ids as headings or
     labels (SKILL.md "Write every Artifact ... for a human").
   - Fill the Code tab from the bundle, publish the page (same file, `url=<page>`), and save
     `set KEY knowledge='["<repo>/docs/knowledge/<subject>"]'`.
4. Decide the type of EACH ticket and save it on that ticket: `set <ticket> type=feature|bug|port|cutover`.
   Step 3a runs the discovery that fits each ticket's type; the spec (3b) then joins them. Also save
   the mix on the development: `set KEY types='["bug","feature"]'`.
   - `feature`: new or changed behaviour.
   - `bug`: wrong behaviour that already happened.
   - `port`: an endpoint moves from an old service to the service that replaces it (K18).
   - `cutover`: a group of endpoints switches traffic from the old service to the new one (K18).
   Also check if the touched code has tests. Save `set KEY has_tests=true|false`.
5. **Small bug** (`size=small_bug`): do not stop here. `note KEY "Step 2 stop merged into the plan
   stop"`, `set KEY status=planning` and go to Step 3. Step 3g shows the explainer with the plan.
   Otherwise: `set KEY status=understand_ready`. Tell the user: "Explainer ready: <page URL>#code. Ask me anything here.
   Say **go plan** when you understand it." Answer questions. Write no plan and no code before the user
   says go. Then save the state and end with "State saved: run `/compact` now, then reply."
6. When the user says go: `set KEY status=planning --by user`.
