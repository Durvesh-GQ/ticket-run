# Step 0 — Prerequisite check (status: understanding)

Check that the machine and the tools can run the whole ticket before you start it. This step only
reads and connects; it changes nothing.

1. Run `python3 $TR/preflight.py --key KEY --stage start --quiet` (prints only WARN and FAIL lines,
   plus the verdict). It checks: the config, Python, the CLI tools, GitHub login and push access to
   each repo, commit signing, the three knowledge files in `$KB`, the skills and commands named in the
   config, the ticket file and workspace, each repo's clone and its `develop`/`main` on origin (K1),
   and the production read replica (`SELECT 1`, K7).
2. Check the MCP servers yourself, one cheap read each:
   - Atlassian: `getAccessibleAtlassianResources`, then `getJiraIssue` for each of KEYS. Needed from Step 1.
   - code-review-graph: `list_repos_tool` (any answer means the server runs). Needed from Step 1: a FAIL here stops the ticket.
   - An optional org knowledge MCP, if you have one (for example an impact-analysis or schema tool).
     Needed in Steps 1b–3 only for the repos it covers.
   - A production logs MCP, if you have one (K12). Needed for `bug` tickets and production claims.
   - A CI MCP, if you have one: read the ticket's CI job (K15). Needed in Step 7 only: a failure here
     is a WARN now.
   A server that shows as "failed to connect" or "needs auth" is a FAIL for the steps that need it.
3. Decide:
   - **FAIL** in something Steps 1–4 need: `set KEY status=waiting_external --note "preflight: <each
     FAIL>"`, show the user each failure with its fix (a command the user can run with `!`, for
     example `! gh auth login`), and stop. When the user says "retry", run Step 0 again.
   - **WARN**, or a FAIL that only a later step needs: `note KEY "preflight: <items>"`, tell the user
     in one line, and go on. That later step runs its own check (Step 5b item 0, Step 7 item 5).
   - All PASS: `note KEY "preflight: PASS"` and go on.
4. After a resume, run Step 0 again before you continue: a tool can stop working between sessions.
