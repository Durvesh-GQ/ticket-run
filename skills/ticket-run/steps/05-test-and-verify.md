# Step 5 — Test and verify (status: testing)

1. `set KEY status=testing`.
2. Run your PR test command (for example `reviewiq-test`) for each worktree: the repo's unit tests and
   linter. Any agent you start for testing gets the plan and the full text of `STANDARDS.md`
   and `DECISIONS.md`, and the Step 5 facts (`kfacts.py`).
2a. By type:
   - `port`: finish the copied-bug list. Run the port's unit tests (with golden JSON) and integration
     tests (against a read-only DB when credentials exist). A post-deploy parity tier runs after
     deploy: add it to `followups`.
   - `cutover`: for each endpoint, run the cutover-proof checks again on the local pair: every case,
     every check and any replay. Only pinned old-service defects may still differ. Give every count
     with its denominator. Then tear down the local pair (`docker compose down -v`).
3. Run the local stack test (Step 5b), unless a small bug skips it (SKILL.md "Small bug"). If the repo has a `verify-<app>` skill (in `.claude/skills/`),
   run it against that stack: it drives the running app and saves evidence tied to the SHA. If there is
   none, add a followup: "Run verification-skill-forge on REPO".
4. Save the evidence: `set KEY test_evidence="<commands and results>"`. If something cannot run
   (no database, missing env), say so in the evidence. Never claim a test you did not run.
