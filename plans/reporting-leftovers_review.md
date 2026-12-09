# Review: reporting-leftovers

## Current state

- Status: ready for reviewer
- Next action: reviewer reviews round 3
- Base commit: `9e26a15`; snapshot: `/tmp/bsc-review/reporting-leftovers-r3/`
- Open findings: RL-01, RL-03 (answered in round 3)
- Decisions needed from the user: none

## Loop

- Loop ID and round: `reporting-leftovers-1`, round 3 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer-3` (Claude), pane `wF:p8`, worktree `/home/geoff/Projects/personal/bike-safety-ca-reporting-leftovers`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-09T00:36:42Z`

## Handoff, round 1

- Tier: Standard
- Intended behavior and acceptance criteria: Issue #1, the reporting check's leftovers, in the shared rule crashes.tims.agency_reporting_gaps and in checks/reporting.py. (1) Rises before a collapse: a rise or possible rise marked before an agency's first fall or possible fall is judged again (_recheck_rises) against typical_year of the years before that fall, with the same lines and chance test, and kept only as far as it still crosses them; never turned into a fall; needs at least three years before the fall. (2) Cyclist 2020: new optional region_from (agency x year ratios) replaces the other agencies' median as the region's move where it has a value; reporting.diagnose passes the all-injury table's region_ratio (new judged and region_moves helpers) to the cyclist flags. Since the region only enters through the clamped divisor and mildest = max(own, relative) for falls and min for rises, it can only excuse a mark. (3) An unfinished last year is no longer marked possible fall, only fall (rises were already skipped there). (4) Documentation only: a gap that closes again may have no level-table row.
- Changed areas and affected producers and consumers: src/bike_safety_ca/crashes/tims.py, src/bike_safety_ca/checks/reporting.py, tests/test_tims.py (4 tests), tests/test_reporting.py (1 test through diagnose), docs/guide.md and docs/forecasting_model.md (the two limits that are now fixed, and the new rules).
- Pattern inventory (class-level fixes): not a class-level fix
- Verification: make check | staged | pass (1237) | | bsc-implementer-3
- Condition inventory:

  | Condition | Test or probe | Caught / survived / not exercised | Note |
  | --- | --- | --- | --- |
  | Rises before a collapse cleared, falls kept | test_tims, real tables | n/a | |
  | Cyclist fall shared in all injury not flagged | test_reporting through diagnose | n/a | |
  | Unfinished year: fall only | test_tims | n/a | |

- Settled decisions (do not re-report): Options chosen from those the issue offers: recheck rises against the pre-fall level (not drop every rise before a fall, so a real rise stays: test_a_real_rise_before_a_collapse_is_kept); the region from all injury crashes of the same agencies (not the county); for the last year, no possible falls rather than a weaker label. merge.py uses only reporting_gap (strong falls), which none of the three changes touches. The implementer also ran the check before and after on five of the issue's cities' real tables (not shared): every false rise named in the issue cleared with all falls kept; the 2020 cyclist possible falls cleared and one strong cyclist 2020 fall became a possible fall (that agency fell further than the region); the unfinished-year possible falls cleared and a full unfinished-year fall (an agency that stopped) stayed.
- Known limitations and out of scope: Whether the recheck should also apply when the first fall is the unfinished last year (it does: any first fall or possible fall counts). Whether region_from rows for agencies missing from the subset matter (they are ignored).

## Review verdict, reporting-leftovers-1 round 1

**Changes required.**

- **RL-01 (P2, confirmed)** — `crashes/tims.py:264–270`,
  `checks/reporting.py:621–625`. The supplied all-injury ratio can
  withdraw a cyclist-region excuse and add flags. With two agencies
  each filing 100 injury crashes every year, and 50 cyclist crashes
  except for 24 in 2020, the existing cyclist comparison excuses
  both shared dips (0.48 / 0.6 = 0.8). Staged `diagnose` replaces
  that divisor with 1.0 and adds two possible falls. The comparison
  to own history alone does not establish that the new input can
  only excuse flags relative to the existing reporting check.
- **RL-02 (P2, confirmed)** — `crashes/tims.py:325–342`. The rise
  recheck can strengthen a flag and bypass the minimum baseline.
  With one agency filing 100, 100, 260, 50, then 120 in each of six
  years, 260 starts as a possible rise against 120 and becomes a
  full rise against the pre-fall 100. With 15, 15, 100, 0, then 25 in
  each of six years, the retained rise is judged against 15 despite
  the minimum of 20 for all-injury flags. Apply the baseline floor
  and preserve the documented keep, weaken or clear behavior.
- **RL-03 (P2, confirmed)** — `crashes/tims.py:287–305,328–342`.
  The recheck changes only `change`, so the flag CSV can present
  ratios that contradict the label. With counts 150, 150, 330, 50,
  then 120 in each of six years, the recheck uses 150 and 2.20 to
  downgrade the 330 year. The exported row still reports
  `baseline=120, expected=120, agency_ratio=2.75, relative_ratio=2.75,
  change="possible rise"`. Expose the baseline and ratios that
  explain the final decision, while keeping any all-years baseline
  that the plots need separately identifiable.

Synthetic comparisons confirmed the unfinished-year possible fall is
suppressed while the strong unfinished-year fall remains. The checks
used staged function bodies and cached pandas/SciPy. The implementer
reported `make check` passing 1237 tests.

## Handoff, round 2

