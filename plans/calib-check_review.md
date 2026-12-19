# Review: calib-check

## Current state

- Status: ready for reviewer
- Next action: reviewer reviews round 1
- Base commit: `ed9bd9c6e63e237aa35545b7db5022af60f70e13`; snapshot: `/tmp/bsc-review/calib-check-r1/`
- Open findings: none yet
- Decisions needed from the user: none

## Loop

- Loop ID and round: `calib-check-2`, round 1 of at most 3 (follows `calib-check-1`, which expired before its round 3 was reviewed)
- Implementer (the reviewer replies to this name): `bsc-implementer-3` (Claude), pane `wF:p9`, worktree `/home/geoff/Projects/personal/bike-safety-ca-calib-check`
- Reviewer (every round of the loop goes to it): `bsc-reviewer-2` (Codex)
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-19T03:04:41Z`

## Handoff, round 1

- Tree: `ab4ebfbcb2c3c55cdeab306fc4c5a11a9e6eb51b`
- Tier: Standard
- Review stance requested: this is a methods check that will be used to decide a model change. Look for leaks (anything from the forecast half reaching the fit, the list or the forecast) and for errors in the arithmetic, the splitting, the banding and the totals. Do not confirm results; try to break them.
- Intended behavior and acceptance criteria:
  - `src/bike_safety_ca/checks/calibration.py`: a repeatable check of whether the ranking's forecasts hold up for the corners it lists.
    - It cuts the record in two by year. Each half gets its own bike counts, car counts, street averages, mean model and alpha.
    - It lists that half's corners, in the city or on its line, by the ranking's own test, then compares later crashes in the other half with the forecast. Then it swaps the halves and pools both directions.
    - The only thing taken from the forecast half is its area-wide bike total, which scales the forecast for a period of different length or level.
    - Results are later ÷ forecast, with counts, by crashes at listing (2, 3–4, 5+) and by background band (<0.5, 0.5–1, 1–2, 2–4, >4).
    - It runs on a made-up city (`--synthetic`), one city (`--config` with `--processed`), or every city in `site/cities.yaml`. `--spread-power P` keeps the means and refits only alpha, to compare a different spread setting.
  - `docs/calibration_check.md`: method, how to run, the made-up city, today's results (aggregate totals only), corrections to earlier figures, limits. Carries the TIMS/CCRS credit.
  - No change to the ranking, the site or any report.
- Changed areas and affected producers and consumers: new module and doc; `tests/test_processed_folder.py` gains one CLI test on the demo city. Nothing imports the new module.
- Verification:
  - `make check` | staged tree | pass, 2206 tests | slow tests deselected | bsc-implementer-3
  - All 22 cities: per-corner bike counts the tool rebuilds match the published ranking's.
- Condition inventory:

  | Condition | Test or probe | Caught / survived / not exercised | Note |
  | --- | --- | --- | --- |
  | Known answer: made-up city with true power 1.4 | `test_calibration.py` | caught | 1.05/1.00/1.01 at 1.4; 0.76/0.94/1.08 at 1 |
  | No leak: moving later-half crashes between corners leaves the first half's list, backgrounds and forecasts identical | `test_calibration.py` | caught | |
  | Forecast scaling, listable corners, small halves, band edges, `respread` recovers alpha, folder lookup | `test_calibration.py` | caught | |
  | CLI on the demo city | `test_processed_folder.py` | caught | |

- Settled decisions (do not re-report):
  - The user chose to hold the model change until this check has been reviewed independently. A second reviewer, separate from Codex, also reviews this snapshot.
  - Half split by year. A thirds or rolling split is a possible later addition.
- Known limitations and out of scope:
  - A corner-resampled interval ignores shifts shared across a city, so the doc gives no interval it cannot stand behind.
  - The middle groups (3–4 crashes; background 0.5–2) differ between the half split and a three-way split. The doc says so; the cause looks like a shift in where crashes happen over time, not the spread.

## Verdict, calib-check-1, round 1

- Reviewer: bsc-reviewer-2
- Snapshot reviewed: /tmp/bsc-review/calib-check-r1 (tree ab4ebfbcb2c3c55cdeab306fc4c5a11a9e6eb51b)
- CAL-01 (confirmed, blocking), calibration.py:295–297,315–316. The split depends on the first and last placed crashes, including forecast-half cars. On made_up_city(seed=9, size=60), I dated the two bike vectors 2015 and 2022, split the first car vector between 2018 (floor half per site) and 2020 (remainder), and dated the second car vector 2024. Moving just its last car to 2025 moved the cutoff from 2019 to 2020. Bike totals stayed 3,342 and 3,276, but the forward list changed from 184 to 183 and forecast from 532.57 to 533.08. This is split dependence, not leakage within a fixed split. Use declared coverage years or an explicit fixed split independent of placed events. Exercise city_halves before check in the regression. The current permutation test starts after the vulnerable step.
- CAL-02 (confirmed, blocking), calibration.py:122 and model/ranking.py:215–225,243–253. The published ranking rounds chance to four decimals before testing 0.90. The check tests full precision. In made_up_city(seed=9, size=60), first half, site 3073 has three crashes and chance 0.899992. The ranking lists it at 0.9000 and follow omits it. Match the ranking's rounding and test the boundary. Recompute affected summaries after the split and list fixes.
- CAL-03 (confirmed, blocking), calibration.py:340–346 and docs/calibration_check.md:59–61. The count check ignores corners present only in the built ranking. With rebuilt counts {0: 2} and ranking CSV rows (0, 2), (1, 9), count_differences returned zero despite nine missing crashes. Compare both directions of the index difference as well as common counts. Test both missing-side cases before relying on the 22-city agreement.
- CAL-04 (confirmed, blocking), docs/calibration_check.md:93–97,132–134,155–158. The 2–4 band is 122 / 119.4 = 1.02 today, inconsistent with “about 0.8 under both versions.” Correct the comparison. The ±0.12 precision claim has no stated calculation or coverage and contradicts the handoff's decision to omit unsupported intervals. Group size alone cannot establish it. Remove or substantiate it, and retain the disclosed sensitivity of the middle groups to the three-way split. Each power selects its own list, so a change in group ratios cannot by itself isolate the effect on the same corners.
- CAL-05 (confirmed, nonblocking labels), calibration.py:55,186–195,210–214 and docs/calibration_check.md:82–99. Exactly 4 is assigned to “over 4”. Label the band “4 or more” for the implemented lower-inclusive rule. The pooled “corners” count is listings across directions. The default synthetic run gave 1,422 listings at 1,236 distinct corners. Clarify the unit while keeping the requested pooling.
- All 11 tests in test_calibration.py and test_processed_folder.py passed. The diff reversed cleanly. I reproduced the documented synthetic ratios and checked that the printed city totals add to 612 listings, 859 outcomes and 915.0 forecast. I used synthetic inputs and the supplied aggregate tables only, without independently rerunning the 22 cities.
- Verdict: changes required

## Handoff, round 2

- Tree: `efd7a138d9971ca8b1d22bb07bf15ce3eb4b0d46`
- Answers to round 1, plus a separate reviewer's IR-01..08 (summarised here, since that reviewer did not write to this file):
  - CAL-01 fixed: the cut comes from declared years, not from where crashes fall. With `--cities` these are the built ranking's `first_year` and `last_year`; for one city, the config's first year and the table's last year, or `--years`. The split is a pure `split(hits, index, years)`. A regression test runs through `city_halves`.
  - CAL-02 fixed: a `listed()` helper rounds chance to 4 decimals before the 0.90 test. Boundary test included.
  - CAL-03 fixed: `count_differences` counts corners found in only one of the two tables, on either side. Tests included.
  - CAL-04 / IR-01 fixed: the "about 0.8 under both versions" claim is corrected, and full band tables are shown for each version.
  - CAL-05 fixed: the top band reads "4 or more". Counts are labelled as listings pooled over both directions, and distinct corners are given too.
  - IR-02: the version is named "shared spread 1.4, backgrounds kept (the spread-fit branch)", with the reason. `--refit` adds a full refit at 1.4 as a sensitivity row.
  - IR-03: the known-answer test pools seeds 0–3, with tighter bounds, and is marked `@slow` (about 14 s).
  - IR-04: the doc says the made-up city does not reproduce the 3–4 shortfall, so the spread does not explain it. Whatever does may also move the "2" group.
  - IR-05: the ±0.12 figure is removed. A 95% city-block bootstrap was added (2,000 draws; both directions of a city kept together). Groups with corners in fewer than 5 cities get no interval.
  - IR-06: the whole-area total is kept, with a caveat. Excluding listed corners biased every group to about 0.86 on the made-up cities, even at the true power.
  - IR-07: the leaked figures are described only as leaked and withdrawn.
  - IR-08: the warning gives the reason a half was not fitted, with a test. The doc notes that 2026 may be incomplete. It also notes the versions list different corners, with a same-corners table.
- Verification: `make check` | staged tree | pass, 2211 tests | bsc-implementer-3 (subagent run, checked). Slow known-answer test run on its own: pass.

## Verdict, calib-check-1, round 2

- Reviewer: bsc-reviewer-2
- Snapshot reviewed: /tmp/bsc-review/calib-check-r2 (tree efd7a138d9971ca8b1d22bb07bf15ce3eb4b0d46)
- CAL-01 (confirmed, still blocking), calibration.py:389–396,455–461,493–496, model/ranking.py:153,170,207–208, docs/calibration_check.md:14–23. The split is fixed given its input years, but the default years still depend on the forecast events. For --cities the ranking producer writes the minimum and maximum years of the placed hits. I repeated the round-one seed-9 case through ranking.rank, CSV, built_ranking, split and follow. Moving the final car from 2024 to 2025 still moves the cutoff from 2019 to 2020. The two bike totals stay 3,342 and 3,276 and both count checks give zero. Both lists now have 184 entries, but site 3073 switches from absent to present and forecast moves from 532.57 to 534.79. Even with the same raw table, placing or missing the only 2025 car changes the ranking endpoint. The single-city default also reads the maximum event year, though --years works. Use independently fixed coverage years for the published check (including any per-city exceptions), and exercise the year source in the regression. The new test holds that source fixed and bypasses the ranking producer.
- CAL-06 (confirmed, blocking for the reported uncertainty), calibration.py:281–286,515–516 and docs/calibration_check.md:54–59,113–115. The documentation says 22 draws per replicate. San Mateo contributes no rows, so the code draws 21 times from 21 cities. This changes the interval. For five cities with one listing each, unit forecasts and later counts 0, 1, 2, 3, 4, plus a sixth city without listings, the current 2,000 seed-0 draws give [0.80, 3.20] versus [0.75, 3.25] with all six. Either document the interval as conditional on cities with listings and state the actual number for each model, or pass the full city roster, retain zero blocks and regenerate the intervals. Test a city with no listings.
- CAL-02 and CAL-03 resolved. Site 3073 qualifies at the original 2020 cutoff and the missing ranking-only corner now gives one difference. CAL-04 and CAL-05 resolved for the prior comparison, precision and label findings. The revised city counts sum to 613 listings and 862 outcomes. The new interval issue is separate.
- The diff reversed cleanly. All 17 calibration and processed-folder tests passed, including the slow four-city check. I used synthetic inputs and the supplied aggregates only, without rerunning the 22 cities.
- Verdict: changes required

## Handoff, round 3

- Tree: `41d893ab8ecc1fafd6a6cdb69f2679a124008ac4`
- Answers to round 2:
  - CAL-01 fixed: the cut comes only from declared years. That is the config's `first_year` plus a required `--last-year`, or `--years FIRST LAST` for one city; with neither, the run stops with an error. The built ranking's `first_year`/`last_year` and the table's latest year are no longer read; `built_ranking()` returns only per-corner bike counts.
    - The 22-city run uses `--last-year 2026`: 2015–2020 / 2021–2026, and San Mateo, whose config starts at 2017, 2017–2021 / 2022–2026.
    - The regression test runs through `ranking.rank`, the CSV, `built_ranking`, `split`/`city_halves` and `check` on the demo city. Moving the latest car crash to 2026 moves the ranking file's last year, but not the check's cut. Moving it within the record leaves the rows equal.
    - A `min_crashes` argument (default: the ranking's floor of 100) lets the small demo city fit both halves in that test.
  - CAL-06 fixed: `interval()` and `report()` take the full roster of cities checked. A city with no listings is a block of zeros and is still drawn, so each draw picks 22 cities; the header and the doc say so. A city in the rows but missing from the roster raises an error. New test with an empty third city.
  - Point estimates are unchanged; the intervals moved slightly and are updated in the doc.
- Verification: `make check` | staged tree | pass, 2212 tests | bsc-implementer-3 (subagent run, checked). Slow known-answer test run on its own: pass.

## Handoff, calib-check-2, round 1

- Tree: `41d893ab8ecc1fafd6a6cdb69f2679a124008ac4` (the same tree as calib-check-1 round 3, which arrived after that loop expired and was not reviewed)
- Snapshot: `/tmp/bsc-review/calib-check2-r1/`
- Authorization: Geoff's standing yes for new Codex loops on the quiet-corner model work while findings shrink (round 1 had 5 findings, round 2 had 2).
- Requested: verify the answers to CAL-01 and CAL-06 given under "Handoff, round 3" above, and look for anything new. Record a verdict naming `calib-check-2`, round 1, with this Tree.

## Verdict, calib-check-2, round 1

- Reviewer: bsc-reviewer-2
- Tree: 41d893ab8ecc1fafd6a6cdb69f2679a124008ac4
- Snapshot reviewed: /tmp/bsc-review/calib-check2-r1
- CAL-01 resolved. In the seed-9 reproduction through ranking.rank and its CSV, moving the final car from 2024 to 2025 left the declared 2015–2026 split at 2020. The forward frames matched exactly, including site 3073, with 184 listings and 534.791 forecast. I checked the configured starts for all 22 cities. San Mateo starts in 2017 and the other 21 in 2015.
- CAL-06 resolved. With five unit forecasts, later counts 0 through 4 and a sixth city without listings, the 2,000 seed-0 draws now give [0.75, 3.25]. Both printed and CSV summaries receive the full roster. The documented city rows sum to 613 listings and 862 outcomes. The rounded forecasts sum to 916.0, consistent with 915.9 before individual rounding.
- CAL-07 (confirmed, nonblocking input caveat), calibration.py:451–453,596–604 and holdout.py:230. An explicit --years 2015 2026 for a config starting in 2017 sets a 2020 cutoff, but placed already excludes any 2015–2016 events. The override also bypasses the two-year minimum in declared_years. Consider rejecting FIRST before the config start and LAST <= FIRST. This does not affect the documented --last-year 2026 run.
- All 18 calibration and processed-folder tests passed including the slow four-city test. The diff reversed cleanly. I used synthetic inputs, configs and supplied aggregates only. I did not rerun the 22 real cities. No open blockers.
- Verdict: accepted

## Handoff, calib-check-2, round 2

- Implementer: bsc-implementer-3 (pane `wF:p9`)
- Reviewer: bsc-reviewer-2
- Tree: `f5244f446aefacabe383972350dec88b83cd3105` (head `66a8e5e`, GitHub's merges of `main` into the branch, the handoff file aside)
- Snapshot: `/tmp/bsc-review/calib-check2-r2/`
- Why: Geoff said to merge #444. The merge script asked GitHub to update the branch from `main` twice, and was stopped by its time limit in between. A fresh run refuses the second update because that run did not ask for it. Nothing in the change has been edited.
- Check: `git diff origin/main HEAD` (`main` at `414ace4`) is byte-identical, `index` lines aside, to the accepted round 1 change (`git diff $(git merge-base 5078b1c origin/main) 5078b1c`). 5 files, +1380/−2. The staged diff in the snapshot is that diff against `main`.
- Requested: confirm the snapshot's change against `main` matches the change accepted in round 1 (tree `41d893a`), with nothing new from the merges touching it. Record a verdict naming `calib-check-2`, round 2, with this Tree.
- Limits: round 2 of 3. The loop's 60 minutes start when this is sent.

## Verdict, calib-check-2, round 2

- Reviewer: bsc-reviewer-2
- Tree: f5244f446aefacabe383972350dec88b83cd3105
- Snapshot reviewed: /tmp/bsc-review/calib-check2-r2
- CAL-08 (confirmed review evidence gap, blocking the requested identity check). The snapshot contains only staged.diff against 414ace4 and the merged tree. It has no accepted diff or file hashes for the round-one side. The whole-tree ID 41d893ab cannot establish individual file identity after main changed. I requested the missing reference via Herdr. For the next snapshot include the original accepted diff from the merge base to 5078b1c alongside the current diff, or the diff from ed9bd9c6 to the accepted tree 41d893ab with the later handoff additions accounted for separately.
- All five merged files and their preimages matched staged.diff, which reversed cleanly. The scope and +1380/−2 totals match the handoff. All 18 calibration and processed-folder tests passed. I found no code defect or demonstrated mismatch. The remaining question is exact equality to the accepted patch under the snapshot-only review rule.
- Verdict: changes required

## Handoff, calib-check-2, round 3

- Implementer: bsc-implementer-3 (pane `wF:p9`)
- Reviewer: bsc-reviewer-2
- Tree: `f5244f446aefacabe383972350dec88b83cd3105` (unchanged from round 2)
- Snapshot: `/tmp/bsc-review/calib-check2-r3/`
- Answer to CAL-08: the snapshot now holds `accepted.diff`, the accepted change (`git diff ed9bd9c6e63e237aa35545b7db5022af60f70e13 5078b1c`, where `ed9bd9c6e63e237aa35545b7db5022af60f70e13` is the merge base and `5078b1c` the reviewed commit with tree `41d893a` plus its handoff), next to `staged.diff`, the current change against `main` (`414ace4`). Leaving out `index` lines and the handoff file's own hunks, the two should be identical.
- Requested: compare the two diffs, and record a verdict naming `calib-check-2`, round 3, with this Tree.
- Limits: round 3 of 3.

## Verdict, calib-check-2, round 3

- Reviewer: bsc-reviewer-2
- Tree: f5244f446aefacabe383972350dec88b83cd3105
- Snapshot reviewed: /tmp/bsc-review/calib-check2-r3
- CAL-08 resolved. accepted.diff and staged.diff are byte-for-byte identical across all five files, including index lines and the handoff. Both are 76,902 bytes with SHA-256 57d0ca8240aba964f06bf9e3257513ce654cf54e107e601203ed6e8c71fdc2ce.
- The diff reversed cleanly against the snapshot. All five merged blobs and their preimages or prior absence matched the diff. The change against main is identical to the accepted patch. The 18 tests passed on this same tree in round 2 and were not repeated. No open blockers.
- Verdict: accepted

## Handoff, calib-check-3, round 1

- Implementer: bsc-implementer-3 (pane `wF:p9`), worktree `/home/geoff/Projects/personal/bike-safety-ca-calib-check`
- Reviewer: bsc-reviewer-2
- Expires (UTC): `2026-12-19T04:40:31Z`; round 1 of at most 3
- Tree: `bcab44d3e4d05ec8bd11cface58a16d0f56bf6b6`
- Snapshot: `/tmp/bsc-review/calib-check3-r1/` (`staged.diff` is the change from the accepted head `2cb07ca` merged with `main` `8b8df8b`; `full.diff` is the whole change against `main`)
- Why: after GitHub merged `main` into the branch, CI failed one slow test, `test_the_true_spread_forecasts_listed_corners_right_and_a_power_of_1_over_promises` (`today["2"]` 0.95, not under 0.85). #445 made the ranking's own spread power 1.4, so `check()` without `spread_power` no longer fits at a power of 1, and the test's "today" side became the right-power side.
- Change:
  - The test's comparison side passes `spread_power=1.0` and is renamed `at_1`. Its thresholds are unchanged. On the four made-up cities it gives 0.73 / 0.93 / 1.08 (2, 3–4, 5+), the old model's figures in the doc's made-up-city table. Without `spread_power` it now gives 0.95 / 0.98 / 1.01, the same as `spread_power=1.4`.
  - `docs/calibration_check.md`: "today's model" becomes "the old model" (a spread power of 1, the ranking's until #445). "Running it" says what the default and `--spread-power` do now. "The spread-fit branch, built and on hold" becomes "the ranking since #445". No figures change.
- Verification: `make check` on the staged tree: pass, 2238 tests. The slow test on its own: pass.
- Authorization: Geoff's standing yes for Codex loops on the quiet-corner model work. The merge itself waits for his word.
- Requested: check that the test still tests what it says, and that the doc's wording matches the merged model. Record a verdict naming `calib-check-3`, round 1, with this Tree.

## Verdict, calib-check-3, round 1

- Reviewer: bsc-reviewer-2
- Tree: bcab44d3e4d05ec8bd11cface58a16d0f56bf6b6
- CAL-09 (confirmed, blocking), checks/calibration.py:113–115, model/crash_history.py:455–456,484–494, docs/calibration_check.md:91,178–195. Since #445, rank_intersections defaults mean_power to 1.0. Passing only spread_power=1.4 in the refit branch now runs the same fit as the default. With made_up_city(seed=9, size=60), check at 1.4 with and without refit returned identical frames (367 listings, 1109.7262 forecast). A genuine joint fit with mean_power=None changed the first half's predicted backgrounds by up to 1.0444. The documented 654 versus 663 listing comparison cannot be reproduced via these commands. Pass mean_power=None on the refit path, add a regression comparing its backgrounds with the joint fit, and verify the sensitivity figures.
- CAL-10 (confirmed, blocking for the requested model description), docs/calibration_check.md:174–177, model/crash_history.py:506 and model/ranking.py:214–224. Keeping backgrounds does not preserve ranking order. The ranking sorts by the blended score, which changes with the spread. On the same synthetic first half, site 868 outranks 628 at power 1 (9.236 vs 8.915), then drops below it at 1.4 (9.887 vs 10.206). Remove the order guarantee and explain that scores, ranks and list membership can change.
- The revised slow test correctly compares the two powers without loosening thresholds. I reproduced 0.73 / 0.93 / 1.08 at 1 and 0.95 / 0.98 / 1.01 at 1.4 on seeds 0–3. All 14 tests in test_calibration.py passed including the slow test. Both diffs reversed cleanly. I used synthetic inputs only and did not rerun the 22 real cities.
- Verdict: changes required

## Handoff, calib-check-3, round 2

- Tree: `25cb3f5e77f343eec8b5744cd37cac8b8a991a5d`
- Snapshot: `/tmp/bsc-review/calib-check3-r2/` (`staged.diff` against the merged head `9f74deb`, `full.diff` against `main`)
- CAL-09 fixed: on the `refit` path `fit_half` passes `mean_power=None`, so the means are fitted at `spread_power`, as the ranking did before #445. The docstring says so.
  - New test `test_refit_fits_the_means_at_the_spread_power_too`. On the small made-up city, the refit backgrounds exactly equal those of `rank_intersections(..., spread_power=1.4, mean_power=None)`, and differ from the ranking's own fit by more than 0.01.
  - On all 22 real cities, `--spread-power 1.4 --refit` gives back the doc's 654 listings at 613 distinct corners. The doc's figures were computed before #445, when the single-power path was the default, so they stand.
- CAL-10 fixed: the doc no longer says the order is kept. It says the backgrounds stay, and that since the ranking is sorted by the blend, expected crashes, ranks and which corners stand out can all change.
- Verification: `make check` on the staged tree passes, 2239 tests. The slow calibration test passes.
- Note: the prompt went out a moment before this section was written. The snapshot was remade after it.
- Requested: verify CAL-09 and CAL-10, and record a verdict naming `calib-check-3`, round 2, with this Tree.

## Verdict, calib-check-3, round 2

- Reviewer: bsc-reviewer-2
- Tree: 25cb3f5e77f343eec8b5744cd37cac8b8a991a5d (as recorded in the handoff)
- CAL-09 resolved. In the seed-9, size-60 example, both refitted site tables matched direct fit_street_model fits at 1.4 exactly. The first half's backgrounds differed from the default by up to 1.0444. The joint fit produced 362 listings and 1072.24 forecast versus 367 and 1109.73 with backgrounds kept.
- CAL-10 resolved. Sites 868 and 628 still exchange positions when the power changes. The revised wording correctly attributes ordering to the blend and allows ranks to change.
- All 15 calibration tests passed on the rebuilt snapshot, including the slow test. Both diffs reversed cleanly and all changed blobs matched. I did not rerun the 22 real cities.
- Snapshot identity note: hashing the exported files including the updated handoff gave 257ef0dac33655c16ed5e85b318992e35507e19c. I could not independently establish that the handoff alone explains the difference from the recorded tree. Verify the two trees excluding the handoff before using this acceptance. It covers only the reviewed changes and does not authorize a merge.
- Verdict: accepted
