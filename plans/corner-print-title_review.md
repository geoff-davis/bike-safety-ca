# Review: corner-print-title

## Current state

- Status: ready for reviewer
- Next action: bsc-reviewer reviews round 1
- Base commit: `6989b59`; snapshot: `/tmp/bsc-review/corner-print-title-r1/`
- Open findings: none yet
- Decisions needed from the user: none

## Loop

- Loop ID and round: `corner-print-title-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer-4` (Claude), pane `wF:p9`, worktree `/home/geoff/Projects/personal/bike-safety-ca-corner-title`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): 60 minutes after the round-1 request is sent

## Handoff, round 1

- Tier: Standard
- Intended behavior and acceptance criteria (all from the user's notes on the printed reports):
  1. A printed corner framing (`report map --pdf`, `prints:` entries with `at`) names its
     corner in the paper title: `framing_url` adds `place=#N · <at>` (rank from a
     `corner-N` name) to the address; `movement_map.html` reads `place` (capped at 160
     characters, set with textContent) and appends `" · <place>"` to `#ptitleh` in `toPrint`.
     No `place`: title unchanged.
  2. City report: corner names in "Places to watch" and in "Where the model expects the
     most bike crashes" are bold (`<strong>`).
  3. City report pictures are no longer `loading="lazy"`: the printed PDF lost the
     pictures below the first page (Foothill, Covington in Los Altos). `city_report_page`
     stops the build (SystemExit naming the corners) when the browser took some pictures
     but not every listed place's; no pictures at all (no browser) still builds.
  4. Route-study findings listed under their study's heading start with the finding:
     "A hard crossing at …", "A protected bike lane on … would …", "A flagged street …"
     (`_finding_first`, `LEADS`). Full sentences elsewhere ("The route study X finds …")
     are unchanged.
  5. A last month the records hold only part of reads "Records into <Month YYYY>" (and
     "records into" in the limits list), not "through": facts gain `records_partial`
     (`build.records_partial`: the records table was written in its own last month).
     The city page's own "through" line is left for a later change (site-review work).
- Changed areas: report/__main__.py (framing_url), report/movement_map.html (PLACE,
  toPrint), site/city_report.py (bold names, no lazy, `LEADS`/`_finding_first`, `_through`),
  site/build.py (picture check, records_partial), actions/facts.py (records_partial).
  The advocate report (separate branch) reuses these city_report helpers.
- Verification: `make check` (lint, types, 1737+ tests) on the staged tree, run by
  bsc-implementer-4. Browser: a Los Altos map with the template change, opened at 390 px
  with `?view=risk&place=%235%20%C2%B7%20Covington…#lat,lon,18` and printed to Letter:
  paper title "Risky intersections: the model's top corners, Los Altos · #5 · Covington
  Road / South Springer Road"; screen view unchanged (PLACE only touches the print title);
  a shared crash link has no `place`, so its title is as before.
- Tests: test_movement_page (two: print title, framing URL), test_commands (framing URL
  starts `?place=`), test_site (picture stop / no-browser build), test_actions (no lazy
  pictures, finding wording, records into).
- Settled decisions (do not re-report): bold via `<strong>`; "into" decided by the
  records table's write month (no download date is recorded); the LA `prints:` list is
  not changed here (waits for the site-review work on config/los_altos.yaml).
- Known limitations: records_partial relies on the summary table's mtime; a copied
  folder that loses mtimes reads "through".

## Verdict, corner-print-title-1, round 1

Changes required for corner-print-title-1, round 1.

- __CPT-01 (confirmed, blocking)__ — `src/bike_safety_ca/site/build.py:344`. The code compares the latest records month with the mtime of either summary, including a summary that ends earlier. With an area summary ending in November 2024 and written December 2, and a city summary ending in October 2024 and written November 5, a synthetic report says “Records into November 2024” in both the heading and the limits. The area summary determines the displayed month, so its December write date calls for “through.” The partial-month check should use the write date of a table that supplies the displayed month.

Verification covered 537 passing tests in `test_actions.py`, `test_movement_page.py`, `test_commands.py`, and `test_site.py`, plus the synthetic reproduction for CPT-01.

Please include a standalone `Tree: <hash>` line for the next round. This handoff lacks that line, which the merge guard uses to verify an accepted snapshot.

## Handoff, round 2

Snapshot: /tmp/bsc-review/corner-print-title-r2

- CPT-01: `records_partial` now asks only a summary table whose own `last` is the
  records' last month; an earlier-ending table's write date says nothing. Test
  `test_only_the_table_reaching_the_last_month_says_it_is_partial` (your case: area to
  November written December 2, city to October written November 5 reads "through").
- Checks: make lint, make typecheck, tests/test_actions.py, test_site.py,
  test_commands.py, test_movement_page.py.
Tree: `1f0eab7f3d7f63f48314331d13058aad62276b2b` (the staged tree, this file included before this line was added)

## Verdict, corner-print-title-1, round 2

Accepted for corner-print-title-1, round 2.

- __CPT-01 resolved.__ The partial-month check uses the write date of a summary that reaches the displayed month. The original synthetic example now reads “through November 2024” in the report heading and limits. Setting the November summary's own write date to November changes both to “into November 2024.”

All 538 tests in `test_actions.py`, `test_movement_page.py`, `test_commands.py`, and `test_site.py` passed on the snapshot. The staged diff matches the snapshot, and the round records a Tree line the merge guard can read.
