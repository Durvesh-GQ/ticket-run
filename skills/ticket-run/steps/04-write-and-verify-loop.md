# Step 4 — Write and verify loop (status: coding ⇄ verifying)

Repeat for at most **5 rounds**, or **2 rounds** for a small bug (SKILL.md "Small bug"). Run
`heartbeat` and `set KEY rounds=N` each round. On the last round the verifier returns only CRITICAL
and MEDIUM findings; LOW findings go to `followups`.

1. `set KEY status=coding`. Start a writer with the Agent tool, `model: "sonnet"`. Give it: the plan, the
   full text of `$KB/STANDARDS.md` and `DECISIONS.md`, the Step 4 facts (`kfacts.py`), the worktree paths, the hard
   rules of SKILL.md (including the code-graph-only rule), the findings from the last round (if any),
   the `edge_case` items from `prior`, and the repo conventions. Tell it to follow the `clean-code`
   skill, and to use `mockstar-mock` when the code calls an external API (partner, payment gateway)
   that cannot run locally. It works **test first**: for each plan step it writes the failing test, runs
   it and records that it fails, then writes the code and runs it green. It commits in each worktree
   (tests in the same or an earlier commit than the code). It must not push.
2. `set KEY status=verifying`. Start a **new** verifier with the Agent tool, `model: "opus"`. Give it: the
   plan, the full text of `STANDARDS.md` and `DECISIONS.md`, the Step 4 facts, the `edge_case` items from
   `prior`, the rules of your PR review (for example the ReviewIQ skills that match the changed files), and `git -C WT diff origin/develop...HEAD` plus `git -C WT log --stat origin/develop..HEAD`
   for every worktree. Do not give it the writer's report.
   It checks: does the code do the plan, nothing outside the scope, correct and safe (money, auth, session
   ownership), tests real and passing, every behaviour change has a test that would fail without it,
   STANDARDS.md and clean-code rules, ENVIRONMENT.md facts (cite the K id), and repo conventions followed.
   It must answer only with JSON:
   `{"verdict":"APPROVE"|"CHANGES","findings":[{"repo","file","line","severity","title","problem","fix"}]}`
   with `severity` CRITICAL, MEDIUM or LOW. APPROVE means no CRITICAL or MEDIUM is open.
3. Save each round's verifier JSON to `$SPRINT/work/KEY/verify/round-N.json`: Step 6 builds the PR
   review report from it. APPROVE → go to Step 5. CHANGES → give the findings to the next writer round.
4. After the last round with no APPROVE: check DECISIONS.md for a rule on one extra round. If none applies,
   `set KEY status=blocked --note "<open findings>"`, tell the user, and stop.
