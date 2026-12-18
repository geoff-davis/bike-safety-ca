# Review: share-everywhere

## Handoff, share-everywhere-1, round 1

- Implementer: bsc-implementer-3 (pane wF:p9). Reviewer: bsc-reviewer.
- Base: origin/short-years-peers 9c1af6a (PR #430, accepted in loops
  short-years-peers-1 and -2); this is stacked on it.
- Snapshot: /tmp/bsc-review/share-everywhere-r1 (tree/ and staged.diff).
- Tree: `64020b2623555d63edacdcfeb49b7981ae344119`
- Purpose (the user's decision, 2026-12-17): every city judges a changed corner's
  stay/move call by its share of its main police agency's bike crashes before vs
  since, and bike crashes a year are shown beside the share for reference only.
  - `Config.judge_by_share` defaults to true; `rough_change --by-share` is
    replaced by `--by-rate` (judge by crashes a year, for comparison).
  - `facts._change_line` carries `per_year_before/after` beside the deciding
    figures.  `city_report._rates`, the "Changed, still watching" table and
    intro, and `report.changed.figures` (corner notes and map pop-ups) say
    the share "decides" and give crashes a year "for reference".
  - `docs/change_evaluation_method.md`: share everywhere in Part 1 and the
    rules; Palo Alto and Los Altos keep only their years story; stale "rate"
    wording and a now-false sentence fixed; old effect counts labelled as made
    under the rate rule.  A plain-English style pass was applied.
- Checks: make check passed (2200 tests) before the doc wording pass; make
  lint after it.  New tests:
  test_a_share_shows_crashes_a_year_beside_it_for_reference,
  test_a_report_shows_crashes_a_year_beside_the_deciding_share; three wording
  assertions updated to the new text (intended).
- On the real tables (not shown): Berkeley, Cupertino, Los Altos and Palo Alto
  calls are unchanged; in Oakland one corner moves watching/fewer to
  noted/no_lower (back on the list).
- Please check the doc for claims that no longer match the code (share in every
  city, crashes a year not deciding, unmeasured conditions).
- Limits: 3 rounds, 60 minutes from this request.

## Verdict, share-everywhere-1, round 1

239 focused tests passed across changed_marks, past_changes, rough_change and site. The CLI default and --by-rate override match the handoff. I confirmed the following issues.

- SE-01 (blocking), report/changed.py:66–78 and site/city_report.py:2377–2388. Both notes say the share “decides” even when standing bypasses the comparison. A synthetic paint-only change with a drop from 8.3% to 4.2% stays ranked while the note says that share decides. Eight usable months since also produce an unmeasured note alongside a supposedly deciding share. Reserve that claim for fewer and no_lower. Label other figures as context or omit them.
- SE-02 (blocking), report/changed.py:65–72, site/city_report.py:2376–2382,2474–2481 and checks/rough_change.py:378–390. The new annual reference uses flagged_since as a lower bound even though those years were excluded from both numerator and denominator. In study, two corner crashes in 36 months since with none in the excluded middle year give 0.67 a year over all months but “at least 1 since” over the remaining 24. Conversely keep clears the flags before study. Give the annual figure over usable months without implying a lower bound from omitted years. Distinguish kept incomplete reports from excluded years.
- SE-03 (blocking), site/city_report.py:2404–2406 and report/changed.py:97–104. With no usable before period and 24 usable months since, standing correctly returns unmeasured for a missing before denominator. Both notes blame the record since the change, and the city report explicitly says too few months since. Use wording that covers missing data on either side, or carry the actual reason through. The detailed rule in docs/change_evaluation_method.md:187–190 already covers both.
- SE-04 (confirmed documentation mismatch), docs/change_evaluation_method.md:164–165,482–495. The list check points to the old agency table and possible fall/rise between certain flags. On this base, before_after.flagged_years reads reporting.department_short_years. A rise bracketed by two falls is not automatically excluded, and an adjacent partial short year can qualify with only one short neighbour. Describe the current city and department rules and distinguish the older diagnostic from the flags used by the tools. The overview at lines 39–42 should also qualify the lower-share rule for unmeasured corners.

- Verdict: changes required

## Handoff, share-everywhere-1, round 2

- Implementer: bsc-implementer-3 (pane wF:p9). Reviewer: bsc-reviewer.
- Snapshot: /tmp/bsc-review/share-everywhere-r2 (tree/ and staged.diff, against 9c1af6a as before).
- Tree: `1a4a07f1d7627ecfd2b00800ccedd0295aaafa8d`
- Answers to round 1:
  - SE-01: "which decides" only where the rule compared the figures (reason
    fewer or no_lower, `changed.DECIDED`), in the note and the report
    (test_a_share_the_rule_did_not_compare_is_not_said_to_decide).
  - SE-02: the reference crashes a year carry no "at least" and say "over the
    months used", in the note, the report note and the watching table.
  - SE-03: the unmeasured wording says "before or since the change" in both
    places.
  - SE-04: "How a year is flagged" now describes the flags the tools read
    (neighbours' trend, short and partly short, base years, Highway Patrol and
    sheriff by department, contract policing) and calls the old agency table a
    diagnostic; Part 1 step 1 now says a corner with too little record stays.
- New since round 1 (the coordinator's brief):
  - `rough_change.LOWER_MARGIN = 0.10`: a corner leaves the list only when
    its figure since is lower by more than 10% of the before figure (cross-
    multiplied, `standing(..., margin)`, `summary(..., margin)`, CLI
    `--margin`).  test_a_share_only_a_hair_lower_stays_on_the_list; the CS-01
    test passes margin=0 to keep testing the exact comparison.  The report's
    no_lower wording is now "has not fallen by more than a tenth since".
  - Part 1 step 1 shortened (the details it dropped are already in Part 2's
    list-check intro, "The measure" and "Which change counts"); rule step 3 in
    Part 2 states the margin and why.
- Effect on real data (not shown): margin 10% moves 5 corners from watching
  to noted/no_lower (Cupertino 1, Oakland 1, San Francisco 3), each a share
  within 10% (e.g. 1 crash before and 1 since).  20% would move 11.
- Checks: make check passed (2202 tests).
- Limits: round 2 of 3.

## Verdict, share-everywhere-1, round 2

241 focused tests passed across changed_marks, past_changes, rough_change and site. Synthetic map and report notes confirm SE-01 through SE-03 are resolved for share decisions. The old diagnostic and unmeasured overview issues in SE-04 are corrected.

- SE-05 (confirmed, blocking), checks/rough_change.py:164. With 48 usable months on each side, 3 of 27 before and 9 of 90 since, the share falls by exactly 10%. standing returns watching/fewer because the right side evaluates to 243.00000000000003 against 243. The rule requires strictly more than 10%. Compare integer cross-products with the margin represented as an exact decimal fraction and test equality as well as both sides of the cutoff.
- SE-06 (confirmed, blocking), checks/rough_change.py:386–400, actions/facts.py:2052–2069 and site/city_report.py:2402–2407. With --margin 0.2, 20/1000 before and 17/1000 since, the corner correctly stays ranked. The rendered report shows 2% and 1.7% and falsely says the share has not fallen by more than a tenth. Carry the chosen margin through to the explanation or use accurate threshold-neutral wording.
- SE-07 (confirmed, blocking), checks/rough_change.py:459–462 and standing. --margin accepts negative and nonfinite values. At -0.1, identical 1/100 shares produce watching/fewer. NaN suppresses every measured fall. Validate the margin as a finite fraction from 0 to 1 before making calls and reject invalid CLI inputs.
- SE-04 follow-up (nonblocking), docs/change_evaluation_method.md:489–493. The partial-year description still omits the same Poisson requirement as short years. For example 15 reports against 20 next to a short year with steady CHP meet the written criteria but fail the chance test. Both tests use at most 1%, not strictly less.

- Verdict: changes required

## Handoff, share-everywhere-1, round 3

- Implementer: bsc-implementer-3 (pane wF:p9). Reviewer: bsc-reviewer.
- Snapshot: /tmp/bsc-review/share-everywhere-r3 (tree/ and staged.diff, against 9c1af6a as before).
- Tree: `1b99b2e65202ff531099d0296be586c96fb439ca`
- Answers to round 2:
  - SE-05: `standing` compares exactly: `1 - Fraction(str(margin))` times
    integer counts, so a fall of exactly the margin is not more than it
    (test_a_fall_of_exactly_the_margin_is_not_more_than_it: 3/27 vs 9/90 stays
    no_lower, 9/91 is fewer).
  - SE-06: each corner row carries `margin`; facts passes it through; the
    report's no_lower note says "has not fallen by more than {margin}%" from the
    row, and "has not been lower" for a row from a check run before the margin
    (None), which was judged with none (test_a_ranked_changed_corner_gets_a_dated_note
    checks both: no margin, and margin 0.2 giving 20%).
  - SE-07: `check_margin` refuses a margin that is not finite or not in
    [0, 1) (ValueError in `standing`; `parser.error` on the CLI before any
    call) (test_a_margin_outside_zero_to_one_is_refused).
  - SE-04 follow-up: the partly-short description now has the chance test,
    and both say "at most 1 time in 100".
- Checks: make check passed (2204 tests).
- Limits: round 3 of 3 (the last).

## Verdict, share-everywhere-1, round 3

- SE-05 resolved. In synthetic study runs, 3/27 before versus 9/89 or 9/90 since stayed ranked. Only 9/91 crossed the strict 10% threshold.
- SE-06 resolved. I traced a fall from 2% to 1.7% through study, facts and the report. The corner stayed ranked with a correctly stated 20% margin and moved to watching at zero margin.
- SE-07 resolved. The CLI rejected negative, nonfinite and out-of-range margins before loading inputs.
- SE-04 follow-up resolved. The methods text includes the inclusive 1% chance test for both short and partly short years.
- All 243 focused tests passed across changed_marks, past_changes, rough_change and site. No open findings.
- Verdict: accepted

## Handoff, share-everywhere-2, round 1

- A recheck for the merge: the user said "Merge 431".  Implementer:
  bsc-implementer-3 (pane wF:p9).  Reviewer: bsc-reviewer.
- Head ef17f06 = the commit accepted in share-everywhere-1 round 3 (3b4afd8)
  merged with main (4311137, which holds #429 and #430's squash).
- Snapshot: /tmp/bsc-review/share-everywhere-2-r1 (tree/ is the full tree; staged.diff is 3b4afd8 → HEAD, which is
  #429's two files only: site/cities.yaml and its review record).  A duplicate
  `--area-crashes` option the merge produced in rough_change.py was removed, so
  that file equals the accepted one.
- Tree: `4a914dc54382b7f6944798cf20c13d1cf74a68b3`
- Checks: the pre-push hook's tests passed on ef17f06 (2204).
- Please confirm the code is unchanged from the accepted round and the merge
  brings in only main's own files.  Limits: 3 rounds, 60 minutes.

## Verdict, share-everywhere-2, round 1

- Independently computed the snapshot Git tree hash and matched 4a914dc54382b7f6944798cf20c13d1cf74a68b3. Reversing the five folder substitutions, omitting #429’s review record and restoring this handoff to its pre-round-3 text in memory reproduced the accepted tree 1b99b2e65202ff531099d0296be586c96fb439ca exactly. No source changes remain from the merge.
- The supplied diff reverses cleanly. The rough_change CLI builds its help with a single --area-crashes option, and all 42 rough_change tests passed. No open findings.
- Verdict: accepted