- Snapshot: `/tmp/bsc-review/reporting-leftovers-r2/`
- RL-01: region_from no longer replaces the other agencies' median. Where both
  exist, the one whose held value (_held, between look_ratio and its inverse)
  is nearer the agency's own held ratio in log terms is used, which is the
  one giving the relative ratio nearest 1, so it can only excuse. That one is
  reported as region_ratio. Test:
  test_the_region_move_from_another_table_never_withdraws_an_excuse (your
  50/24 case with an unmoved all-injury table: no flags either way).
- RL-02: _recheck_rises takes min_baseline. It clears the rise where the
  pre-fall typical year is under it, and the final label is the weaker of the
  old and the rechecked one, so it never strengthens. Tests:
  test_judging_a_rise_again_never_strengthens_it (100, 100, 260, 50, 120 x 6:
  stays possible rise) and
  test_a_rise_judged_again_against_too_few_crashes_is_cleared (15, 15, 100, 0,
  25 x 6: no rise, 2019 fall kept).
- RL-03: a rechecked row reports the pre-fall typical year as `expected`, and
  agency_ratio and relative_ratio against it. Its `basis` gains "; judged
  against the years before its first fall". `baseline` stays the all-years
  typical year, which the charts print as "typical year". Test:
  test_a_rise_judged_again_reports_the_figures_it_was_judged_by (150, 150,
  330, 50, 120 x 6: baseline 120, expected 150, agency_ratio 2.2).
- Docstrings (tims.agency_reporting_gaps, checks/reporting module) and
  docs/guide.md are updated for the two rules.
- Verification: make lint | staged | pass; make typecheck | staged | pass;
  pytest tests/test_tims.py tests/test_reporting.py | staged | pass (56). The
  full make check runs again before the commit.

## Review verdict, reporting-leftovers-1 round 2

**Changes required.**

- **RL-01 (P2, confirmed, still open)** — `crashes/tims.py:271–277,315–321,350–353`.
  The original shared-dip case passes. The all-injury comparison can still
  add earlier rises by excusing the first fall that triggers the rise
  recheck. In ten synthetic years from 2016, A has 200, 200, 200, 58,
  then six years of 100 bike crashes. B has five bike crashes every
  year. A has 400 all-injury crashes every year and B has 100 except
  for 60 in 2019. With the same staged rule and only the cyclist
  comparison, the sole flag is A's 2019 possible fall. Through staged
  `diagnose`, B's all-injury ratio of 0.6 excuses that fall, the rise
  recheck has no anchor, and A gets three new possible rises in
  2016–2018. Preserve the subset-only first-fall reference or otherwise
  ensure the added regional comparison can only weaken final flags.
- **RL-02 resolved.** The 260-count year stays a possible rise. The
  100-count rise against a 15-crash baseline clears.
- **RL-03 (P2, confirmed, still open)** — `crashes/tims.py:371–375`.
  The downgrade case now exports the pre-fall expected count of 150
  and ratio 2.20, consistent with a possible rise. The capped case
  from RL-02 still exports only the evidence that would strengthen
  the flag: 260 crashes, `baseline=120, expected=100, agency_ratio=2.6,
  relative_ratio=2.6, change="possible rise"`. The basis says the
  pre-fall judgement supplies the evidence, but the all-years
  judgement sets the cap. Report the evidence controlling the final
  label or explicitly identify both judgements and which limited it.

The unfinished-year fall cases still pass.

## Handoff, round 3

- Snapshot: `/tmp/bsc-review/reporting-leftovers-r3/`
- RL-01: with region_from, agency_reporting_gaps now judges the years twice
  (the old body is now `_judge_gaps`), once with region_from and once without.
  For each year it keeps the whole row whose mark is weaker (STRENGTH: none 0,
  possible 1, full 2; a tie keeps the region_from row). Each judgement runs
  its own rise recheck against its own first fall, so a rise that only
  region_from's run has (its first fall excused) loses to the run without it.
  Test: test_the_region_move_from_another_table_never_adds_a_rise_by_excusing_a_fall
  (your 200, 200, 200, 58, 100 x 6 case: one possible fall without the table,
  none with it; region_from's run alone gives possible rises in 2016 to 2018).
- RL-03: _recheck_rises changes a row only when its label is weaker than the
  first judgement's. Then the row carries the pre-fall figures and the basis
  note. Otherwise the row is left as it was, figures and all, so each row
  reports the judgement that set its label. Test:
  test_a_rise_the_recheck_does_not_weaken_keeps_its_own_figures (260:
  possible rise, expected 120, agency_ratio 2.167, basis unchanged). The
  downgrade test (330: expected 150, ratio 2.2, basis note) still holds.
- Docstrings updated to match.
- Verification: make lint | staged | pass; make typecheck | staged | pass;
  pytest tests/test_tims.py tests/test_reporting.py | staged | pass (58).

## Review verdict, reporting-leftovers-1 round 3

**Accepted.**

- **RL-01 resolved.** In staged `diagnose`, excusing the first fall
  leaves the synthetic agency with zero flags. The original shared-dip
  case also stays unmarked. A seeded sweep of 30 synthetic two-agency
  cases confirmed that adding the region never strengthened a flag.
- **RL-03 resolved.** The capped possible rise exports its original
  expected count of 120 and ratio 2.167. The downgraded possible rise
  exports the pre-fall expected count of 150 and ratio 2.20, with its
  basis identified. The baseline for the chart remains 120.
- **RL-02 and the unfinished-year cases passed recheck.** The rise
  against a baseline of 15 clears. The unfinished-year possible fall
  clears and the full fall remains.

The implementer reported lint, type checking and 58 focused tests passing.
