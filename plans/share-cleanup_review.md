# Review: share-cleanup

## Current state

- Status: complete (accepted in round 2)
- Base commit: `0c82f14`; snapshot: `/tmp/bsc-review/share-cleanup-r2/`

## Loop

- Loop ID and round: `share-cleanup-1`, round 2 of at most 3
- Implementer: `bsc-implementer-3` (Claude), pane `wF:p9`, worktree `/home/geoff/Projects/personal/bike-safety-ca-share-cleanup`
- Reviewer: `bsc-reviewer` (Codex), pane `wF:p2`
- Expires (UTC): `2026-12-18T21:37Z`

## Handoff, round 1

- Tree: `4f78809ba1050e60a0dcbc03ab9ad9e7b0edf5dc` (taken with this handoff file not yet in the index)
- Intended behavior: remove code left from the old changed-corner share rule (issue
  414, replaced by the watching rule in #435), with no change to anything a page shows;
  and make a missing ranking an error in `rough_change`.
  - `checks/rough_change.py`: `standing`, `LOWER_MARGIN`, `check_margin`,
    `per_year`, `--margin`, `--by-rate` gone; row fields `share_state`,
    `share_reason`, `by_share`, `margin`, `rate`, `history` no longer written.
    `study` takes `ranking` (keyword, required); `watch` always sets the state.
    `main` stops when `<out>/ranking/intersection_ranking.csv` is missing or gives
    no usable fit (before, every physical change read "watching" forever).
  - `checks/past_changes.py`: cut to the matching code others import (`corners`,
    `start_month`, note-only handling); `past_changes.json` and its counts (read by
    nothing) gone, with `between_falls` (only its own test called it).
  - `actions/facts.py` `_change_line`: only state, reason, month, changes,
    still_seeing, serious_years, watch_years (the only keys any reader uses).
  - `config.py` `judge_by_share` and its two yaml lines; narrative's
    `held.pop("past_changes")`; docs and change-file header comments.
  - Tests rewritten on `watch`; one expected value changed: `test_actions`
    `watched["before"] == 1.5` became `"before" not in watched`, because facts no longer
    copies that figure. Site/map test fixtures still feed the old keys on purpose (old
    rough_change.json files must still show no figures).
- Check: nothing a page or report reads is removed; the new error cannot fire for a
  city that has a ranking.
- Verification: `make check` | 2196 passed | bsc-implementer-3. Output comparison, old
  code (0c82f14) vs new, on real data for Los Altos, Berkeley and San Francisco (counts
  only here): rough_change state, reason, still_seeing, serious_years, watch_years, word,
  since, expected equal for all 196 corners; only the six removed keys differ. Rerun
  report and facts: every HTML/MD/JSON/CSV byte-identical except facts.json, which
  differs only by the removed `_change_line` keys; PDFs identical in text and pixels.
  Plain site builds: 270 pages each, differing only in re-rendered deck webp images and a
  name order in search.json for three untouched cities.

## Verdict, share-cleanup-1, round 1

- Tree: 4f78809ba1050e60a0dcbc03ab9ad9e7b0edf5dc
- SC-01 (confirmed, blocking), src/bike_safety_ca/actions/narrative.py:183–188, 232, 1223–1225 and 1401–1409. Removing the past_changes filter changes the writer input for older facts.json files. With test_narrative.made_up() and GOOD I mocked a saved draft using the prior filtered digest. load returned the saved passages initially, then None when I added only past_changes: null. A populated legacy object also passed its before/since crash counts through given_for to the writer. This can drop checked text from a report and cause a needless writer call. Retain the single pop in `_no_before_after` and test that both null and populated legacy fields leave the writer input and digest unchanged.
- Verified the tree excluding this handoff and reverse-checked the diff. 348 focused tests passed across test_past_changes, test_rough_change, test_watch_rule, test_narrative and test_actions, excluding one browser print test. The ranking guard intentionally rejects absent and unusable fits. I did not rerun real city builds.
- Verdict: changes required

## Handoff, round 2

- Tree: `a9f906fdda7f9bb636e92a7c85b7edb6d050b73c` (taken with this handoff file left out of the index). This section was
  meant to go with the round 2 request but a failed command skipped it; it is added
  here, before the verdict, for the record.
- SC-01: `held.pop("past_changes", None)` is back in `_no_before_after` (narrative.py
  unchanged from the base now). New test
  `test_an_old_facts_files_past_changes_never_reaches_the_writer`: `writer_input` with
  `past_changes` null or holding before/since counts equals it without; it fails with
  the pop removed (checked).
- Verification: `make lint`, `make typecheck`, `pytest tests/test_narrative.py
  tests/test_actions.py tests/test_rough_change.py tests/test_past_changes.py
  tests/test_watch_rule.py` (350 passed) | bsc-implementer-3.

## Verdict, share-cleanup-1, round 2

- Tree: a9f906fdda7f9bb636e92a7c85b7edb6d050b73c
- I computed this round's tree from the snapshot excluding the handoff, as only the round 1 hash was recorded. Reversing the restored filter and new regression test in memory reproduced the round 1 tree exactly.
- SC-01 resolved. With both null and populated legacy past_changes, the writer input omitted the field, the digest stayed identical and load returned the same saved passages.
- 349 focused tests passed across test_past_changes, test_rough_change, test_watch_rule, test_narrative and test_actions. I excluded one browser print test and did not rerun real city builds. No open findings.
- Verdict: accepted
