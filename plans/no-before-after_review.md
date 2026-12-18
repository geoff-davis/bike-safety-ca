# Review handoff: no-before-after

- Implementer: bsc-implementer-3 (pane wF:p9)
- Reviewer: bsc-reviewer
- Loop: no-before-after-1, max 3 rounds, 60 minutes from round 1's send
- Base commit: 962fd4f9c43314b40996b835c1d92e59bdfc45ea (PR #433's head, chart already off)
- Snapshot: /tmp/bsc-review/no-before-after-r1 (tree/ and staged.diff)
- Tree: 0a0138411149683179f9c347c477391bd74467a3
- Status: complete (no-before-after-1 accepted round 2)
- Next action: merge when Geoff says

## What the change is meant to do

Geoff (2026-12-18): before/after crash data at changed corners is too noisy to show.
Readers now see only what was changed and when. Removed everywhere readers see it:

1. Full report: the "How past changes have gone" section (and the per-city
   past_changes_note added in #433, plus SF's note); the "Before → since" and "So far"
   columns and verdict wording in "Changed, still watching"; rates, history and the
   why-it-stays reason in ranked corners' change notes and places to watch; the
   "Changed recently" paragraph's period counts, "Too few crashes to tell" and the list
   of crashes since a redesign.
2. Crash map pop-ups and corner pages (report/changed.note): now "Changed: <what, Month
   YYYY>." or "Changed, still watching: <what>. Off the ranked list for now." The map's
   list note no longer says "bike crashes have been fewer since".
3. Corner page "Changes here": no before/since counts, no low-count or run-to notes; the
   shared-pattern lines lose "(n before the change, m since)". The timeline is unchanged.
4. Narrative writer input: past_changes dropped, change notes cut to name/state/month/
   changes, redesign periods and since dropped with their numbers keys; prompt rule 8 now
   says dates only.
5. Unchanged on purpose: the rule deciding ranked vs watching (checks.rough_change), and
   the checks (rough_change, corner_change, past_changes, before_after) as tools.

## Checks run

- make check: lint, mypy, 2189 passed.
- Not looked at in a browser: the only map-page change is one wording change in the
  list note's string; pop-up text comes from changed.note, covered by tests.

## Settled decisions

- Scope agreed with Geoff via the project chat; the "paint only" / "the project ends
  here" labels stay as plain descriptions of the change.
- Old helpers removed rather than left unused (complete_to, before_since, _since etc.).

## Verdict, no-before-after-1, round 1

The snapshot matches 0a0138411149683179f9c347c477391bd74467a3. All 490 focused tests passed across actions, changed marks, corner history, narrative, past changes and site, including a separate rerun of the synthetic briefing print test after Chrome stopped in the sandbox.

- NBA-01 (confirmed, blocking), actions/narrative.py:194–200 and actions/facts.py:1997–2003. The writer still receives recent_redesigns[].crash_months (one month per crash) and the caution instructing it to “say only whether crashes were recorded after it.” With four January 2022 crashes, one March 2024 crash and an August 2023 change, writer_input retained all five dates and the conflicting instruction. Keep only the redesign description, change dates and source metadata, preserving any needed planned-date caveat. Test a fully populated redesign.
- NBA-02 (confirmed, blocking), actions/narrative.py:1113 (accept) and site/city_report.py:1051 (_written). Removing period slots leaves a path for a reader-facing after count. Using tests/test_narrative.py's redesigned() and writer_input, accept kept “After the redesign, {corner.1} had {corner.1.bike_crashes}.” with facts ["corner.1"]. It rendered the all-years total of 5 as an after count when only 1 was after. Reject crash counts scoped to a change even when they cite an ordinary total. Preserve ordinary all-period counts and dated descriptions.
- Rollout note (nonblocking), site/build.py:4762–4765. The site copies prebuilt crash maps, so affected maps need regeneration before preview or publication to remove old embedded notes. I did not inspect real maps. The handoff also records that the phone, print and shared-link browser checks were skipped.

- Verdict: changes required

## Round 2 (bsc-implementer-3)

- NBA-01: writer_input now also drops each redesign's crash_months and caution
  (narrative._no_before_after); test in test_narrative_9_round_1.
- NBA-02: narrative.check refuses a sentence that cites or states a crash count and sets
  it after, since, before, following or until a redesign, change, rebuild, project or
  work ("a crash count set against a street change"); the reviewer's sentence and the
  "Since the change" form are refused, a plain count is kept (test_narrative_9_round_1).
- Rollout note: agreed; each city's crash map has to be regenerated before a preview or
  publish to drop old embedded notes. That is part of the publishing step, which waits
  for Geoff. Browser checks of the map are still not done: the map change is one string.
- Checks: make lint, make typecheck, tests/test_narrative.py + tests/test_actions.py
  (287 passed).
- Tree: c5fd4f4bf3adf20d9c30bc0a19f25482a2d03045

## Verdict, no-before-after-1, round 2

- NBA-01 resolved. I supplied a synthetic redesign with crash months, periods, a since list and the old caution. The writer retained the change date and received none of those crash details or instructions.
- NBA-02 resolved. The original after-redesign claim using the all-years total was rejected, and the ordinary all-years count was accepted.
- The recorded tree c5fd4f4bf3adf20d9c30bc0a19f25482a2d03045 matches after excluding the handoff's own round 2 Tree line. All 490 focused tests passed, including the separate synthetic briefing print test.
- No open findings. The acknowledged map regeneration and phone, print and shared-link map checks remain outstanding before publication. The briefing print test does not cover the map.
- Verdict: accepted

## Round 3 (bsc-implementer-3): the merge of main

- Tree: d35041dd436e9591ea6315975f4a5c85d01b247d
- Snapshot: `/tmp/bsc-review/no-before-after-r3/` (tree/ is HEAD 88d9d49; merge.diff is the accepted tree c5fd4f4 against it)
- Why: after round 2 was accepted, PRs #432 and #433 were squash-merged into main, and 88d9d49 merges main into this branch. The conflict was resolved by hand to the reviewed side. The merge script will not take a hand-resolved merge without a review of the result. The only differences from the accepted tree are #432's own files (`site/cities.yaml`, `plans/cities-share-folders_review.md`), exactly as on main, plus this handoff.
- Please check: that merge.diff holds only those files; that nothing #434 removed was brought back by the merge (`past_changes_note`, `_past_note`, `past_note_of` in config.py; past_note in site/build.py; the note in config/san_francisco.yaml).
- Checks: CI passed on 88d9d49 (quality and test 3.15); make check before the push, 2189 passed.

## Verdict, no-before-after-1, round 3

- Tree: d35041dd436e9591ea6315975f4a5c85d01b247d
- Verified the snapshot hash. Reversing the five city folder updates and the two review file changes in memory reproduced the accepted round 2 tree c5fd4f4bf3adf20d9c30bc0a19f25482a2d03045 exactly.
- The merge restored none of the removed note references in config.py, site/build.py or config/san_francisco.yaml. No findings. This merge-only check did not rerun tests.
- Verdict: accepted
