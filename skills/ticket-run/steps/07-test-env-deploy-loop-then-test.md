# Step 7 — Test-environment deploy loop, then test (status: pr_draft → merged → uat_deploying → argo_sync → uat_testing → uat_verified)

The session watches the deploy to the test environment (UAT, K14) and tests there once the user
confirms the deploy sync. It never merges, never starts or changes a CI build, and never syncs a
deploy (K25). The state names come from a CI → CD → Argo CD flow; `argo_sync` means "waiting for the
user to sync the deploy", whatever tool does it.

**The loop.** Start it right after Step 6 with `CronCreate`, every 10 minutes, session-only, prompt
"ticket-run KEY: Step 7 check". Each check runs `heartbeat KEY`, does the first item below that is not
done yet, and says nothing to the user unless something changed. Stop it with `CronDelete` when the
loop ends. If the session dies, `sprint.py resume KEY` restarts it from the stored status.

**Each check runs on Haiku.** Do not call `gh` or the CI tools in this session during the loop. Start
ONE `Agent` call with `model: "haiku"` per check. Give it: the current status, the develop PR URL, the
merge SHA (if known), the services and their CI and CD job names (K15), the worktree path, and items 1
to 3 below as read-only checks. It runs only reads and returns only one line of JSON:
`{"merged":bool,"merge_sha":"","ci":{"<service>":"none|running|success|failed"},"image_tag":"","ci_failure":"<stage + 5 log lines, no secrets>","cd":{"<service>":"none|success|failed"}}`.
This session compares it with the stored status and acts only on a change: the `set`, the early
clean-up, the messages to the user, stopping the loop. When nothing changed, say nothing.

1. **Develop PR merged?** `gh pr view <develop PR> --json state,mergeCommit`. When merged:
   `set KEY status=merged merge_sha=<sha>`. Then clean up early: run Step 8 items 3 and 5 now (the
   Docker stack and `work/KEY/local/`; the evidence is in `test_evidence`), and Step 8 items 1 and 4
   for the develop worktree (its PR is merged). Keep the worktrees of PRs that are still open. A test
   failure starts a new branch from `origin/develop`, so nothing removed here is needed again. Not merged after 8 hours: stop the loop, note it, and tell
   the user "say watch UAT here when you merge". (Only the develop PR deploys to the test environment,
   K1.)
2. **CI built it?** For each changed service, read the latest builds of its CI job (job names in K15)
   with your CI MCP. The right build ran on `develop`, succeeded, and built a revision that contains
   the merge commit (`git -C <worktree> merge-base --is-ancestor <merge_sha> <built sha>`). Note its
   image tag. On the first check after the merge: `set KEY status=uat_deploying`.
   - If CI builds start by hand (K14): no matching build 30 minutes after the merge → tell the user
     once "start <CI job> for develop".
   - A matching build FAILED: stop the loop, put the failing stage and the log lines in a note,
     `set KEY status=blocked`, tell the user.
   - Never print or save secrets from a build log (registry login tokens and the like): skip them.
3. **CD updated the deploy config?** Find the CD build (K15) that ran after the CI build and names the
   same image tag, and succeeded. If K15 has no CD job name for this service, ask the user for it once,
   then record it in K15.
4. **Deploy sync.** `set KEY status=argo_sync --note "image <IMAGE_TAG> ready"`. Stop the loop. Ask the
   user: "Test-environment image <IMAGE_TAG> for <service> is built and in the deploy config. Sync the
   deploy, then tell me it is done." Wait for the user. Do not test before the user confirms. Save the
   state and end with "State saved: run `/compact` now, then reply."
5. **Test-environment test** (after the user confirms): first run
   `python3 $TR/preflight.py --key KEY --stage uat` (test DB, often over VPN, K11). On FAIL, ask the
   user to connect the VPN and wait. Then `set KEY status=uat_testing`.
   - Prove the new code runs first (K17): a request whose answer only the new code gives, or a row only
     the new code writes. If the old code still answers, tell the user and wait.
   - Run the Step 5b cases (for a small bug that skipped 5b: the Step 5 cases that call an endpoint)
     against the test environment: hosts in K19, DB read-back with
     `mysql --defaults-file=<db.test_env_defaults_file>` (K9). An endpoint that is not deployed there
     yet: note it, do not count it as a failure.
   - Use test data only. Give every row you create a `KEY-uat-` marker, and list those rows in the
     evidence. Never change or delete rows you did not create.
   - Record request, status, body and row counts per case. Add a "UAT" block to `test_evidence`:
     image tag, CI and CD build numbers, "N of N cases pass".
6. **Result.**
   - All pass: `set KEY status=uat_verified --note "UAT N of N, image <IMAGE_TAG>"`. Then close the
     ticket's changelog section: replace "test env: pending" with "test env: verified <date>, image
     <IMAGE_TAG>, N of N cases", fill in "PRs", and add anything the test environment taught (a new edge
     case goes to the explainer FAQ too). Commit `[<KEYS>] Record test result in knowledge` and push it
     to the feature branches whose PRs are still open. The develop PR is merged, so open one small
     docs-only draft PR to develop on `BR-knowledge-develop`. Run `okf.py pin` and the gardener sweep.
     Draft a Jira comment with the result. If the user approved its format in Step 6 item 6, post
     it and tell the user in one line. Otherwise show it, and post only after the user says yes (K22).
   - A failure: write the findings, `set KEY status=coding`, and fix through Step 4 → 5 → 5b on a new
     branch from `origin/develop` with new draft PRs to develop (and the twins from Step 6). Then this
     step runs again. After 2 failed rounds: `set KEY status=blocked` and tell the user.

After `uat_verified` (changelog closed, Jira comment handled), go to Step 8.
