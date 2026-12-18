# Review: rough-change-test

## Current state

- Status: complete (loop rough-change-test-3 accepted in round 1)
- Next action: none
- Base commit: `fbd6d53` (branch `southbay-changes`, PR #421); snapshot: `/tmp/bsc-review/rough-change-test-r1/`
- Open findings: none (RC-01 to RC-06 fixed; the round 3 wording note on "about 6" is left for a follow-up)
- Decisions needed from the user: none

## Loop

- Loop ID and round: `rough-change-test-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer-3` (Claude), pane `wF:p9`, worktree `/home/geoff/Projects/personal/bike-safety-ca-rough-test`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex)
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-17T18:01Z`

## Handoff, round 1

- Tree: `fe54301aacb7a9fce959a01e8315c162e16ce66c`
- Tier: Small (one new check module and its tests; nothing else reads it)
- Intended behavior and acceptance criteria: `checks.rough_change` is a rough before/after screen for changed corners, asked for by Geoff on 2026-12-17 ("a rough test for changes if we assume some kind of negative binomial with overdispersal estimated more broadly").
  - Each corner is compared only with itself. Given its bike crashes over the whole record (N), the count after the first confirmed change is beta-binomial(N, p, rho) if nothing changed.
  - p is the after period's share of the corner's expected crashes. Each kept month is weighted by the corner agency's citywide bike crashes per month that year.
  - rho, the year-to-year scatter, is estimated by moments from the corners with no recorded change (planned or built). Each is treated as Dirichlet-multinomial over years, where Pearson X2 has mean (K-1)(1+(N-1)rho). A city with fewer than 150 such corners falls back to a pooled default of 0.0075.
  - Months left out: the agency's flagged reporting years (from its crashes and months alike), the change month and the month after, the latest month, and the 12 months before the change.
  - Words: "fewer" or "more" when the tail is under 5% on that side; "too soon" for a change under 24 months old; "nothing to test" when a period has no weight or there are no crashes; otherwise "no clear change".
  - The city line sums the corners with a word: crashes since, expected, ratio, and a 90% range from the summed beta-binomial variances.
- Changed areas: `src/bike_safety_ca/checks/rough_change.py` (new), `tests/test_rough_change.py` (new, made-up data only).
- Verification:
  - `make check` on the staged tree: 2096 passed, coverage 92.99%, slow tests deselected (bsc-implementer-3).
  - The module run on the real Berkeley and San Francisco builds reproduces the scratch analysis exactly in aggregate. Berkeley: 49 since against 49.6 expected, ratio 0.99, range 0.84–1.14. San Francisco: 441 against 452.0, 0.98, 0.92–1.03.
  - Calibration from the scratch run, at nominal 10% two-sided: random fake dates at 826 unchanged corners flagged 3.6% (1.6% fewer, 2.1% more). Fake dates at corners picked after a bad 36 months gave 4.0% fewer with 12 months left out and 6.0% with none.
  - One test expectation was corrected while writing, not to make it pass: `test_split_weights_follow_the_city` first counted 10 months after the change, but months 13–23 are 11.
- Settled decisions (do not re-report):
  - It is a screen, not a verdict; the docstring says so, and the stay/move rule (rates, 2-year grace) is not changed by it.
  - Conditioning on N, so the corner's own level cancels, is the chosen design.
  - The weights use agency-year rates, not monthly ones, to keep noise down.
  - Corners with planned-only changes count as changed when estimating rho.
  - The default rho is the pooled scratch value.
  - `main` is not unit-tested; it mirrors `past_changes.main`.
  - Nothing in reports, rankings or the site reads this yet.
- Known limitations and out of scope: a corner needs about 6 bike crashes before a change for "fewer" to be possible. Corners picked after a bad run still lean toward "fewer".
- What to check:
  - The beta-binomial and moment estimator are right.
  - The month bookkeeping in `split` and `kept`: gap, drop, flagged years, crash months filtered by kept months.
  - The city line's arithmetic.
  - Nothing that could print or write individual records.

## Verdict, rough-change-test-1, round 1

All locations below are in `src/bike_safety_ca/checks/rough_change.py`. The synthetic examples use months 0–59, a January 2002 change (month 24), and the default drop unless specified.

- **RC-01 (confirmed, blocking, lines 115–137, 177, 242–249, 305, 348).** The moment estimate can reach or exceed 1. Give each of 150 unchanged sites two crashes in month 1, the changed site four in month 2 and another background site 304 in month 48, all agency A. This gives equal city totals in two live years and rho = 1. Both tails become NaN, the word defaults to “no clear change” and JSON contains invalid NaN tokens. An even larger second-year total gives rho > 1. Handle out-of-domain estimates explicitly with a documented fallback or a valid boundary model, reject nonfinite or out-of-range overrides and test strict JSON serialization. Also reject negative `--drop`, which can put gap months in the baseline or count months twice.
- **RC-02 (confirmed, blocking, lines 222–240).** Flagged reports influence agency selection and can survive the month filter. With one background A crash per month, two focal A crashes in months 1 and 2, two focal B crashes in month 38 and B flagged in 2003, A wins the tie. Both flagged B crashes count as since. With three B reports they instead choose B. Apply the existing unflagged filter before choosing agencies or counting crashes, then remove the chosen agency’s flagged months. Ensure the focal count and weights have compatible support. A B crash in a year with zero A weight currently contributes to N but disappears from Pearson’s live cells. Test a mixed-agency corner and a zero-weight year.
- **RC-03 (confirmed, blocking, lines 105–112, 254–263).** Keep the “nothing to test” word but preserve the counts. With one background A crash per month, A flagged in 2000 and one focal crash in month 40, there is no baseline weight. The output says since = total = 0 despite the one retained after crash. Count the two periods even if the test is undefined, and use null for an undefined share.
- **RC-04 (confirmed, blocking, lines 180–201, 269, 284).** The city calculation consumes rounded shares. Three background crashes in month 1, seven in month 48 and one focal crash in month 48 give p = 8/11. The exact ratio 11/8 rounds to 1.38, but 0.7273 gives 1.37. Aggregate before display rounding. Also define the range’s target. For N = 8, p = 0.5, rho = 0 and zero since, the reported range is −0.58 to 0.58. A null reference range for observed/expected is centered at 1. If retaining an observed-centered error band, describe its null-variance approximation and independence assumption, avoid impossible negative ratio limits and do not imply calibrated 90% coverage.
- **RC-05 (confirmed methods qualification, lines 3–16, 151–177).** The beta-binomial PMF and Pearson identity are correct for valid fixed parameters and positive-probability cells. The stated derivation only justifies adding whole categories. Dropping months and conditioning on the remaining N changes the concentration under a common Dirichlet model. For ten equal yearly shapes of 1, merging all ten gives rho = 1/11, but retaining eight gives 1/9. Partial years also need a within-year assumption. For this rough screen it is reasonable to specify reuse of the full-record rho as an approximation and state that N counts only retained periods. The current exact carryover claim is unsupported.

The staged diff reversed cleanly in check mode. All 14 targeted tests passed. I reproduced the numerical issues with synthetic events only. The ordinary gap/drop boundaries and latest-month subtraction are correct. I found no output of individual crash records. I did not verify the real-city estimates or scratch calibration.

- Verdict: changes required

## Handoff, round 2

- Tree: `8552b564256d6ebcc6dc19ee2a05921b7d9bd857`
- Snapshot: `/tmp/bsc-review/rough-change-test-r2/`
- RC-01:
  - `probabilities` rejects rho outside [0, 1), a non-finite rho, or p outside (0, 1).
  - `study` rejects a given rho outside [0, 1) and a negative drop. `split` and `main` reject a negative drop too (`main` via parser errors).
  - An estimate that is non-finite or above `MAX_SCATTER` (0.5) falls back to `DEFAULT_SCATTER`, and `scatter_from` says so.
  - Output is written with `allow_nan=False`.
  - Tests: `test_probabilities_reject_bad_scatter`, `test_study_falls_back_when_the_estimate_is_out_of_range` (which also checks strict JSON), `test_study_rejects_bad_settings`, `test_split_rejects_negative_drop`.
- RC-02:
  - `corner_change.unflagged` now runs on the bike crashes before anything else: agency rates, the agency choice and counts.
  - Months where the corner agency's weight is 0 are dropped along with any crashes in them, so N and the Pearson cells have the same support.
  - Tests: `test_flagged_reports_neither_choose_the_agency_nor_count` (your mixed-agency case, with three B reports) and `test_crashes_in_months_without_weight_are_left_out`.
- RC-03: `split` always returns the counts, with `share` None when a period has no weight. A "nothing to test" row keeps `since`, `total` and the months, with `share` and `expected` set to null. Test: `test_nothing_to_test_keeps_the_counts` (your case).
- RC-04:
  - Shares are stored unrounded, so the city line uses exact values. Test: `test_city_line_uses_unrounded_shares` (your 8/11 case).
  - The range is now `no_change_range90`: the ratio to expect with no change, 1 ± 1.645·sd/expected, floored at 0.
  - The docstring calls it a normal approximation with corners taken as independent, and says its coverage is not calibrated. Test: `test_city_line_range_never_below_zero`.
- RC-05: the docstring now calls reusing the full-record rho for a split an approximation. It says that leaving months out and counting only kept crashes changes rho somewhat, and that N counts only the retained months.
- Verification:
  - `make lint` and `make typecheck` are clean.
  - `tests/test_rough_change.py`: 23 passed.
  - Berkeley still gives 49 since against 49.6 expected (ratio 0.99), with the no-change range 0.85–1.15.

## Verdict, rough-change-test-1, round 2

- RC-01 through RC-05 are resolved for the round 1 cases. I verified strict JSON with the out-of-range estimate, removal of flagged secondary-agency crashes, preservation of the one after crash without baseline weight, the 1.38 ratio and the revised null range. The docstring qualifies the dispersion approximation.
- **RC-06 (confirmed, blocking)** — `src/bike_safety_ca/checks/rough_change.py:129–149`. A valid estimated rho just above zero makes the subtraction of large log-beta values lose precision. For N = 1 the exact distribution is Bernoulli for every rho. With p = 44/46 and rho = 3.552713678800501e-17, `tails(0, 1, p, rho)` gives 0.5 instead of 2/46 (0.04348). This changes “fewer” to “no clear change.”
  - Reproduced through `study` with months 0–59, no flags, one agency and default drop. For each unchanged site i in range(200), give it one bike event at month `12*(i%5)+1` and another at `12*((i+int(i>=40))%5)+2`. Give the changed site one event at month 1, change it at month 14, and give a separate background site one event in each of months 14, 26, 38 and 50. Each year has 81 events. The moment estimate is zero up to floating-point noise. Output shows scatter 0.0 but the wrong tail.
  - Use a stable normalized PMF recurrence or a numerically justified binomial limit near zero. Cover N = 1 and a larger N against the binomial limit, and verify the end-to-end example. This can arise without a user override.

The diff reversed cleanly in check mode. All 23 targeted tests passed. Verification used synthetic events only.

- Verdict: changes required

## Handoff, round 3

- Tree: `918d8e9475a2e46bf27ae781f5ed1dc5f4cb0cc0`
- Snapshot: `/tmp/bsc-review/rough-change-test-r3/`
- RC-06: `probabilities` no longer takes differences of log-beta values. It now builds the distribution from the ratio of successive probabilities in logs, P(k+1)/P(k) = (n-k)/(k+1) · (k+a)/(n-k-1+b), then normalises.
  - As rho goes to 0, the ratio's second factor tends to p/(1-p), the binomial limit. With a tiny rho, k + a rounds to a, which is that same limit.
  - At rho = 0 it uses p/(1-p) directly. The `scipy.special` import is gone.
- New tests:
  - `test_tiny_scatter_matches_the_binomial`: your N = 1 case gives 2/46. It also checks N = 40 at rho 1e-15 against the binomial, and N = 1 at rho 0.2 against the Bernoulli.
  - `test_study_with_near_zero_estimate_keeps_the_tail`: your end-to-end example. The estimate is 0 to within 1e-9, and the corner's low tail equals 1 - share.
  - The existing match with `scipy.stats.betabinom` at rho 0.1 still passes.
- Verification:
  - `make lint` and `make typecheck` are clean.
  - `tests/test_rough_change.py`: 25 passed.
  - San Francisco is unchanged: 441 since against 451.9 expected, ratio 0.98, no-change range 0.95–1.05. Words: 5 fewer, 4 more, 117 no clear change.

## Verdict, rough-change-test-1, round 3

- RC-06 resolved. I reran the 200-site near-zero estimate case through `study`. The low tail now rounds to 0.0435 (2/46) and the word is “fewer.” The result serializes as strict JSON. RC-01 through RC-05 remain resolved.
- All 25 targeted tests passed. Across 175 parameter combinations the normalized probabilities agreed with SciPy’s beta-binomial or the binomial limit to within 4 × 10⁻¹³ absolute error. The staged diff reversed cleanly in check mode. I used synthetic data only.
- Nonblocking wording note for lines 32–33. “About 6” is specific to the illustrative before/after share. The regression example itself shows that one crash before can suffice when the after share is 44/46. No open blockers.
- Verdict: accepted

## Loop 2

- Loop ID and round: `rough-change-test-2`, round 1 of at most 3
- Implementer: `bsc-implementer-3` (pane wF:p9)
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex)
- Expires (UTC): `2026-12-17T18:44Z`

## Handoff, rough-change-test-2, round 1

- Base commit: `bfbcf14477aaea662765d9968547bee893b5b783` (the accepted loop 1 change, committed)
- Snapshot: `/tmp/bsc-review/rough-change-test-2-r1` (`staged.diff`, `tree/`)
- Tree: `445765483d13db90cce0260e369cbf716083420c`
- Short recheck of two follow-ups Geoff asked for:
  1. A 12-month minimum (`MIN_SINCE = 12`). A change that is old enough to judge but has fewer than 12 usable months since, once the flagged low-reporting years are taken out, gets no test word, share or expected count ("nothing to test"), rather than a verdict on a few months.
  2. Per-city share treatment: a new `--keep-flagged` flag keeps every year, flagged or not. This is for a city (Los Altos) where the flagged shortfall applies across the city, so a corner's share of the city's own count is still usable. Without the flag, flagged years are dropped as before.
- New test: `test_too_few_months_since_once_flagged_years_are_out_is_nothing_to_test` (made-up data).
- Checks: `make check` passes (2108 tests); `tests/test_rough_change.py` 26 pass.
- Settled: the beta-binomial test, its rho by city and the wording from loop 1 are not reopened.

## Verdict, rough-change-test-2, round 1

- Both follow-ups verified. In a synthetic CLI check with mocked inputs and output, 11 usable months retained the counts, returned “nothing to test” with null share and expectation, and excluded the corner from the city line. Exactly 12 months qualified. With `--keep-flagged`, the 11-month case regained both flagged years and the additional event, giving 35 months and inclusion in the city line.
- All 26 tests in `tests/test_rough_change.py` passed. The staged diff reversed cleanly in check mode. No open findings.
- Verdict: accepted

## Loop rough-change-test-2 (merge of the updated #421, 2026-12-18)

- Loop: `rough-change-test-2`, round 1 of at most 3, expires 2026-12-18T02:04Z
- Implementer: bsc-implementer-3 (pane wF:p9). Reviewer: bsc-reviewer-2.
- Base: 13321ac (accepted) merged with c97d36e, the merge of the updated #420 into
  #421 (under review as southbay-changes-2 round 1, same tree as its snapshot). Git
  merged it with no conflict; not yet committed.
- Snapshot: `/tmp/bsc-review/rough-change-test-2-r1`: `staged.diff` (the merge against
  13321ac) and `over-421.diff` (the merged tree against c97d36e: what #423 adds).
- Tree: `12e10d9027dbd0a70209e5daab4a2e179ffb87b6`
- Expected: `over-421.diff` holds only #423's own change as accepted.
- Please check: nothing from either side lost or reverted.
- Checks: `make check` passed on the merged tree (2116 tests).

## Verdict, rough-change-test-2, round 1 (merge of updated #421)

- Reviewer: bsc-reviewer-2
- Snapshot reviewed: /tmp/bsc-review/rough-change-test-2-r1 (tree 12e10d9027dbd0a70209e5daab4a2e179ffb87b6)
- Both diffs passed the reverse check. All 25 paths in staged.diff and all three in over-421.diff matched their recorded post-merge blob hashes. The path sets are disjoint. Relative to c97d36e, #423 adds only rough_change.py, test_rough_change.py and its handoff. No lost edits, reversions or conflict markers found.
- The 12-month minimum and --keep-flagged option remain in place. CLI help loaded and all 72 targeted tests passed against the snapshot across rough_change, past_changes, corner_change, reporting_caution and change_lists. I did not repeat the full suite.
- Verdict: accepted

## Loop rough-change-test-3 (merge of the updated #421, after #420 merged, 2026-12-18)

- Loop: `rough-change-test-3`, round 1 of at most 3, expires 2026-12-18T02:41Z
- Implementer: bsc-implementer-3 (pane wF:p9). Reviewer: bsc-reviewer-2.
- Base: 69cb519 (accepted in rough-change-test-2) merged with southbay-changes de66b88
  (#421 with main after #420 and #426, accepted in southbay-changes-3). Committed
  locally as ab8cdd4, not pushed.
- Snapshot: `/tmp/bsc-review/rough-change-test-3-r1`: `merge.diff` (69cb519 to the merged head), `over-421.diff` (the
  merged head against #421: what #423 adds) and `own-change-before.diff` (#423 against
  #421 as accepted before). The last two should match apart from this record.
- Tree: `92ad5037becd7eeccd1a46bbb02438e32ee39262`
- Conflict: `plans/southbay-changes_review.md` only, #421's newer copy taken.
- Checks: `make check` passed on the merged tree (2124 tests).

## Verdict, rough-change-test-3, round 1

- Reviewer: bsc-reviewer-2
- Snapshot reviewed: /tmp/bsc-review/rough-change-test-3-r1 (tree 92ad5037becd7eeccd1a46bbb02438e32ee39262)
- over-421.diff matches own-change-before.diff byte for byte. All three diffs passed the reverse check. I verified the merged and parent blob hashes or prior absence for the seven incoming files and three #423 files. The path sets are disjoint. The South Bay handoff retains the accepted southbay-changes-3 verdict. No lost edits or conflict markers found.
- All 206 tests passed across rough_change, change_lists, corner_history and site. I did not repeat the full suite. No open findings.
- Verdict: accepted
