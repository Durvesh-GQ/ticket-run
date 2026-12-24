# Step 1b — Explain the tickets, then review them (status: understanding → ticket_ready only if it asks)

Skip this step when `size=small_bug` (SKILL.md "Small bug").

The user must know what the tickets say before you ask to change them (user rule 2026-12-24). So you
explain first, then add the issues to the same page, then ask once.

1. **Ticket explainer.** Create the development page (read `PAGE.md`): one Artifact with every tab,
   and fill only its **Tickets** tab now. The Tickets tab has these sections. Plain words,
   short sentences, no code names unless needed, define each business term the first time:
   - **What we have today**: how the system behaves now in the area the tickets touch: what the user
     or client system does, what they see, which service handles it, and what data it keeps. Check it in the code
     (code graph) and the knowledge base. Do not guess.
   - **What the tickets ask**: one short part per ticket in KEYS: what must change, for whom, and what
     "done" looks like, from the ticket's own words.
   Then a short **Examples** part: name 3 to 5 concrete cases with real numbers, for example
   "Part-paid admission: fee 15,000, 7,000 paid first". Later Artifacts reuse them (SKILL.md
   "Write every Artifact ... for a human").
   No decisions, no options, no plan, no fix ideas in this tab. Save the URL as `PAGE.md` says.
2. Run the `ticket-review` skill for each of KEYS, through its Step 4 (read, nit-pick, research,
   correct). Do not let it ask yet. It leaves no file behind.
3. Review the tickets as one development too: overlap (two tickets ask for the same change),
   conflicts (they ask for opposite things), order (one needs the other first) and gaps (the set
   misses a step to work end to end). Each is a finding.
4. Add a last section to the Tickets tab and publish the page again (same file, `url=<page>`):
   - **Issues found in the tickets**: one row per finding: the ticket, what is wrong or missing, why
     it matters, and the change you propose, told with one of the named examples. If there is none,
     write "No issues found."
5. All verdicts `CLEAR` and no development finding: `note KEY "ticket review: CLEAR"` and go to Step 2.
   Do not ask.
6. Otherwise run `set KEY status=ticket_ready --note "<n> ticket changes, <m> open questions"`. Send the
   page URL first ("Read this first: <URL>"), then ask ONCE for all tickets together: the
   ticket-review "Ask once" message, kept short because the details are on the page, and one
   `AskUserQuestion` call (DECISIONS "How to ask"): change the ticket or not, per finding. Then run
   ticket-review Step 6 (apply) for each ticket with the approved changes.
7. After the user answers and the approved changes are applied:
   `set KEY status=understanding ticket_verdict=<CLEAR|FIX|UNCLEAR> --by user --note "<what changed in Jira>"`.
   If a Blocker question is still open after the answer, set `status=waiting_external` with the
   question in `--note` and stop.
8. From here on, the brief of each ticket is its updated Jira description, or the `brief` field of its
   ticket file when the user chose "Do not change Jira". The development's brief is all of them
   together. Use it in Step 2, Step 3, and in every writer, verifier and tester prompt.
