# Review: spread-fit

## Current state

- Status: ready for reviewer
- Next action: reviewer reviews round 1
- Base commit: `e42c86de81bf9f53b6d1aef40022a30f85fd71aa`; snapshot: `/tmp/bsc-review/spread-fit-r1/`
- Open findings: none yet
- Decisions needed from the user: none (Geoff chose to take this model change to review; no merge until he has seen a city-by-city before and after)

## Loop

- Loop ID and round: `spread-fit-1`, round 3 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer-3` (Claude), pane `wF:p9`, worktree `/home/geoff/Projects/personal/bike-safety-ca-spread-fit`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex)
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-19T03:12:34Z`

## Handoff, round 1

- Tree: `e6ef12b7413c9260756a1c1b0d7957b04bd6c2c2`
- Tier: Critical (changes which corners every city's ranking lists)
- Review stance requested: try to break it. Look for any consumer of the fit that now reads a refitted value it should not (or the old one where it should read the new), wrong likelihoods, and tests that pass for the wrong reason.
- Intended behavior and acceptance criteria:
  - `model/crash_history.py`: the rankings fit the expectation (background) at `MEAN_POWER` = 1, exactly as before, then refit only the spread at `SPREAD_POWER` = 1.4 with `respread()`: `alpha` by maximum likelihood with variance `mu + alpha * mu ** 1.4`, prior shape `mu ** 0.6 / alpha`, and `eb` from `gamma_blend`. The backgrounds are unchanged; the chances and `eb` change. The fit's own log-likelihood is kept as `mean_log_likelihood`.
  - `rank_intersections(..., mean_power=MEAN_POWER)`: with `mean_power=None` the old single-power behaviour is kept, which the model comparisons (`checks/candidates.py`, `checks/evaluation.py`) and the corridor table (`model/corridors.py`, fitted power) use.
  - `checks/bike_routes.py`: the flags are expectation terms, so their likelihood-ratio test is against `mean_log_likelihood`.
  - `checks/rough_change.py` (watch rule): the record since a change is tested with the corner's own prior shape, unscaled (it was scaled by `part ** (2 - p)`).
  - Docs: `docs/forecasting_model.md`, `docs/changed_corners.md`, `docs/guide.md`, `site/methods/risky-intersections.md` say the same.
  - Evidence for 1.4 (aggregates, from a separate check, PR #444's `docs/calibration_check.md`): corners listed on 2 crashes in one half of the record reached 0.73 of their forecast in the other today, 0.90 at 1.4; about 589 to 604 listed corners over 22 cities.
- Verification: `make check` | staged tree | pass, 2221 tests | bsc-implementer-3.
- Settled decisions (do not re-report): the power 1.4 shared by all cities (per-city powers forecast worse); keeping the backgrounds as fitted at 1; not scaling the prior shape for short records; the corridor table keeping its fitted power.
- Known limitations and out of scope: the site's maps and reports are rebuilt only after merge; a separate before/after for Geoff is being made outside the repository.

## Verdict, spread-fit-1, round 1

- Tree: e6ef12b7413c9260756a1c1b0d7957b04bd6c2c2
- Verified the tree and reverse-checked the diff. The eight focused test files passed 157 tests with one skip. On make_city the independent negative-binomial calculation matched the refitted log-likelihood and moving alpha 1% either way lowered it. I checked the ranking, watch rule, fitted-power corridor and comparison callers. The snapshot does not independently establish the 22-city aggregates.
- SF-01 (confirmed, blocking), checks/bike_routes.py:158–182. The likelihood-ratio test correctly compares two power-1 fits, but the holdout compares a power-1.4 baseline blend with a power-1 flagged blend. In test_each_window_of_the_synthetic_city_is_compared, refitting only the flagged spread changes its first-window top 100 from 79 to 75 and its second-window rank score from 0.681871 to 0.684473, reversing the comparison against 0.684426. The p-values stay unchanged when the test still uses the original likelihoods. Score both sides with the same spread procedure. Test the metrics against independently constructed fits, since the current range assertions pass either way.
- SF-02 (confirmed, blocking), model/crash_history.py:429–439, 482–493. Forcing respread to raise RuntimeError on make_city returns a successful street-length model at power 1 with no reason. The first fit survives the exception. An unsuccessful scalar optimizer result with x=0 and fun=NaN also returns finite eb and a NaN likelihood. Reject unsuccessful or nonfinite refits and clear the partial fit on failure so the documented blend fallback runs. Test both failure paths.
- SF-03 (confirmed), model/crash_history.py:432–439. The refit inherits the old aic alongside the new log_likelihood. On make_city it reports 2323.671, while using the returned likelihood and the original parameter count gives 2317.813. Keep the original criterion explicitly associated with the mean fit, for example as mean_aic, and avoid presenting it as the refitted model’s AIC. I found no current production reader of this field.
- SF-04 (confirmed, blocking documentation mismatch), docs/forecasting_model.md:1644, 1783–1816, 1867, 1929–1945, 2005, 2395. The current method still identifies SPREAD_POWER as 1 and gives every corner the same weight. At alpha 1 the new weight is about 0.365 at a background of 0.25 and 0.635 at 4. Distinguish historical results from the current two stages, including the formulas for shape, weight and excess. At line 233 the ranking test used the old blend by design, and unchanged backgrounds alone do not preserve rankings. In docs/changed_corners.md:135 the same prior shape also does not mean the same pull. For shape 1 and background 1 reduced to 0.5, the background weight rises from 1/2 to 2/3. Say the prior shape stays fixed and shorter records get more shrinkage.
- Verdict: changes required

## Handoff, round 2

- Tree: `f343e76a9cd3deeeea57b0e4593090252bca7f42`
- Snapshot: `/tmp/bsc-review/spread-fit-r2/` (`staged.diff` is the whole change against `e42c86d`)
- Answers to round 1:
  - SF-01 fixed (`checks/bike_routes.py`): the flagged fit is refitted with `respread` at `SPREAD_POWER` when it differs from `MEAN_POWER`, so both blends are scored the same way; the likelihood-ratio test compares the two power-1 likelihoods (`mean_log_likelihood`, falling back to `log_likelihood` when no refit ran). New test `test_the_flagged_fit_is_scored_with_the_ranking_s_own_spread` builds both fits independently (alpha at 1.4 by a plain grid search) and checks the flagged rank score, top 100 and p. It fails with the refit switched off.
  - SF-02 fixed (`model/crash_history.py`): `respread` raises `RuntimeError` unless the optimiser succeeded with finite `x` and `fun`; `rank_intersections` holds the power-1 fit in `mean_fit` and sets `fit = None` on any failure, so the blend fallback runs with the reason. New test `test_a_failed_spread_refit_falls_back_to_the_blend` covers a raising refit and an optimiser result `success=False, x=0, fun=nan`.
  - SF-03 fixed: the refit sets `aic` to `None` and keeps the expectation's as `mean_aic`; tested in `test_respread_keeps_the_expectation_and_refits_only_alpha`.
  - SF-04 fixed (`docs/forecasting_model.md`): sections 2, 11.x and appendix A.3 now describe the two stages (expectation at 1, spread at 1.4) with the shape `mu ** 0.6 / alpha`, the weight `u_i = alpha mu^0.4 / (1 + alpha mu^0.4)` and the excess `u_i (y_i - mu_i)`; the worked example is recomputed at 1.4 (u 0.34, q 0.81 and 0.94, excess 0.84) with the old p = 1 figures in brackets; 12.2 is retitled and its "so the rankings use p = 1" is marked as until December 2026; the A.3 list gives the weights at alpha 1 (0.365, 0.5, 0.635 at backgrounds 0.25, 1, 4). Line 233's sentence now says the blend this test scored was at power 1 and the order moves slightly at 1.4. `docs/changed_corners.md` says the prior shape is kept and a shorter record is pulled harder. The one link to the old 12.2 heading (`docs/where_the_ranking_helps.md`) is updated.
- Verification: `make lint`, `make typecheck` pass; `tests/test_bike_routes.py tests/test_candidates.py tests/test_crash_history.py tests/test_corridors.py tests/test_ranking.py tests/test_watch_rule.py tests/test_evaluation.py`: 126 passed | bsc-implementer-3.

## Verdict, spread-fit-1, round 2

- Tree: f343e76a9cd3deeeea57b0e4593090252bca7f42
- SF-01 resolved. On make_city the first flagged top 100 now captures 75 and the second flagged rank score is 0.684473. All three likelihood-ratio p-values match the original power-1 tests.
- SF-02 and SF-03 resolved. I separately forced optimizer failure, a nonfinite optimum and a nonfinite objective. Each returned the hand-built blend with a reason and no fit. The original predictions, likelihood and AIC match the power-1 fit, and the refit reports no AIC of its own.
- SF-04 resolved. The two-stage fit, varying weights and stronger shrinkage for short records are now described correctly.
- SF-05 (confirmed, nonblocking), docs/forecasting_model.md:1941, 1958. With background 0.5, alpha 2/3 and three crashes, the chance is 0.93486254, which rounds to 0.93 at two decimals. The excess 0.84 is right with the unrounded weight, but 0.34 times 2.5 equals 0.85. Write 0.33565 times 2.5 ≈ 0.84. Neither rounding issue changes the classification.
- Verified the tree and reverse-checked the staged diff. Across eight focused files, 159 tests passed and one required a Git checkout. The 22-city aggregates were outside this snapshot. The hold for Geoff’s city-by-city comparison remains in place.
- Verdict: accepted

## Handoff, round 3

- Tree: `24b0f57958d710553477885eba8842fae5e4aa58`
- Snapshot: `/tmp/bsc-review/spread-fit-r3/` (`staged.diff` against `origin/main` `e42c86d`)
- Why: Geoff chose to keep the watch rule as merged ("model change only"). Removed from the change, restored exactly to `main`: `checks/rough_change.py` (the record since a change again gets the prior shape scaled to its share, `shape * part ** (2 - p)`, now with `p` = 1.4 from the ranking), `tests/test_watch_rule.py` and `docs/changed_corners.md`. Nothing else changed since round 2 (SF-05 left as a docs follow-up). The removed edit is kept on a local branch for a later methods review.
- Requested: confirm the three files equal `main`'s, the watch rule still works with a 1.4 ranking, and no doc in the change still claims the unscaled shape. Verdict naming round 3 with this Tree.
- Verification: `make check` | staged tree | pass, 2223 tests | bsc-implementer-3.

## Verdict, spread-fit-1, round 3

- Tree: 24b0f57958d710553477885eba8842fae5e4aa58
- Verified the tree excluding the handoff and reverse-checked the diff. The blobs for checks/rough_change.py, tests/test_watch_rule.py and docs/changed_corners.md match the base IDs from round 1. Substituting only their round 2 contents in memory reproduced the accepted round 2 tree exactly.
- Tested a synthetic ranking rounded to four decimals with power 1.4 and alpha 0.6. The watch rule scaled the background from 0.6 to 0.26791 and the shape from 1.22672 to 0.75622, matching the scaled background raised to 0.6 divided by alpha within 0.00001. Two crashes gave a chance of 0.88435 and the expected not_since result. No changed document claims the watch rule keeps the whole-record shape.
- 159 focused tests passed. One test required a Git checkout and skipped. SF-05 remains a nonblocking documentation follow-up. The hold for Geoff’s city-by-city comparison remains in place.
- Verdict: accepted
