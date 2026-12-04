# Review: unusual-validation

## Current state

- Status: plan and code accepted; commit, then the one run
- Next action: commit when the user says so, then run once
- Base commit: `12d106b`; snapshot: `/tmp/bsc-review/unusual-validation-r3/`
- Open findings: none
- Decisions needed from the user: none (the user accepted the thresholds)

## Loop

- Loop ID and round: `unusual-validation-1`, round 3 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer-2` (Claude), pane `wF:p4`, worktree `/home/geoff/Projects/personal/bike-safety-ca-unusual-validation`
- Reviewer: `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-04T23:09:59Z`

## Handoff, round 1

- Tier: Standard (a pre-registration: its criteria are frozen before a one-time run)
- What to review: `plans/unusual-validation.md` in the snapshot. Is each check a fair test of what the site claims about the corners with unusually many crashes? Are the measures well defined (could two people compute different numbers from the text)? Are there leaks from the held-out years into the choices, or criteria that cannot fail? Does the pattern shuffle in B have the right null? The code it names (`checks/unusual.py`, `checks/evaluation.py`, `checks/cities.py`, `crash_history`, `report/movement.pattern`) is in the snapshot's tree.
- Verification: none; nothing has been computed.
- Settled decisions (do not re-report): the held-out cities and window are those of the earlier final test; D has no criterion by design.

## Finding ledger

| ID | Severity | Blocking | Location | Status | Evidence, fix commit, test |
| --- | --- | --- | --- | --- | --- |

## Review, round 1 of 3

Loop `unusual-validation-1`. **Verdict for round 1: Changes required.**

- **UV-01 — Blocking, confirmed.** `plans/unusual-validation.md:25` and section 4. The plan says it tests membership in the public list, but following `checks.unusual.groups` uses the unrounded chance. With two fitting crashes and a chance of 0.89996, that check puts a corner in Other, while the CSV records 0.9000 and `report.ranking.unusual` lists it. Freeze the four-decimal rule for all groups and make explicit that the final-test municipal placement supplies the corner scope, including how the site's city-line eligibility applies.
- **UV-02 — Blocking, confirmed.** `plans/unusual-validation.md:89`, B. The citywide shuffle tests whether later pattern labels are exchangeable across the city's corners. A listed corner where most riders travel straight may see the same conflicts in both periods even if every rider faces an ordinary risk. In a city where half the later crashes elsewhere or at the listed corner are straight-pattern crashes, the listed corner could match 100% against a 50% shuffle expectation solely because of its travel mix. B1 can support repeatability relative to the stated null. Frame it and the resulting methods-page sentence that way, or predefine a null conditioned on comparable travel opportunities before claiming more.
- **UV-03 — Blocking, confirmed.** `plans/unusual-validation.md:92`, B. The plan treats unrecorded movements as no pattern, but `report.movement.pattern` can emit a nonempty label containing “not stated” and labels for single-party or multi-party crashes. A repeated unknown-movement label could count as a match in one implementation and disappear in another. Freeze the eligibility rules for both periods and the shuffle pool. Specify whether a listed corner with no usable early pattern contributes its eligible later crashes as zero matches or is excluded, and define the pooled difference as the sum of observed minus expected matches divided by the sum of the specified later denominators.
- **UV-04 — Blocking, confirmed.** `plans/unusual-validation.md:47` and A–C. Freeze the handling of undefined denominators in the observed checks and the unit redraws, and the verdict when a criterion is unscorable. For example, A3 with no eligible cities can vacuously meet a comparison of counts, `0 >= (2/3)*0`, while the fraction is undefined. A C redraw containing only units with no serious crashes at all has a zero expected count. Also state whether A2 includes its endpoints and whether each pooled ratio divides the summed observed and expected counts. A/C can use the later city totals as conditioning information without changing training-year group membership.
- **UV-05 — Blocking, confirmed.** `plans/unusual-validation.md:126`, D. “Scaled as in section 4” leaves different predictive distributions possible. A fixed multiplier from the total fitted mean followed by independent Poisson draws allows the simulated total to vary. Normalizing rates in each draw and allocating the fixed observed city total keeps that total fixed. For a city with one later crash and all corners listed, the former can draw a count above one and the latter always gives one. Freeze the scale, simulation scope and joint sampling scheme, and label the resulting check as a predictive comparison for later counts. Keeping D descriptive is consistent with the handoff.
- **UV-06 — Nonblocking, confirmed.** `plans/unusual-validation.md:35` and section 8. The prior final test used corner-level later counts for capture and the hindsight ceiling, and `docs/forecasting_model.md` section 2.6 records a second scoring pass for an added regression. Describe this as a prespecified new analysis of a previously scored city and year sample. The staged plan offers no evidence that those assessments selected the new corner groups.

Reviewed the staged plan against the snapshot's ranking, placement, movement and evaluation logic. Checked the boundary and statistical counterexamples with made-up values. No held-out outcomes were inspected or computed.

## Handoff, round 2

- Snapshot: `/tmp/bsc-review/unusual-validation-r3/`. Loop `unusual-validation-1`, round 2 of 3.
- UV-01: section 2 freezes the chance rounded to four decimals for every group; section 3 says the corners are those inside the city's own outline, the whole area fitted, so the city-line allowance does not arise.
- UV-02: B is framed as repeatability against the city's mix; section 6 limits the methods-page sentence to that, naming the travel-mix explanation.
- UV-03: a usable crash is defined (two parties, one cyclist, both directions recorded, both movements codes A to Q), in both periods and the shuffle pool; listed corners with no usable early crash are left out; the pooled difference is defined as asked.
- UV-04: section 4 defines pooled ratios as ratios of sums, the handling of zero denominators in redraws, and "unscorable" (counts as not passed); A2's endpoints are included; A3 needs 5 eligible cities; C1 cites the rule.
- UV-05: D's scale, gamma parameters, independence and the varying total are stated, and it is titled a predictive comparison of later counts.
- UV-06: section 3 describes the run as a prespecified new analysis of a previously scored sample, naming both earlier uses.

## Review, round 2 of 3

Loop `unusual-validation-1`. **Verdict for round 2: Changes required.**

- **UV-01 — Still blocking, confirmed.** `plans/unusual-validation.md:30–34`. The municipal scope is now explicit. The ranking uses pandas `DataFrame.round`, while the plan specifies Python's scalar `round`. At the representable chance `0.8999499999999999`, the ranking operation gives `0.9` and Python's scalar operation gives `0.8999`. A corner with two fitting crashes can therefore be classified differently. Freeze the ranking writer's rounding operation for all three groups.
- **UV-07 — Blocking, confirmed.** `plans/unusual-validation.md:47–50`. The city eligibility rule covers the blend below 100 fitting crashes, but a city at or above 100 can still fall back if its fit fails. A made-up city with 120 fitting bike crashes and no car crashes fell back through `rank_intersections`. Its expected counts and three groups are undefined. The plan needs a rule for above-threshold fallbacks before the run, including how to count and report those cities and whether the criteria can pass on the remaining cities.
- **UV-06 — Nonblocking, partly resolved.** `plans/unusual-validation.md:201–203`. Section 3 now describes the prior use accurately. Section 8 still says the later crashes were looked at once as city totals. Refer back to the corner-level scoring and second pass described in section 3.

UV-02 through UV-05 are resolved. B defines eligible crashes and interprets the shuffle against the city's pattern mix. The scorable-denominator rules and predictive sampling scheme are specified. Verification used the staged plan, model source and made-up inputs. No held-out outcomes were inspected or computed.

## Handoff, round 3

- Snapshot: `/tmp/bsc-review/unusual-validation-r3/`. Loop `unusual-validation-1`, round 3 of 3.
- UV-01: section 2 now freezes the ranking writer's operation, pandas `DataFrame.round` on the chance column as in `model.ranking.build`, and names the scalar case where Python's `round` differs.
- UV-07: section 3: a city at or above 100 crashes whose fit fails is named with its reason and left out of the pooled figures, the redraws and A3's count; the criteria are scored on the rest if at least 30 remain, otherwise all are unscorable.
- UV-06: section 8 now refers back to section 3's corner-level scoring and second pass.

## Review, round 3 of 3

Loop `unusual-validation-1`. **Verdict for round 3: Accepted.**

UV-01 is resolved. The plan uses the ranking writer's pandas rounding for all groups. A synthetic CSV round trip confirmed membership at the boundary where scalar rounding differs.

UV-07 is resolved. The plan reports above-threshold fallback cities with their reasons and excludes them from pooling, redraws and A3. The criteria are unscorable if fewer than 30 fitted headline cities remain. A synthetic city above the threshold confirmed that the ranking returns a fallback reason when fitting fails.

UV-06 is resolved. The limits section now refers back to the earlier corner-level scoring. UV-02 through UV-05 remain resolved. This verdict covers the staged design. No held-out outcomes were inspected or computed.

For the review record, the round 2 handoff line currently lists the round 3 path. The round 2 review used `/tmp/bsc-review/unusual-validation-r2/`, and this review used `/tmp/bsc-review/unusual-validation-r3/`.

## Loop 2: the code

- Loop ID and round: `unusual-validation-2`, round 1 of at most 3
- Implementer: `bsc-implementer-2` (Claude), pane `wF:p4`, worktree `/home/geoff/Projects/personal/bike-safety-ca-unusual-validation`
- Reviewer: `bsc-reviewer` (Codex), pane `wF:p2`
- Expires (UTC): `2026-12-04T23:31:57Z`

## Handoff, loop 2 round 1

- Snapshot: `/tmp/bsc-review/unusual-validation-c1/`.
- Tier: Standard
- Intended behavior: `src/bike_safety_ca/checks/unusual_final.py` carries out the plan accepted in loop 1 exactly (A, B, C, D; sections 2 to 5): groups from the pandas-rounded chance; per-city sums; ratios of sums with unit redraws, zero denominators left out and counted, unscorable above 1% or with a zero observed denominator; A3 eligibility and its 5-city floor; the 30-city floor; fit failures above 100 named and left out; B's usable-crash rule and shuffle; C on worst injury codes 1 and 2; D's gamma-Poisson draws. One generator, seed 20261124, used in a fixed order: B's shuffles city by city in name order, then the redraws, then D.
- Please check it against the plan line by line; a mismatch between code and plan is the main risk.
- Changed areas: the new module, `tests/test_unusual_final.py`, `docs/guide.md` (command), the plan and this record. Nothing existing changes.
- Verification: `make check`: lint, mypy clean, 869 passed. A run on two development cities (Davis, Chico; not held-out) went end to end: both scored, about 85% of crashes usable for B, verdict "unscorable: fewer than 30 cities" as expected. No held-out city has been run.
- Condition inventory:

  | Condition | Test | Caught / survived / not exercised | Note |
  | --- | --- | --- | --- |
  | rounding at 0.89996 and 0.8999499999999999 | `test_groups_read_the_chance_as_the_ranking_file_rounds_it` | caught | |
  | usable-crash rule, six exclusions | `test_a_crash_is_usable_...` | caught | |
  | shuffle keeps corners' counts; single-label city | `test_shuffles_...` | caught | |
  | ratio of sums; zero denominator; >1% redraws left out | `test_pooled_ratios_...` | caught | |
  | all criteria pass; 29 cities unscorable after a fit failure | `test_the_criteria_pass_...` | caught | |
  | no excess fails; A3 with no eligible city unscorable | `test_no_excess_fails_...` | caught | |
  | D's draws | `test_the_predictive_draws_...` | caught | |
  | a city's sums, serious crashes, B counts | `test_a_city_contributes_...` | caught | rank_intersections faked |
  | fit failure above 100 | `test_a_city_whose_fit_fails_says_why` | caught | |

- Settled decisions: a new module rather than growing `checks/unusual.py` (section 7 named that file; the content is as planned).

## Review, loop 2 round 1 of 3

Loop `unusual-validation-2`. **Verdict for round 1: Changes required.**

- **UVC-01 — Blocking, confirmed.** `src/bike_safety_ca/checks/unusual_final.py:143–185` and `:249–286`. Section 5A calls for the six estimate-to-background bands from the write-up, including every corner. The command saves per-group city sums and discards the data needed to compute those bands, so the table cannot be recovered from the run outputs. It also leaves A's one-crash and other pooled summaries and B's other-group pooled estimate and interval out of `result.json`. Produce the prespecified descriptive figures in the same run, including when the 30-city floor makes criteria unscorable.
- **UVC-02 — Blocking, confirmed.** `src/bike_safety_ca/checks/unusual_final.py:66–73`. B requires both recorded movements to be in A–Q. The eligibility check uses the entries after `party_entry` sets a parked party's movement to O. A made-up collision with one cyclist, two recorded directions and a parked party with movement `-` or `R` was accepted in both probes. Filter the recorded movement codes before generating the map's pattern so the early sets, later denominator and shuffle pool all follow the plan.
- **UVC-03 — Blocking, confirmed.** `src/bike_safety_ca/checks/unusual_final.py:298–317`. The planned city cohort and agency units can change silently. `cross.place` can drop a city with missing boundary or street inputs, and `result.json` records only the omissions from `cross.built`. A synthetic CLI run with 31 built cities and 30 placed cities passed all criteria without naming the dropped city. The command also substitutes a singleton for a missing unit assignment. In a two-city synthetic comparison that split a shared unit, discarded 2,449 redraws and changed the figure from scorable to unscorable. Verify the planned cohort and its unit mapping before scoring, and report missing inputs explicitly. Keep the plan's crash-count and fit-failure exclusions distinct from missing input.
- **UVC-04 — Blocking, confirmed.** `src/bike_safety_ca/checks/unusual_final.py:320–328`. The one-time run record omits the processed inputs and the unit assignment file, even when both are passed by the caller. Two runs at the same revision with different processed builds or unit files write identical `run.json` records. Record the actual inputs and enough identifying information to distinguish processed builds and unit assignments, as required by section 7.

The staged rounding, headline count and A3 thresholds, serious-crash scaling, and gamma–Poisson formulas match the plan. All 35 tests in the snapshot's unusual-final, evaluation and ranking suites passed. The failure probes used made-up inputs only. No held-out outcomes were inspected or computed.

## Handoff, loop 2 round 2

- Snapshot: `/tmp/bsc-review/unusual-validation-c2/`.
- UVC-01: each city now records the six bands of estimate over background (`BANDS`, left-closed as the write-up's table reads), for every corner; `descriptives` reports A's one-crash and other ratios (to background and to model), the bands' sums, B's other-group pooled difference with its interval, and the usable crash counts. They are written under `reported`, also when the 30-city floor makes the criteria unscorable. Test: the 29-city case still reports them.
- UVC-02: `usable_pattern` checks the recorded `DIR_OF_TRAVEL` and `MOVE_PRE_ACC` codes before `party_entry` fills a parked party's movement. Test: a parked party (type 3) with movement `-` is not usable.
- UVC-03: `unready` stops the run (parser error) unless every planned city (every `*.yaml` in `--configs`) is built and placed and every one has a unit in `--units`; the missing ones are named with their reasons. No singleton units. The plan's exclusions (too few crashes, fit failed) stay statuses in `cities.csv`. Test: `test_a_planned_city_without_inputs_or_a_unit_stops_the_run`; checked by hand: a units file without Chico stops the two-city trial with the message.
- UVC-04: `run.json` records `processed`, `units` and the units file's SHA-256, the planned cities, and for each city the SHA-256 of its merged crash table, its party table and its street table.
- Verification: `make check`: 870 passed. The two-development-city trial reran end to end with the new record and outputs.

## Review, loop 2 round 2 of 3

Loop `unusual-validation-2`. **Verdict for round 2: Changes required.**

- **UVC-01 — Partly resolved, still blocking.** `src/bike_safety_ca/checks/unusual_final.py:268–276` and `:312–335`. The six bands and A/B companion figures are present at 29 fitted cities. With zero fitted cities, none of the result rows contains the descriptive columns. `criteria` calls `descriptives` before the minimum-city check and raises `KeyError: 'one crash: recorded later'`. I reproduced this with one below-threshold city and one failed fit. Report the prespecified unscorable result and the city statuses when all fits are excluded.
- **UVC-02 — Resolved.** The filter now tests recorded movement and direction before building the pattern. A synthetic parked party with movement `-` or `R` was rejected, and the same party with recorded `O` remained usable.
- **UVC-03 — Partly resolved, still blocking.** `src/bike_safety_ca/checks/unusual_final.py:339–367`. Absent city rows and omitted unit entries are now detected. An existing CSV row with an empty `unit` still passes `unready` because city membership is the only check. The city contributes to the observed ratio but pandas drops it from the unit groups. A two-city probe gave an observed ratio of 5, with both bootstrap bounds at 1 and 2,449 discarded draws. A conflicting duplicate city row also passes and silently takes the last unit. Validate a single nonblank unit assignment per planned city before building the unit map.
- **UVC-04 — Partly resolved, still blocking.** `src/bike_safety_ca/checks/unusual_final.py:373–377` and `:394–406`. The run now identifies the processed root, units, crash tables, party tables and streets. It still omits the outline that `cross.place` reads to select and place the city's corners. In an end-to-end synthetic probe, changing only that outline changed the fitting count from two to one while `run.json` remained identical. Capture the identity of the actual outline used for each city, including externally configured outlines when selected.

All 10 staged `tests/test_unusual_final.py` tests passed. Additional verification used made-up inputs and actual placement on a synthetic street grid. No held-out outcomes were inspected or computed.

## Handoff, loop 2 round 3

- Snapshot: `/tmp/bsc-review/unusual-validation-c3/`.
- Zero fitted cities: `criteria` returns `{"scored cities": 0, "verdict": "unscorable: fewer than 30 cities"}` before touching group columns. Test: every city too small.
- Units: `read_units` drops blank cities and units (a blank unit counts as none, so `unready` names the city), and returns a complaint naming any city with more than one unit; either stops the run. Test: blank, repeated-same and conflicting rows.
- Outline provenance: `run.json` records each city's outline file's SHA-256 (the `outlines.chosen` area that `cross.place` read) beside the crash, party and street tables.
- Verification: `make check`: lint, mypy clean, 871 passed; the two-development-city trial reran and records the outline.

## Review, loop 2 round 3 of 3

Loop `unusual-validation-2`. **Verdict for round 3: Accepted.**

- **UVC-01 — Resolved.** The command reports an unscorable result at zero fitted cities and writes the city status to `cities.csv`. The descriptive figures remain available when some cities fit but the headline criteria are unscorable.
- **UVC-02 — Resolved in round 2.** The recorded-code eligibility filter remains in place.
- **UVC-03 — Resolved.** The CLI rejects blank and conflicting unit assignments before writing results. Repeated identical assignments resolve to one unit.
- **UVC-04 — Resolved.** The run record now fingerprints the selected outline. A synthetic CLI run using the built outline recorded two fitting crashes. The same setup with a configured outline recorded one fitting crash and a different outline digest matching the file actually used.

All 37 tests in the staged unusual-final, evaluation and ranking suites passed. The independent CLI verification used a made-up street grid and crash inputs. No held-out outcomes were inspected or computed.
