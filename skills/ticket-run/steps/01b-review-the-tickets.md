# Step 1b — Review the tickets (status: understanding → ticket_ready only if it asks)

Skip this step when `size=small_bug` (SKILL.md "Small bug").

1. Run the `ticket-review` skill for each of KEYS, through its Step 4 (read, nit-pick, research,
   correct). Do not let it ask yet. It leaves no file behind.
2. Review the tickets as one development too: overlap (two tickets ask for the same change),
   conflicts (they ask for opposite things), order (one needs the other first) and gaps (the set
   misses a step to work end to end). Each is a finding.
3. All verdicts `CLEAR` and no development finding: `note KEY "ticket review: CLEAR"` and go to Step 2.
   Do not ask.
4. Otherwise run `set KEY status=ticket_ready --note "<n> ticket changes, <m> open questions"`, then ask
   ONCE for all tickets together: the ticket-review "Ask once" message, with one section per ticket
   and one section for the development findings, and one `AskUserQuestion` call (DECISIONS "How to
   ask"). Then run ticket-review Step 6 (apply) for each ticket with the approved changes.
5. After the user answers and the approved changes are applied:
   `set KEY status=understanding ticket_verdict=<CLEAR|FIX|UNCLEAR> --by user --note "<what changed in Jira>"`.
   If a Blocker question is still open after the answer, set `status=waiting_external` with the
   question in `--note` and stop.
6. From here on, the brief of each ticket is its updated Jira description, or the `brief` field of its
   ticket file when the user chose "Do not change Jira". The development's brief is all of them
   together. Use it in Step 2, Step 3, and in every writer, verifier and tester prompt.
