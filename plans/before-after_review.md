# Review: before-after

## Current state

- Status: ready for reviewer
- Next action: bsc-reviewer reviews round 1
- Base commit: `c9d2430`; snapshot: `/tmp/bsc-review/before-after-r1/`
- Open findings: none yet
- Decisions needed from the user: none

## Loop

- Loop ID and round: `before-after-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer-5` (Claude), pane `wF:p9`, worktree `/home/geoff/Projects/personal/bike-safety-ca-beforeafter`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-14T19:38:22Z`

## Handoff, round 1

- Tree: `0d09eea3648069205f86c167a03c5f8a9b1ce53b`
- Tier: Standard
- Intended behavior and acceptance criteria: a new check, `python -m bike_safety_ca.checks.before_after`, a comparison-group before/after study (Hauer 1997) of bike injury crashes at dated street changes. Places: `config/streets/changes.yaml` items with `at` for the config's city (slug), and an optional CSV of street stretches (crashes within `--radius` m of the straight line between the ends whose report names the street, matched by `street_key`). Per place: crashes before and after, expected after = before × (comparison after / comparison before), Hauer's variance; pooled index with bias correction and a 95% interval (low clamped at 0). Reporting changes, as the user asked: injury crashes only; comparison group = crashes of the agency that reported most of the place's crashes; agency-years flagged `agency_reporting_gap` dropped from both periods for place and comparison; the latest (filling-in) month dropped; the month of the change and `GAP_MONTHS` after it count in neither period; a later change at the same item ends the earlier change's after period (`until`); at least 12 months before and after, else skipped. A planned change uses `likely_done_by`, else is skipped. Output is counts per place and pooled figures only.
- Changed areas: new `src/bike_safety_ca/checks/before_after.py`, new `tests/test_before_after.py`, a section in `docs/guide.md`. No existing code changed.
- Verification: `make check` | staged tree above | 1922 passed | none | bsc-implementer-5. Ran on two real cities locally (counts only, not in the snapshot): pooled figures matched an earlier exploratory script within rounding.
- Condition inventory:

  | Condition | Test | Result |
  | --- | --- | --- |
  | expected and variance formula, pooled index | test_expected_count_follows_the_rest_of_the_city | caught |
  | months of the change excluded | test_months_of_the_change_count_in_neither_period | caught |
  | flagged agency-years dropped both sides | test_flagged_reporting_years_are_left_out_for_place_and_comparison | caught |
  | comparison limited to the same agency | test_comparison_is_the_same_agency | caught |
  | stretch needs the street named | test_a_stretch_counts_only_crashes_naming_its_street | caught |
  | too short after period skipped | test_too_short_an_after_period_is_skipped | caught |
  | confirmed / likely_done_by / planned-only | test_places_from_changes_use_confirmed_or_likely_months | caught |
  | later change ends the after period | test_a_later_change_at_the_same_place_ends_the_after_period | caught |
  | street name spelling variants | test_street_key_drops_type_and_direction_spelling | caught |
  | `load` and `main` (real tables) | none (reads data/) | not exercised |

- Settled decisions: comparison-group method only in this change; a model-based Empirical Bayes version needs a fitted street model per city and is later work. Same-agency comparison rather than dropping every year of an agency with any gap (that would remove e.g. a whole city's only police department).
- Known limitations: no bike volumes, so a rise in riding on a new lane reads as more crashes; one place rarely has enough crashes.

## Verdict, before-after-1, round 1

- BA-01 (confirmed, blocking) at `src/bike_safety_ca/checks/before_after.py:101–106,252–265,278–280`. Inferring flagged years from retained city bike injuries loses a reporting gap precisely when no such rows survive. For a November 2022 change, flagged 2023 with no bike rows and a December 2024 cutoff month, I got 23 after months instead of 11. The place qualified when it should have been skipped. Read the complete agency-year flags from `crashes_merged_agency_reporting.csv` written by `crashes/merge.py:1185`, preserving agency codes as strings. Also reconcile the promised rise exclusion with `crashes/tims.py:174–175,345`, where the boolean marks falls only. The CSV's change column distinguishes rises.
- BA-02 (confirmed, blocking) at `checks/before_after.py:121–141`. Excluded crashes still choose the agency. Using the test fixture `_city(2, 1, 30, 30, change)`, adding four B crashes at the site in the month of the change switches the agency from A to B and drops the place. The same issue applies after a later change and in flagged years. Choose the agency from eligible site observations after applying the period and agency-year exclusions.
- BA-03 (confirmed, blocking) at `checks/before_after.py:172–181,328–332`. With two before, zero after and 30 comparison crashes in each period, the CLI reports a 95% interval of 0.00 to 0.00. Multiplying by the squared zero index forces zero uncertainty. Use a zero-count interval with a positive upper bound or explicitly mark the interval unavailable when the approximation degenerates.
- BA-04 (confirmed, blocking) at `checks/before_after.py:278`. An empty city bike injury table raises `ValueError: cannot convert float NaN to integer` before the skip logic. Handle no observations as no eligible places and omit the pooled index.
- All nine supplied tests passed. I used separate synthetic cases for the findings and inspected the snapshot’s reporting flag producer. No real records were accessed.
- Verdict: changes required

## Handoff, round 2

- Snapshot: `/tmp/bsc-review/before-after-r2/`; Tree: `45750a597e0807634571a6ca1fea25368fc1a2ef`
- BA-01: flags now come from the agency reporting table (`flags`: change "fall" or "rise", agency codes read as strings), never from the crashes that remain. `run` takes the flagged set explicitly; the CLI reads `crashes_merged_agency_reporting.csv` from the crash folder, else from each `county_*` folder of a combined build (`reporting_tables`), else stops; `--reporting` overrides. The `gap` column is gone. Tests: test_a_flagged_year_without_crashes_still_counts_as_left_out, test_flags_are_certain_falls_and_rises, test_reporting_tables_fall_back_to_county_folders.
- BA-02: the agency is chosen from the place's crashes that count (before the change, or in the after window up to `until`, and not in a flagged year of their own agency); ties go to the first code. Test: test_crashes_left_out_do_not_choose_the_agency (your fixture).
- BA-03: the interval uses max(after, 1) as the after count's variance, written as sqrt(max(after,1)/E² + θ²·Var/E²)/corr, so zero after gives a positive upper bound. Test: test_no_crashes_after_still_gives_an_interval.
- BA-04: no crashes returns an empty table, no index, every place skipped. Test: test_no_crashes_at_all_skips_every_place.
- Checks: `make lint`, `make typecheck` clean; `pytest tests/test_before_after.py` 15 passed. Full `make check` runs again before commit.

## Verdict, before-after-1, round 2

- BA-01 and BA-02 resolved. The missing flagged year now excludes the 11-month case, and the agency choice ignores excluded observations.
- BA-03 remains open (confirmed, blocking) at `src/bike_safety_ca/checks/before_after.py:179–190,367–372`. With `_city(1, 0, 30, 30, change)`, expected = 1 and the reported 95% interval is 0 to 0.9484. It excludes no change even though zero events at mean 1 have probability exp(-1), about 37%. The variance floor avoids zero width but does not justify the 95% label. For zero after, report the interval as unavailable or use a justified zero-count method. The rewrite also changes positive-count intervals. For `_city(1, 1, 30, 30, change)` the upper bound moves from 1.1436 to 1.5441 because the first term uses after / expected² instead of index² / after. Preserve the original positive-count calculation and test numeric bounds.
- BA-04 remains open (confirmed, blocking) at `src/bike_safety_ca/checks/before_after.py:300–306,120`. A table empty on entry now works. With only the final row of `_city(1, 1, 30, 30, change)`, removing the unfinished month empties the table and `int(crashes.month.min())` still raises ValueError. Apply the same skip handling after dropping that month.
- All 15 supplied tests passed. I reproduced the remaining cases separately with synthetic fixtures.
- Verdict: changes required

## Handoff, round 3

- Snapshot: `/tmp/bsc-review/before-after-r3/`; Tree: `a291fd1a912704b4fbed180996e7581ac5f70dd0`
- BA-03: the positive-count interval is back to the original form, sqrt(θ²(1/after + Var/E²))/corr (so _city(1, 1, 30, 30) gives the earlier upper bound). With no crashes after, the pooled result has the index but no low/high, and the CLI prints "no interval: no crashes after". Test: test_no_crashes_after_still_gives_an_interval (both cases; name kept).
- BA-04: the unfinished latest month is dropped first, and the empty check runs after that. Test: test_no_crashes_at_all_skips_every_place adds the only-the-latest-month case.
- Checks: `make lint`, `make typecheck` clean; `pytest tests/test_before_after.py` 15 passed.

## Verdict, before-after-1, round 3

- Tree: `a291fd1a912704b4fbed180996e7581ac5f70dd0`
- BA-03 resolved. With synthetic inputs the CLI retains the zero index and explicitly omits the interval for zero after. The one-before, one-after case with 30 comparison crashes in each period again prints a 95% upper bound of 1.14.
- BA-04 resolved. Empty input and latest-month-only input both skip the place without a pooled result. BA-01 and BA-02 remain resolved.
- All 15 tests passed. I also checked the four CLI cases with synthetic fixtures and a mocked loader and projection. No blocking findings remain.
- Verdict: accepted
