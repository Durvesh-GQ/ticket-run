# Step 6 — Fan out, draft PRs, PR review (status: pr_draft)

0. **Update the knowledge base before you fan out.** In the develop worktree, in the ticket's subject
   `docs/knowledge/<subject>/` (the `knowledge` field). One subject has two files with two jobs:
   - `explainer.md` = how the area works **today**. Rewrite the segments this ticket changed so the
     explainer describes the code after the change. Add to the FAQ every edge case, trap or decision
     found in Steps 3–5 that the next session must know.
   - `changelog.md` = **what changed**, one section per ticket, newest first (create it on first use,
     frontmatter `type: Changelog`, and link it from the subject's `index.md`). Add a section for KEY:
     ```
     ## <KEYS> — <development title> (<date>)
     Why: <the problem, one or two lines>
     Before: <what the code did>
     After: <what it does now>
     Changed: <APIs, jobs, tables, columns, config, per repo; no file names>
     Edge cases covered: <from prior and from Steps 3–5>
     Decisions: <the user's decisions, with K/S ids if recorded>
     Not changed / follow-ups: <out of scope, copied old-service bugs for a port>
     Tests: local <N of N> (dbmap <sha>) · test env: pending
     PRs: <filled in Step 6>
     ```
   Run `okf.py pin`, then commit `[<KEYS>] Update knowledge: <subject>`. Run the gardener sweep again: the
   subject must be FRESH.
1. For each repo, get its branches: `python3 $S targets REPO` (K2).
2. For each target other than develop: make a worktree from `origin/TARGET` on
   `BR-TARGET`, cherry-pick the develop commits, fix any conflicts by hand (the branches
   differ, K5), and run the tests again. For `cutover`, follow the cutover-proof skill's fan-out rules
   if it has them: compare the failing test names against a clean base worktree (not the count), and
   apply the change by hand where the branches differ, never a whole file across branches.
3. Push each feature branch (`git push -u origin feature/...`). Open a **draft** PR:
   `gh pr create --draft --base TARGET`. The PR body is in simple English: what, why, tests, risks. It
   ends with the "Generated with Claude Code" line your setup uses.
4. Save each PR: `python3 $S pr KEY REPO TARGET URL --state draft`.
5. **The PR review comes from Step 4.** The Step 4 verifier already reviewed the code with your PR
   review rules. Do not run a second full review.
   - Build the PR review report (for example a ReviewIQ round 1 report and state) from
     `verify/round-*.json`: findings fixed in a later round are `resolved`, LOW findings left are `open`.
   - Only the code that the Step 4 verifier did not see needs a new review: the hand-made conflict
     fixes in the non-develop targets (item 2). If there are any, review only those hunks in one Agent
     with `model: "sonnet"`. A CRITICAL or MEDIUM finding: one writer round (Step 4 rules), push,
     check again, at most 2 times. Never run an approve step — the user approves.
   - Save what is still open to `followups`. Post nothing yet: item 6 asks for it.
5b. **Is the code right?** After the AI review (item 5), fill the `#proof` tab of the development page
   as `PAGE.md` says (old code against new code, verdict, one row per example, what the AI review found,
   your 3 checks, gaps, risks). Publish the page again (same file, `url=<page>`). The user reviews it
   after the AI review is done. Item 6 shows the link first.
6. **Ask once for everything.** Draft one Jira comment for each of KEYS with all PR links, what part
   of the change serves that ticket, the test evidence and the PR review result. Show in ONE message,
   with one `AskUserQuestion`, after the link "Is the code right? <page URL>#proof": the Jira comment drafts, the review comments to post on each PR, and the
   format of the Step 7 result comment. After the user says yes, post the Jira comments (K22) and the
   review comments. A yes to the result comment format lets Step 7 post that comment without asking
   again, only when every case passes. Each PR title starts with all KEYS it serves, and the PR body lists
   every ticket with its Jira link. For `port`, the PR body and this comment also list "Copied
   old-service bugs", and each bug goes to `followups`. Review findings that only say "this copied bug
   is wrong" are marked wontfix with the note "copied on purpose; port is word for word".
7. `set KEY status=pr_draft`. Tell the user: "Draft PRs open and reviewed. Review and merge them yourself.
   I am watching for the develop merge and the test-environment deploy." Then go to Step 7.
