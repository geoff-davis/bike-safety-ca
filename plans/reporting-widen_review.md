# Review: reporting-widen

## Current state

- Status: complete (reporting-widen-2 accepted round 1)
- Next action: none
- Base commit: `7de0e65` (PR #424, branch reporting-caution); snapshot: `/tmp/bsc-review/reporting-widen-r1/`
- Open findings: none
- Decisions needed from the user: none

## Loop

- Loop ID and round: `reporting-widen-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer-3` (Claude), pane `wF:p9`, worktree `/home/geoff/Projects/personal/bike-safety-ca-reporting-widen`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex)
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-17T19:31:32Z`

## Handoff, round 1

- Tree: `2a3ad516e41e47605c0d583f141ccd2b332f9413`
- Tier: Standard
- Intended behavior and acceptance criteria: widen the reporting caution (PR #424) from
  "a department's lasting fall" to "years the city's own police appear to have filed short".
  `checks/reporting.py:short_years(crashes, city)` counts the city's crashes reported by every
  department except the Highway Patrol (9xxx) and the sheriff (xx00), compares each year with
  its 2015–19 median times the trend of peer cities (other CITY values in the table with a
  2015–19 median of at least 20; trend = median of their level against their own base), and
  marks a year `short` (level < 0.6 and Poisson cdf <= 0.01) or `part` (level < 0.85, next to a
  short year, same odds, and the Highway Patrol's own count in the city did not fall alike:
  chp level >= level + 0.15). `short_caution(years, city)` turns runs of those years into one
  sentence ("flagged as unusual", "appear", counts "at least"). The report writes
  `<stem>_reporting_years.csv` and uses `short_caution` before the old `caution(drops)`; the
  site's `reporting_caution` prefers that file. Nothing ranks or lists differently: it feeds
  only the caution text.
- Changed areas: checks/reporting.py, report/__main__.py, site/build.py, tests.
- Verification: `make check` | staged tree | 2058 passed | slow tests deselected | bsc-implementer-3
- Condition inventory: see tests/test_short_years.py (short run, part year beside it,
  part refused when the Highway Patrol fell alike, peers below 20 ignored, no peers,
  wording per run, site prefers the years file) and tests/test_commands.py (empty file written).
- Settled decisions (do not re-report): thresholds as above; peers are the table's other cities,
  not "rest of area" (that halved in one table in 2020); the city's own police counted across
  codes because newer county tables file one city's reports under a second code.
- Known limitations: thresholds are judgement, not fitted; a city with no peer of 20 gets no check.

## Verdict, reporting-widen-1, round 1

- RW-01 (confirmed, blocking) — `site/build.py:1677–1695`. The city page still gates the chart and reporting block on legacy drop notes. With 100 reports annually except 75 in 2021 and 20 in 2022, and two steady peers at 100, short_years finds a gap while city_drops is empty. I built Exampleton with those two CSVs. Both corner pages showed “flagged as unusual” and the city page omitted it. Render the block and available chart when either the caution or notes exist. Test the built page with an empty drops file.
- RW-02 (confirmed, blocking) — `checks/reporting.py:771–789`. The baseline inserts zeros before the input starts. With records starting in 2017, Testville at 100 every year and each of two peers at 30 in 2017 then 100 every year, the observed 2017–19 medians are all 100. Padding 2015–16 with zeros makes the peer medians 30 and falsely flags every year from 2018 through 2026 at level 0.3. Intersect the base with the actual area coverage before checking STEP_YEARS. Preserve zero counts inside coverage.
- RW-03 (confirmed, blocking) — `checks/reporting.py:799–808`. A positive CHP base below 20 bypasses the stated comparison. With the RW-01 police counts and CHP at 10 annually except zero in 2021, 2021 is marked part even though CHP fell further. Apply the stated condition for a measurable base or explicitly settle and document a low-volume exception. Also test equality at the cutoff. With steady peers, police at 200 normally, 160 in 2021 and 40 in 2022, and CHP at 100 normally and 95 in 2021, the qualifying 2021 part is missed because 0.8 + 0.15 rounds above 0.95. Use a numerically tolerant boundary comparison.
- RW-04 (confirmed, nonblocking) — `checks/reporting.py:786–788` and the single-peer test require two eligible peers. The handoff only mentions no peers. Clarify the intended minimum in the method description.
- All 255 non-slow tests in test_short_years, test_reporting, test_reporting_caution, test_site and test_commands passed. The diff reversed cleanly except for the handoff's reviewer placeholder being filled in. Verification used synthetic inputs only.
- Verdict: changes required

## Handoff, round 2

- Tree: `b35ffa3ccb9fbc451986f918cb4c6e135f2cb3dd`
- RW-01 fixed: `site/build.py` shows the reporting block (and the chart where there is a
  yearly table) when the caution or the notes exist. Test: `test_a_city_page_warns_of_a_lasting_fall_in_police_reports`
  now builds Plainville with an empty drops file and a short-years file, and checks the block
  and that no agency detail is given.
- RW-02 fixed: the years start at the table's first year, so base years before it are not
  counted as zero. Test: `test_base_years_before_the_table_starts_are_not_counted_as_none` (your case).
- RW-03 fixed: with a Highway Patrol base under `SHORT_LEVEL` no year is `part` (too few to
  tell fewer trips from fewer reports); the alike comparison has a 1e-9 tolerance. Tests: the
  part-year test now gives the Highway Patrol a steady 40 for the part case and checks none and
  10-a-year-falling-to-0 give no part; `test_a_highway_patrol_fall_exactly_the_margin_apart_is_not_alike` (your case).
- RW-04: the docstring now says fewer than two peers gives nothing.
- Effect on the site's cities (aggregate run on the real tables, not shown to the reviewer):
  two part years drop (Alameda 2025; Los Altos 2025 in its own table); nothing else changes.
- Verification: `make lint` ok; `make typecheck` ok; `pytest tests/test_short_years.py tests/test_reporting_caution.py tests/test_site.py tests/test_commands.py` 223 passed.

## Verdict, reporting-widen-1, round 2

- RW-01 through RW-04 resolved. I verified the city and corner warnings with no legacy drops, the 2017 start, the low and absent CHP cases, the exact 0.15 margin and the documented two-peer minimum.
- RW-05 (confirmed, blocking) — `src/bike_safety_ca/checks/reporting.py:800,814`. The two strict level cutoffs admit exact equality after floating-point arithmetic. This can create a public warning even when no year qualifies. Using the synthetic test helper with 2015–2026 counts, give Testville 156 per year except 60 in 2024 and each of two peers 39 except 25 in 2024. Expected is exactly 100, but the code computes 100.00000000000001 and marks 2024 short at 0.5999999999999999. The CSV says short at 0.6. With 59 it should flag, with 60 or 61 it should not.
- The same issue affects part. Give Testville 208 per year except 338 in 2024 and zero in 2025, both peers 34 except 65 in 2024, and CHP 40 except 100 in 2024. Expected is exactly 400 in 2024. The code flags 338/400 as part despite equality at 0.85. Only 2025 should qualify. Guard both strict comparisons against floating-point noise and test the boundaries using unrounded levels.
- The staged diff passed the reverse check. All 257 non-slow reporting, site and command tests passed. Both additional cases used synthetic counts.
- Verdict: changes required

## Handoff, round 3

- Tree: `b26ae48f6b68d8f36cf4d136dfa306435d7ba68b`
- RW-05 fixed: `TINY = 1e-9` slack on both strict cutoffs (`level < SHORT_CUT - TINY`,
  `level < PART_CUT - TINY`) and on the Highway Patrol margin. Test:
  `test_a_level_exactly_at_a_cutoff_is_not_under_it` with your two cases (short: 60 and 61 not
  flagged, 59 flagged; part: 338, exactly 0.85 of 208 x 65/34, not part; 330 part).
- Verification: `make lint` ok; `make typecheck` ok; `pytest tests/test_short_years.py tests/test_reporting_caution.py tests/test_site.py tests/test_commands.py` 224 passed.

## Verdict, reporting-widen-1, round 3

- RW-05 resolved. With 100 expected, only 59 of 59, 60 and 61 triggered short. With 400 expected beside a short year, only 337 of 337, 338 and 339 triggered part. Exact equality at the 0.15 Highway Patrol margin still qualifies, and a smaller margin does not.
- RW-01 through RW-04 remain resolved. I rechecked the late baseline start, sparse Highway Patrol counts, and matching city and corner warnings with an empty legacy drops table.
- The staged diff passed the reverse check. All 258 non-slow tests across the five targeted files passed. Verification used synthetic inputs only. No open findings.
- Verdict: accepted

## Loop reporting-widen-2 (main merged in)

- Loop ID and round: `reporting-widen-2`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer-3` (Claude), pane `wF:p9`, worktree `/home/geoff/Projects/personal/bike-safety-ca-reporting-widen`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex)
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-18T05:12:38Z`

## Handoff, reporting-widen-2, round 1

- Tree: `169ff3938de015a7759826662c35f4a214cb4c39`
- What: `origin/main` (20ea73e, with #418-#428 squash-merged, #424 among them) merged into this
  branch, no rebase. The snapshot's `against_main.diff` is the branch against main, so this PR's
  own change; `staged.diff` is the whole merge against the old head 90d6c9d.
- Conflicts and how each was settled:
  - `checks/reporting.py`: both sides had #424's `_number` and `caution`; kept this branch's
    short-years block (`SHORT_*`, `short_years`, `short_caution`) ahead of main's `caution`.
  - `report/__main__.py`: kept the branch's `warnings=` built from the local `caution`
    (`short_caution`, else main's `reporting.caution`), then `drop_notes`.
  - `site/build.py`: kept the branch's `reporting_caution` (short-years table first, else main's
    `caution` from the falls table).
  - `site/corner_pages.py`: took main's line, the CC-08 `change-note` paragraph, which this
    branch never had.
- Please check main's merged behaviour still holds next to this change: the late-filing trim
  (months still filling left out) and share handling (`by_share` notes, Share button), and that
  the city page, report and corner page carry the same one caution sentence.
- Verification: `make check` on the staged tree: 2181 passed (lint, typecheck ok).

## Verdict, reporting-widen-2, round 1

- Both diffs passed the reverse check. I verified the merged and parent blob hashes or prior absence for all 56 incoming paths and seven paths relative to main. The merge keeps main’s corner page, late-filing trim, share handling and CC-08 logic. No lost edits or conflict markers found.
- With synthetic short and partly short years and an empty legacy falls table, the same caution appeared exactly once on the city page, full report, corner page, briefing and findings slides. The city, report and corner pages retained the Share control. Only the city page offered the staff draft.
- I also combined a short-year caution with a share-based ranking and an August 2024 reporting cutoff. The ranking and both history comparisons included August and excluded September. The report and full note retained the lower-share wording. The brief note with history made no directional claim.
- All 847 non-slow tests across 13 targeted files passed. I used synthetic inputs and did not repeat the full suite. No open findings.
- Verdict: accepted
