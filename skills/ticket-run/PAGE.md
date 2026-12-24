# The development page — one Artifact for the whole development

Everything the user reads for one development is in ONE Artifact, with one URL.
The first step that explains anything creates it with every tab. Each later step fills its own tab and
publishes the same page again. The user never gets a second link.

## File, URL and fields

- File: `$SPRINT/work/KEY/page.html`. Load the `artifact-design` skill before the first write.
- Create it at Step 1b (Step 2 for a small bug, which has no Step 1b). Save the URL once:
  `set KEY page=URL explainer=URL artifact=URL` (the main session reads `explainer` and `artifact`).
- Every later publish passes `url=<page>` with the same file, so a resumed or compacted session
  updates the same page and does not make a new one. If the file is gone, read the page first
  (`Artifact action=read url=<page>`), rebuild the file from it, then edit.
- Change only your own tab and the status strip. Never remove another tab's content.
- All text follows SKILL.md "Write every Artifact ... for a human": plain words, the named examples, ids
  only in small grey text.

## Layout

A header with the development title, the tickets (key + plain summary), and a **status strip**: one
chip per tab, `ready`, `in progress` or `comes later`. Then one tab per section below. Each tab has a
bare anchor (`#tickets`, `#code`, `#plan`, `#proof`); the page opens the tab in `location.hash`, else
the newest ready tab. A tab that is not ready shows one line: what it will hold and which step fills it.

| Tab | Filled by | Holds |
|---|---|---|
| Tickets `#tickets` | Step 1b | What we have today · What the tickets ask · Examples (3 to 5 named cases with real numbers) · Issues found in the tickets |
| Code `#code` | Step 2 | The Step 2 explainer, made from the OKF bundle: the problem in plain words first, then the code today, the flow, where the change lands, what earlier work found |
| Plan `#plan` | Step 3e | The plan for a human: flow before and after (animated where it helps), each requirement and test as a named example with numbers, the decisions you made at the plan |
| Is the code right? `#proof` | Step 6 | See below |

For a small bug, Step 2 creates the page and fills Tickets (today, ask, examples; no issues part) and
Code together.

## The "Is the code right?" tab (Step 6)

Build it after the AI review (Step 6 item 5), from the develop worktree, so the user reviews the
code after the AI review is done. The user sees it with the Step 6 ask.

1. **Old against new.** Make a temporary worktree at the base commit. Copy in the PR's new and changed
   test files (and their fixtures), and run them there. Run the same tests on the develop worktree.
   Record each test: pass or fail on old code, pass or fail on new code, and the failure message on old
   code. Remove the temporary worktree after.
2. **Verdict strip.** Count the acceptance criteria by proof:
   - proven: the test fails on old code with a real wrong value, and passes on new code;
   - unchanged on purpose: passes on both (a characterization test);
   - weak: fails on old code only because a function or file did not exist;
   - not run here: needs something this step did not run (say what, and where else it ran);
   - docs.
3. **Flag** any claim in the plan that the run does not support (for example "this test fails on old
   code" when it passes). Say what it means in one line.
4. **One row per example**, grouped by what the user sees: the example in plain words, "Should be",
   "Old code" (red when the old code was wrong, grey when it was already right), the proof chip, and the
   R ids in small grey text.
5. **Your 3 checks.** The few lines that decide whether the change is right (about 60 in total), each
   with its file:line, a short code excerpt, and one question for the user to check with an example.
6. **What changed**, grouped by purpose (logic, messages, views, tests, knowledge) with line counts;
   and what did not change.
7. **What the AI review found**: each finding in plain words, fixed or still open, from the Step 4
   verifier rounds and the Step 6 ReviewIQ report.
8. **What was not tested** and **Risks**, in plain words.
9. A last note: how the tab was made (base and head commits, the test counts).
