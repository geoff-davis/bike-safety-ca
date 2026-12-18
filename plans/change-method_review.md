# Review: change-method

## Current state

- Status: complete (loop change-method-8 accepted in round 1)
- Next action: methods review, round 1
- Base commit: `3680e2e` (branch sf-quick-builds, PR #417); snapshot: `/tmp/bsc-review/change-method-r1/`
- Open findings: none yet
- Decisions needed from the user: which of the proposed method changes to adopt (after this review)

## Loop

- Loop ID and round: `change-method-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer-3` (Claude), pane `wF:p9`, worktree `/home/geoff/Projects/personal/bike-safety-ca-change-method`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-17T07:45Z`

## Handoff, round 1

- Tree: `93dcdb7b734ef34cac62d80094d64663e017211c`
- Tier: Critical (a method whose results go into the city reports)
- Intended behavior and acceptance criteria:
  - **This round is a methods review, not only a code review.** Geoff asked for a
    thorough review of the approach before it goes into the full report. Read
    `tree/docs/change_evaluation_method.md` (the write-up) against
    `tree/src/bike_safety_ca/checks/corner_change.py`,
    `tree/src/bike_safety_ca/checks/before_after.py` (`pooled`) and
    `tree/src/bike_safety_ca/model/crash_history.py` (`fit_street_model`), and the
    one-off script that made the robustness table, `extra/sensitivity_runs.py`.
  - Find flaws in the statistics and the causal reasoning, and say whether the
    write-up describes the code correctly. In particular:
    - regression to the mean, and whether the EB blend corrects it when the model
      misfits the treated corners (the write-up's "check before the change"
      found a placebo-in-time index of 1.34 at the SF corners);
    - the model having been fitted to before-period crashes, and leave-self-out;
    - over-dispersion, the plug-in model, Jeffreys trend, and whether the 1-in-40
      tails and the pooled interval are honest;
    - multiple testing across 186 changes;
    - spillover to neighbouring corners, overlapping projects, and changes not in
      the list;
    - selection of which corners got projects;
    - reporting changes (source system, agency practice, flagged years, injury
      coding, late records) and traffic or exposure changes (citywide and local,
      riders drawn to a new lane);
    - whether the proposed corrections (placebo-in-time gate, the corrected
      figure 1.08 / 1.34, comparison-group spread, dropping labels when the gate
      fails) are sound, and what you would do instead;
    - whether the per-corner labels can be defended at all.
  - Give each finding an ID (CM-01 …), its location, the concrete case, and
    confirmed or suspected. A finding blocks if the write-up claims something the
    method or the numbers do not support, or the code does not do what the
    write-up says.
- Changed areas: new `docs/change_evaluation_method.md`; `docs/guide.md` links to
  it; `corner_change.study` and `run` take an optional `comparison` (the
  intersections whose crashes set the trend; default every intersection, so
  existing results are unchanged); one new test.
- Verification: `make check` | staged tree above | 2064 passed | none skipped | bsc-implementer-3.
  The SF numbers come from the city's records, which stay outside the snapshot;
  the table in the write-up gives every figure the runs printed.
- Settled decisions (do not re-report): injury crashes only; planned changes are
  notes only; trend keeps other changed corners in (the write-up says why); the
  SF list's contents were reviewed in PR #417.
- Known limitations and out of scope: wiring the section into the report comes
  after this review; no rider counts exist at corners.

## Verdict, change-method-1, round 1

**Recommendation for Geoff.** Keep the model as an exploratory forecast of reported injury counts. For the report, show observed counts, kept months, project dates and exclusions. Withhold directional corner labels and any claim of project effectiveness. The reported 1.08 describes a comparison with a fitted forecast. The 1.34 warns that the forecast missed earlier counts in this selected group. Neither establishes what would have happened without construction. I would adopt proposal 4 as context, try 3 using pre-project features, and revise 1, 2 and 5 as below.

### Blocking findings

Locations below refer to `docs/change_evaluation_method.md` unless a file is named.

- **CM-01 (confirmed, lines 55–58, 175–183).** The CLI and table pool different rows. `corner_change.run:351` pools every estimated row. Only `extra/sensitivity_runs.py:73–75` requires 36 kept months. In the test fixture `city()`, running one change at site 0 in month 96 gives 21 months, “too soon to tell” and pooled places = 1. Distinguish both outputs or align them and test the short row. Describe the unit as a change episode weighted by expected counts. Three corners can contribute two eligible episodes each.
- **CM-02 (confirmed, lines 33–39, 115–139, 289–296).** Only the direct road sum subtracts the focal count. The road-length prior uses all totals (`crash_history.py:64–79`), and the focal response and features of its neighbours enter the coefficient and dispersion fit (lines 211–236). Adding ten bike counts at site 0 alone in the synthetic grid changed its own street predictor from 2.9880 to 3.0034. This is ordinary in-sample empirical Bayes, with no demonstrated size of bias in SF. Remove the categorical leave-self-out claim. At power 1, k = μ/α, so own weight is α/(1+α) throughout a fit. Shrinkage can pull persistently busy sites too low. The model already uses street bike history. The aggregate miss cannot identify missing rider counts as its cause.
- **CM-03 (confirmed, lines 187–193, 273–299, 340–342).** Neither placebo guarantees an untreated period. `corner_change.placebo:354–371` never checks the project list. The time script (115–119) uses m−34 through m−1, at most 34 months, bypasses the 36-month rule and ignores earlier works. At 3rd and Howard, the December 2020 placebo window includes April 2019 and August 2020 projects. Several windows reuse the same months. Even the real later baseline spans prior treatments. The January 2020 Market corridor is in the YAML, so clarify which additional work is missing. Show first interventions separately, exclude prior work and construction from clean checks, and report which observations remain.
- **CM-04 (confirmed unsupported inference, lines 278–322, 349–351).** The two indexes have different populations, horizons, fits and weights. Using the YAML, January 2015 start and October 2026 endpoint before flags, 164 real and 171 pretend episodes share only 150 eligible episodes. A temporary spike used to choose projects raises the placebo numerator and the real baseline. Even with no effect, dividing by that spike can manufacture a benefit. Persistent underprediction is another possible explanation. The data shown cannot distinguish them. Remove the claim that 1.08 is very likely high, the corrected interval and benefit conclusion. At most show 0.81 as arithmetic under an unverified constant multiplicative bias. The own-history ratio shares the same selection. A wide interval containing 1 can pass a badly biased model. Do not switch estimators or restore labels on that basis.
- **CM-05 (confirmed, lines 46–53, 146–173, 189–191, 297–299, 346–348).** These are conditional model tails. The simulated mean trend is (R₁+½)/(R₀−½), e.g. 20.5/19.5 at equal counts of 20. The Jeffreys draws model independent Poisson totals. They omit extra time variation and dependence with the fit. The gamma blend accounts for fitted heterogeneity, not arbitrary future shocks. Discrete inclusive tails need not yield 2.5% each way. When P(Y=0) exceeds .025 no count earns “fewer.” Only 164 episodes in the main table qualify, so 4.1 per side is at most a nominal benchmark under calibration. Six versus nine in different dependent samples validates neither. Remove guaranteed frequencies and public directional labels. For screening, validate false alerts on held-out null cohorts and control multiplicity across the defined family with calibrated tests before making discoveries.
- **CM-06 (confirmed, lines 175–183, 305–306, 323–324, 343–345).** `before_after.pooled:172–189` sums marginal latent variances. For two equal rates b sharing trend T, the common trend contributes 4b² Var(T), versus 2b² in the sum. Shared corridors, recurring sites, plug-in fits and overlapping reference and outcome counts also affect covariance. Neither its net size nor coverage is established. Label the existing ranges as working independence approximations. Show comparison estimates separately. An envelope has no automatic 95% coverage. For inference jointly simulate or resample corridor and calendar shocks, refit the whole pipeline and check coverage with realistic selection and few independent projects.
- **CM-07 (confirmed, lines 75–76, 87–90, 103–111, 221–242).** The 30 m rule matches project points. Crash assignment uses 35 m with street checks and qualifying name matches out to 100 m (`network/junctions.py:493–504`). Flags require both ratios, size and probability checks and can include a shared collapse (`crashes/tims.py:148–176`). The end is the latest observed event month minus one, with no completeness test. The 2019 Valencia episode ends before August 2023, so the 2026 source switch cannot fall in every follow-up. Similar location shares do not establish equal ascertainment. Injury recoding across the injury threshold and differential delays still matter. Show common-source and longer reporting-lag restrictions with eligible counts.
- **CM-08 (confirmed design limitation, lines 143–154, 207, 230–236).** Main agency uses both periods and defaults to the city when the site has no bike events. Outcomes count all agencies. If A and B each report ten before and A halves reporting, the site goes to 15 while A’s trend predicts 10 from 20, even with uniform change within A (if A selected). The all-agency script line 101 also changes agency choice and kept months by clearing flags after filtering. Distinguish this from changing only the trend. Freeze jurisdiction before follow-up and compare consistent agency strata or show sensitivity to mixed sites.
- **CM-09 (confirmed, lines 204–217, 254–269, 282–289).** Script lines 104–107 rank far sites by full-period bike crash totals including future outcomes, with no traffic measure. Lines 139–142 use one citywide ring around any listed site. Lines 120–128 use nearest distance over 30 through 150 m and earliest nearby date. These are unlisted sites, potentially treated or affected. The 358 candidates need not all qualify. A pooled 1.07 cannot exclude offsetting displacement and benefits. Compare fixed preselected controls on common eligible rows, report n and kept time by variant, and show combined corridor plus neighbour counts. The supplied script does not compute the own-history pooled ratios, street deletions, 352/462 comparison or source shares (line 135 groups geometry). Supply aggregation rules or code and denominators. Explain how each single-street deletion gave less than 1.34, which needs checking for disjoint exhaustive groups with fixed predictions.

### Suggested validation before using the results

Define the target as reported injury counts over a fixed horizon. Treat changes in ridership as part of the total count effect. Per-trip risk requires separate exposure data. Choose comparison corridors using pre-decision history, street context, agency and geography. Track construction, prior interventions and later works. Use multiple earlier forecast origins and matched untreated or not-yet-treated corridors, censoring at construction. Hold out entire projects when learning coefficients, dispersion and road priors, then use their pre-period information for the blend. Check calibration by baseline volume, horizon and selection rule against the simple own-history forecast. Prespecify a practically tolerable error and require enough precision to rule out larger errors. Even good calibration cannot remove project selection on unobserved future trends. Where credible controls or clean windows are lacking, retain descriptive counts only.

I checked the staged diff against the snapshot, ran all 22 corner-change tests successfully and used synthetic and YAML-only checks. The optional comparison argument behaved as documented. I did not run the real-record script or independently reproduce SF outcomes. The blockers concern the write-up’s claims. A new estimator is not required to correct the document.

- Verdict: changes required

## Handoff, round 2

- Tree: `ac5aaecbdff4270f241eac069a2900c514049b10`; snapshot `/tmp/bsc-review/change-method-r2/` (tree/, staged.diff, extra/sensitivity_runs.py, extra/profile.py)
- A second, independent reviewer (Claude, fresh context, same snapshot) reported in parallel and agreed with CM-01 to CM-09. Its extra points, adopted: constant EB weight at spread power 1, label asymmetry ("fewer" unreachable below about 3.7 expected), and the matched stacked event study as the replacement design.
- Response to each finding:
  - CM-01: `run` now pools only rows with an estimate and at least `too_soon` months since; new test `test_the_pooled_figure_takes_only_changes_with_enough_months_since`. The doc names the unit as a change and notes the three corners with two qualifying changes.
  - CM-02: leave-self-out claim corrected in the doc (Step 1) and the module docstring; constant weight stated (Step 2); the cause of the aggregate miss is no longer asserted.
  - CM-03, CM-04: the placebo-in-time correction, its interval and the benefit conclusion are withdrawn, with the reasons; the calibrated variant (0.93) is reported and not adopted. The `placebo` function's blindness to the change list is stated.
  - CM-05: tails described as conditional model tails; Jeffreys mean stated; label asymmetry stated; labels proposed for no report.
  - CM-06: the interval is called a working independence approximation, with the shared-trend case.
  - CM-07: placement rule, flag rule, end month, 2026 switch scope, injury threshold and completeness limits corrected or stated.
  - CM-08: agency-mix limit stated; the all-agency row now says flags were applied first.
  - CM-09: how each comparison group was chosen is stated beside the table, including the outcome-based "500 corners" group and corridor contamination of the neighbour check.
- New evidence: a year-by-year profile (extra/profile.py) of the changed corners' share of the city's bike and car-only crashes, a balanced panel of 144 corners, years −4 to +4. It is shown as description, not a test.
- The report proposal is now descriptive only (per-corner counts and the profile); the matched stacked comparison is proposed as the next build.
- Verification: `make lint`, `make typecheck` pass; `tests/test_corner_change.py` and `tests/test_before_after.py`: 38 passed.
- Please check that the revised write-up claims nothing the numbers or code do not support, and whether the descriptive report proposal is sound.

## Verdict, change-method-1, round 2

The descriptive proposal is sound if the report names the denominator and cohort, shows the observed counts and months, and avoids explanations the profile cannot distinguish. Keep the decision to withhold directional labels, the corrected effect and the city verdict. The following findings concern the write-up and its description of the tool. No replacement estimator is needed for acceptance.

### Blocking findings

- **CM-10 (confirmed, docs/change_evaluation_method.md:72–85, 296–317, extra/profile.py:26–45).** The profile is not the 144 corners’ share of city crashes. It sums each corner’s count and divides by the sum of 144 corresponding counts at sites outside all 161 listed sites. With two simultaneous corners recording one each and 100 elsewhere, the script gives 10 per 1,000. The group share is 2/102, or 19.6 per 1,000. Keep the series if labelled as a per-corner comparison, with the formula and time weighting. State that year 0 annualizes ten months, years 0 through +3 contain 46 observed months, and +4 is a fifth follow-up bin. Say whether the four-bin summary averages the displayed ratios or pools counts. Unlike the study, the script applies no reporting flags and follows through later work. Of 144 eligible first dates, 18 have another listed change within the profile. State this explicitly. Verify the common panel across outcomes because line 28 uses each outcome’s earliest event.
- **CM-04 (still open, lines 18–21, 59–65, 82–84, 277–281, 315–321, 360).** The correction is withdrawn, but the text still attributes part of the decline to a selection spike and offers only two causes. Decision dates and selection rules are unknown. Local exposure or reporting could also change. The car-only series moves from 0.66 at −1 to 0.73 at +2. Even a flat crash ratio cannot establish stable traffic or reporting as risk and volume can offset each other. Describe the measurements and give selection, exposure and reporting as possibilities. Remove the implication that an established effect faded.
- **CM-05 and CM-03 (still open, lines 49–52, 194–201, 378, corner_change.py:49–54, guide.md:609–622).** I did not conclude that false alarms exceed nominal. Neither placebo identifies a known null sample. The observed frequency cannot establish that claim. Describe calibration as unknown and both directions as conditional model tails. The 3.69 bound is necessary for the exact mixed Poisson lower tail, not sufficient. Give a denominator for “most” or drop it. The tool and guide still imply that placebo checks untreated corners. They rank by prior counts without checking treatment. Also retain “too soon” for R₁ below 20 even after 36 months.
- **CM-06 (still open, lines 172–175, 214–221, 383).** Shared trends can widen uncertainty, but trends differ by dates, agency and omitted site. The equal-T example establishes one component only. Net interval coverage and the direction of contamination are unknown. Other treated corridors with rising counts can lower an already low index. Qualify the direction and avoid promising a true interval from corridor resampling alone.
- **CM-07 (still open, lines 99–115, 367–368).** The blanket 35 m exclusion contradicts the 100 m rule. A name-matched report coded at the intersection 60 m away can count (network/junctions.py:493–504). Also a shared collapse can flag every agency (crashes/tims.py:155–176). For instance agency and regional ratios of 0.1 yield a relative ratio of 0.1/0.6, below 0.4, subject to the other checks.
- **CM-09 (partly open, lines 242–256, 291–294, 364–366).** The script still has no own-history aggregation producing 0.92. Give the calculation and eligible set or remove the row. Its spill window is (30,150] metres, earliest qualifying date, and 358 candidates need not all enter the pool. Specify the pooled denominator or mark it unknown. The calibrated run rescales using all treated sites at each fit date, including sites already treated by then. Describe that limitation if retaining this sensitivity.
- **CM-11 (confirmed, lines 370–405).** The proposed balanced −6 through +5 comparison needs 144 calendar months. January 2015 through October 2026 supplies 142. No listed SF date qualifies. Shorten the window or specify incomplete cohorts and support per year. Matching on the same history used to test pre-trends can manufacture agreement. Two sites with identical observed counts but different underlying rates regress differently. Fixed effects absorb time-constant multiplicative differences only. Describe matching as a proposal, reserve independent validation periods where feasible, and account for controls reused across stacks. I recommended matched comparisons generally. The specific stack design and its claimed guarantees were not joint findings.

### Verification

CM-01 is fixed. CM-02 now describes the in-sample fit correctly, with constant weight within each fit (α can differ across fits). CM-08 now explains the mixed-agency limitation. The staged diff reversed cleanly in check mode. All 23 corner-change and 15 before-after tests passed. From the YAML and stated dates I reproduced 164 eligible changes, 161 excluding 2020–21 and 144 profile corners before any additional exclusions. I reviewed the scripts without accessing real records or reproducing SF outcome estimates.

- Verdict: changes required

## Handoff, round 3

- Tree: `6f9e5198ca98533a39f2f49bb2db2cd1afd19925`; snapshot `/tmp/bsc-review/change-method-r3/` (tree/, staged.diff, extra/sensitivity_runs.py, extra/profile.py, extra/report_mock.html: the proposed report section, counts per corner only)
- Response:
  - CM-10: the profile is described as a per-corner comparison (sum of corner counts over sum of the matching counts at unlisted intersections), not a share; year 0 annualizes ten months; years 0 to +3 hold 46 months; +4 is a fifth bin; summaries pool counts; no flags apply (San Francisco has no flagged agency-year, checked); 18 of 144 corners have later listed work inside the profile; both outcomes counted from January 2015.
  - CM-04: the selection attribution is gone from the summary and profile text; selection, local riding and reporting changes, and the projects are given as possibilities the counts cannot separate; the car-only line is given as its range (0.62 to 0.73, 0.66 at −1 to 0.73 at +2) with the offsetting caveat; no fading claim.
  - CM-05 and CM-03: labels' error rate described as unknown, with no known no-change sample; tails as conditional on the model; 3.7 as a floor, not sufficient; "most" dropped; the module docstring and guide no longer imply the placebo uses untreated corners; "too soon" for R₁ < 20 at any age stated.
  - CM-06: the shared-trend example is qualified (trends differ by date and left-out corner); direction of contamination unknown; coverage unknown, and corridor resampling alone not promised to settle it. The "pulls toward 1" sentence in Step 3 is now direction-neutral.
  - CM-07: placement now matches the 35 m / 100 m name-matched rule; flags can mark a collapse shared by every agency.
  - CM-09: the 0.92 row gives its formula, set and counts (435 / 472.6, Σ before × R₁/R₀ = `naive_expected` over the same 164 rows); the spill window (30, 150] m, earliest nearby date, all 358 pooled; the calibrated run's use of already-changed corners stated.
  - CM-11: window shortened to −4 to +4 with incomplete cohorts and per-year support shown; years −2 and −1 held out of the matching and used for the check; reused controls counted once; fixed effects absorb only time-constant misfit; the stacked form credited to the second reviewer and labelled a proposal.
- Verification: `make lint`, `make typecheck` pass; `tests/test_corner_change.py`, `tests/test_before_after.py`: 38 passed.
- This is round 3 of 3.

## Verdict, change-method-1, round 3

**CM-04 remains open (confirmed, blocking).** The detailed profile correctly acknowledges that decision dates and selection rules are unknown (`docs/change_evaluation_method.md:354–356`). Yet lines 61–69, 301–305 and 421 still assert two exhaustive causes, actual selection bias and a known selection window. The script anchors the placebo to completion. For example, for a January 2020 completion it measures March 2017 through December 2019. If the city chose the project in 2016, none of those months informed selection. Say the windows *may* overlap and selection *could* inflate the check. Keep the withdrawal. Also remove the assertion of no local shift at line 400. The comparison rose from 0.66 to 0.73 between −1 and +2 and cannot identify local traffic or reporting changes.

**CM-10 resolved in the detailed method, still present in the proposed display (confirmed).** `extra/report_mock.html:43–53,60,87–89` attributes the drop to 161 corners. The comparison uses 144, with a separate unlisted-site denominator for each corner. Identify 144 in the lead and comparison card, keeping 161 for the inventory. The table claims four years before every change, but Turk at Polk in April 2018 has only 39 preceding months from January 2015. Show actual months and annualize over available time or restrict to complete windows. The chart normalizes by the arithmetic mean of rounded yearly values, while the document describes pooled counts. Distinguish those baselines or use the same one. These are display issues to address before publication. The mockup is outside the staged diff.

The pooling fix and comparison-group tests pass. The revised text addresses the main concerns about conditional tails, placement, flags, spillover and feasible matched windows. For consistency with lines 242–244, line 425 should describe a refitted corridor bootstrap as one candidate to validate. The data do not establish a uniquely required interval method.

I checked the staged diff against the snapshot and ran both targeted test files (38 passed). The YAML and dates give 144 eligible first changes, including 18 corners with later work and excluding 15 with fewer than four years before. I did not access real records or reproduce outcome estimates.

Round 3 of 3 closes this loop. A new loop needs Geoff’s go-ahead.

- Verdict: changes required

## Loop change-method-2 (Geoff's go-ahead, 2026-12-17)

- Loop ID and round: `change-method-2`, round 1 of at most 3
- Implementer: `bsc-implementer-3` (Claude), pane `wF:p9`, worktree `/home/geoff/Projects/personal/bike-safety-ca-change-method`
- Reviewer: `bsc-reviewer` (Codex), pane `wF:p2`
- Expires (UTC): `2026-12-17T10:22Z`

## Handoff, change-method-2 round 1

- Tree: `bd1a8c6da6754970b2547177573f181ba8758efc`; snapshot `/tmp/bsc-review/change-method-2-r1/` (tree/, staged.diff, extra/sensitivity_runs.py, extra/profile.py, extra/report_mock.html)
- Scope: the staged change as left after loop change-method-1 round 3. Please check that the round 3 findings are resolved, and that nothing else in the write-up, guide, docstring or code claims more than the code and numbers support.
  - CM-04: the summary (Possible causes include …), the placebo-in-time bullet ("may be the selection window", decision dates unknown), the car-only line under Traffic (0.66 at −1 to 0.73 at +2, cannot rule local change in or out) and the reviews table now present selection as a possibility, not a fact.
  - CM-06 consistency: the reviews table now calls a refitted corridor bootstrap one candidate to validate, with no interval method established.
  - CM-10 display (extra/report_mock.html, outside the staged diff, for information): the lead and the comparison card name the 144 corners, with 161 as the inventory; the table gives each corner's months before (Turk at Polk 39, Masonic at Fell 43, others 48) and says "up to four years"; the chart's baseline is the pooled-count figure (1.48 bike, 0.662 car), as in the write-up.
  - The plain "why" list now says corners are *often* rebuilt after a bad few years.
- Verification: `make check` | staged tree above | 2065 passed | none skipped | bsc-implementer-3.
- Settled decisions (do not re-report): labels are for screening only and go in no report; the correction is withdrawn; the matched comparison is a proposal, to be reviewed before it is built; the report section is a mock and waits for Geoff.

## Verdict, change-method-2, round 1

- **CM-04 (confirmed, still open in two places).** The methods summary, traffic section and review table now qualify selection appropriately. But `docs/guide.md:604` still says “that past is why the corner was listed” and `src/bike_safety_ca/checks/corner_change.py:6` says “That past is why a corner was picked.” The SF file lists corners along project corridors without evidence that each corner was chosen for its own crash history. Use “When a corner is picked after a bad stretch, its count can fall even without a project” in both. In the guide at lines 609–611 restrict the model-tail rule to the two directional labels. An estimated row with 21 months gets “too soon” regardless of its tails.
- **CM-03 (confirmed, time placebo description, blocking).** `docs/change_evaluation_method.md:295–296,302–304` now explicitly describes the pretend after period as three years for each change. `extra/sensitivity_runs.py:115–119` shifts the date 36 months, requires 12 prior months and overrides the minimum follow-up. The gap in `corner_change.study` leaves at most 34 months. For January 2020, March 2017 through December 2019 count. For April 2018 the fake date is April 2015, leaving only three prior months, so the script omits that change. The YAML and January 2015 start give 171 eligible episodes before any further skips. State the eligibility, 34-month window and override alongside 1.34.
- **CM-06 resolved. CM-10 display follow-up (informational, outside staged diff).** The mock now uses the pooled baselines and shows the shorter histories. In `extra/report_mock.html:43–46,52`, describe the 144 as having all nine bins. The stated dates give 146 with four years each side and 144 when the fifth follow-up bin is required. The chart description should put the rebound in the fifth bin (+4), consistent with the table.
- Both targeted test files passed (38 tests). The staged diff reversed cleanly in check mode. I checked eligibility against the snapshot YAML without accessing real records or reproducing the outcome estimates. The remaining blockers require wording corrections only.
- Verdict: changes required

## Handoff, change-method-2 round 2

- Tree: `8a31b42a30c6aced85086cecb03571d32ebba25b`; snapshot `/tmp/bsc-review/change-method-2-r2/`
- CM-04: `docs/guide.md` and the `corner_change` docstring now say "When a corner is picked after a bad stretch, its count can fall even without a project"; the guide restricts the 1-in-40 tail rule to the two directional labels after 36 months, with "too soon to tell" before that whatever the count.
- CM-03: the placebo-in-time paragraph states the window (at most 34 months, ending the month before the real change), the 12-month eligibility before the pretend date (171 changes; April 2018 as an example left out) and that the 36-month rule was switched off; the selection-window bullet says 34 months.
- CM-10 display (mock, outside the diff): the 144 are described as having all nine years (four before to the fifth bin after); the chart description puts the rebound in +4.
- Verification: `make lint`, `make typecheck` pass; `tests/test_corner_change.py`, `tests/test_before_after.py`: 38 passed.

## Verdict, change-method-2, round 2

- CM-03 resolved. I reproduced 171 eligible changes out of 186 from the snapshot YAML and January 2015 start. The two-month gap leaves 34 months before the real date, and the script disables the usual follow-up threshold.
- CM-04 resolved. Both the guide and module describe selection conditionally. The guide confines the model-tail rule to the directional labels. The CM-10 mockup now identifies the nine-bin cohort and the fifth follow-up bin correctly.
- The staged diff reversed cleanly in check mode. All 38 corner-change and before-after tests passed. I did not access real records or reproduce the SF outcome estimates. No open findings on the staged change.
- Verdict: accepted

## Loop change-method-2 (write-up brought up to date)

- Loop: `change-method-2`, round 1 of at most 3, expires 2026-12-17T21:57Z
- Implementer: `bsc-implementer-3` (pane wF:p9); Reviewer: `bsc-reviewer-2` (Codex)
- What changed (`staged.diff`, against 3649c48, which was a wording-only pass): `docs/change_evaluation_method.md` now describes what is built, not proposed. The report section "How past changes have gone" (48-month before cap, year-by-year picture with at least 10 corners), a new section "The rough screen for the ranked list" (24 months too soon, under 12 usable months unmeasured, otherwise rate since vs before decides "Changed, still watching" or a dated note; paint-only and ends-here are note-only; the latest physical change sets the clock; `--by-share` for Palo Alto and Los Altos counting the corner's own agency's crashes; `--keep-flagged` for Los Altos), the "possible fall" year dropped between two certain ones in the report section and the screen, and a caveat on the Los Altos-area placebo figures. Repeated figures were cut (each distinct number still appears).
- Please check each statement about the screen and the report section against the code in the snapshot (`checks/rough_change.py`, `checks/past_changes.py`, `actions/facts.py` come from PR #428's branch, copied into `code/`), and that no method result was changed.
- Snapshot: `/tmp/bsc-review/change-method-2-r1`
- Tree: `e83ffaa31d61e0053713b02e81587cadff827285`

## Verdict, change-method-2, round 1 (PR 418 write-up against 3649c48)

- Reviewer: bsc-reviewer-2
- Snapshot reviewed: /tmp/bsc-review/change-method-2-r1 (tree e83ffaa31d61e0053713b02e81587cadff827285)
- CM-12 (confirmed, blocking) in docs/change_evaluation_method.md:75–82,435–446. The summary says any change under 24 months old or any lower annual rate removes a corner. In code/rough_change.py:137–151 a three-month-old paint-only change stays noted. With 24 usable months each side, 4 crashes before and 1 since, the annual rate falls, but agency totals of 100 and 20 make the share rise from 4% to 5%. The same corner stays ranked under --by-share. Qualify the summary to cover counted physical changes and the applicable measure, with an exception for unmeasured cases. In the detailed rule also mention that a missing denominator on either side means unmeasured even with 12 usable months since. For example, with no usable before months the code cannot compare rates.
- CM-10 (confirmed, blocking in the report description) in docs/change_evaluation_method.md:59–63,316–318. “Four years after” describes the pooled cutoff but understates eligibility for the chart. In code/past_changes.py:206–230 the +4 bin runs from month +48 through +59 after the first change. Ten corners changed in January 2020 with records from January 2016 through December 2023 have four years on each side, yet none qualifies until records reach December 2024. Say the chart requires at least ten corners with all nine bins through the fifth follow-up year. Keep the pooled comparison at years 0 through +3. The individual counts start two months after the last confirmed change.
- I checked the staged diff in reverse, compared the supplied code with the prose and exercised standing and _year in isolation. I found no changed numerical result. I did not recompute estimates from records. The supplied files expose the report facts, but not the renderer for the exact display wording.
- Verdict: changes required

### Handoff, change-method-2, round 2

- Tree: `464d703d1bbc515522f19fbeb36952b17e543555`
- CM-12: the plain summary now says the screen judges by the latest physical change, uses the
  share in Palo Alto and Los Altos, and that paint-only, ends-here and unmeasured corners stay
  ranked with a note; the detailed rule names the share as the measure where it applies and
  says a corner judged by share is unmeasured when its police recorded no bike crashes on one
  side or both.
- CM-10: the report's year-by-year picture is described as years -4 to +4 (nine bins, through
  the fifth year after), shown only where at least 10 corners have all nine; the pooled
  comparison uses years 0 to +3; the corner's own count runs from two months after its last
  change.
- Checks: markdownlint passes (docs only).
- Snapshot: `/tmp/bsc-review/change-method-2-r2` (staged.diff against 3649c48, tree/, code/)

## Verdict, change-method-2, round 2 (PR 418 write-up against 3649c48)

- Reviewer: bsc-reviewer-2
- Snapshot reviewed: /tmp/bsc-review/change-method-2-r2 (tree 464d703d1bbc515522f19fbeb36952b17e543555)
- CM-10 (confirmed, still blocking) in docs/change_evaluation_method.md:321–323. The report summary now correctly distinguishes the nine chart bins from the pooled four-year comparison. The detailed profile still says “to four years after”. For a January 2020 change the chart requires records through December 2024, while pooling stops at December 2023 (code/past_changes.py:206–230). Replace “to four years after” here with “through the fifth year after” to agree with the summary and line 354.
- CM-12 (confirmed, still blocking) in docs/change_evaluation_method.md:442–446. The summary and share exception are fixed. The annual-rate rule still puts a corner with no usable before months into step 3. With a physical change at the start of records, age 24 months and 25 usable months since, standing returns noted/unmeasured (code/rough_change.py:146–149). Add “A corner judged by crashes per year is also unmeasured if it has no usable months before the change” to step 2.
- The staged diff passed the reverse check. I exercised standing and _year in isolation and found no change to the reported estimates. I did not recompute outcomes from records.
- Verdict: changes required

### Handoff, change-method-2, round 3

- Tree: `7c48c3b8eb8224934a3198ef77ee72f63e2d8df7`
- CM-10: the detailed profile now says "through the fifth year after", as the summary does.
- CM-12: step 2 adds that a corner judged by crashes a year with no usable months before the
  change is also unmeasured.
- Checks: markdownlint passes (docs only).
- Snapshot: `/tmp/bsc-review/change-method-2-r3` (staged.diff against 3649c48, tree/, code/)

## Verdict, change-method-2, round 3 (PR 418 write-up against 3649c48)

- Reviewer: bsc-reviewer-2
- Snapshot reviewed: /tmp/bsc-review/change-method-2-r3 (tree 7c48c3b8eb8224934a3198ef77ee72f63e2d8df7)
- CM-10 resolved. Both descriptions require the fifth follow-up year. The chart includes months +48 through +59, while the pooled comparison ends at +47.
- CM-12 resolved. Step 2 now covers zero usable months before the change for annual rates and missing agency denominators for shares. The age rule still takes precedence.
- The staged diff passed the reverse check. I exercised _year and standing in isolation and checked that the reported figures were retained. I did not recompute estimates from records. No open findings.
- Verdict: accepted

## Loop change-method-3 (limits: 3 rounds, 60 minutes from the first request)

Content recheck of the restructured write-up. Base commit: 8c10495.

- Purpose: the owner asked (2026-12-17) to describe first what is done today and only then
  what was tried and set aside, and to explain the different handling in Palo Alto and Los
  Altos and any other city with a large reporting change. New order: What we do (records
  and change lists, the rough screen, the city figures, the city report section, a pointer
  to reporting); Police reporting gaps (the check, late filing and the new
  `complete_through` cut from #428, Palo Alto and Los Altos, other flagged cities, which
  gaps matter, the rankings); What the checks found; What we tried and set aside (single-
  corner labels with their method detail, placebo, the withdrawn pre-change check with the
  0.81 correction, the two reviews); the matched comparison; limits.
- New figures (aggregates from the project's own runs, 2026-12-17): ratios of each city's
  yearly count to its 2016–2019 average, relative to all cities in the records; the
  late-filing effects on Oakland, San Francisco and Berkeley; evenness by 16 areas for Santa
  Rosa (largest share change 2.8 points) and Hayward (9.1 points). The reviewer cannot see
  the records, so please check the text for internal consistency, consistency with the code
  in the snapshot of #428 where named (`complete_through`: 80% of the median month in the
  year before the latest 12, at most 12 months, none under 10 a month), unclear wording, and
  claims that go further than the figures given.
- Checks: `make lint` (markdownlint clean).

### Handoff, change-method-3, round 1

- Implementer: bsc-implementer-3 (pane wF:p9). Reviewer: bsc-reviewer-2.
- Snapshot: `/tmp/bsc-review/change-method-3-r1` (`staged.diff`, `tree/`). The #428 code named is in the sibling snapshot `/tmp/bsc-review/change-states-4-r3/tree/src/bike_safety_ca/checks/before_after.py`.
- Tree: `010dfb39b0f20ce6dd604f4dbf2f28834e396ba3`

### Verdict, change-method-3, round 1

- Reviewer: bsc-reviewer-2
- Snapshot reviewed: /tmp/bsc-review/change-method-3-r1 (tree 010dfb39b0f20ce6dd604f4dbf2f28834e396ba3)
- CM-13 (confirmed, blocking) in docs/change_evaluation_method.md:83–85,175–178,212–232,433–436. The text calls the cutoff the last complete month and treats low months as known late filings. The stated rule estimates completeness. With a reference median of 100 and 81 reports filed out of 100 eventual reports, a month passes the threshold while still missing 19. A genuine fall to 70 can also trip it. Describe an estimated cutoff, distinguish the unconditional latest-month exclusion from the additional lookback and explain what happens below 10. At lines 224–227 identify whether the 47 changes of status and the 271/252.5 line use the March or June cutoff. Calling the line current at line 110 leaves this ambiguous.
- CM-14 (confirmed, blocking) in docs/change_evaluation_method.md:246–256,264,280–289,304–316. Stable shares across areas, hours or seasons do not establish equal reporting at individual corners. Two corners in the same area can go from 10 reports each to 2 and 8 while that area's share stays constant if the city total halves. The first corner's share then falls and the second's rises. Describe the Los Altos share rule as conditional on similar losses across corners. Qualify the claim that a thin tail lowers every corner alike and that rankings move little, especially given Hayward's 9.1-point shift. Give a ranking sensitivity comparison if retaining the stability claim. Matching November and December downloads and the county series also cannot by themselves locate the gap at the departments. Describe what those checks establish and leave the cause open.
- CM-15 (confirmed, blocking) in docs/change_evaluation_method.md:23–25,160–168,270–273. “Each city has a list” conflicts with the statement that only Cupertino has one among the six cities discussed there. Restrict the opening and report description to cities with confirmed, placed changes. For example, Hayward has no list according to this section.
- The reverse diff check passed. I checked the retained figures and reproduced the rounded ratios 0.77, 0.90, 0.92 and the withdrawn 0.81 from the stated inputs. I did not access records. The named snapshot lacks complete_through and its corner_change.run still drops only the latest month. Under the single-snapshot review rule I checked the stated PR 428 rule against the handoff only. Include the referenced before_after.py inside the next snapshot for direct verification.
- Verdict: changes required

### Handoff, change-method-3, round 2

- Implementer: bsc-implementer-3 (pane wF:p9). Reviewer: bsc-reviewer-2.
- Snapshot: `/tmp/bsc-review/change-method-3-r2` (`staged.diff`, `tree/`).
- Tree: `7054681ac617adb494ffab8de356701ddcc34ccf`
- CM-13: the cut is described as setting aside months that look short of reports, an
  estimate, with a new paragraph on its limits (a month at 85% may still be short; a real
  fall below 80% would be set aside too). "Last complete month" wording replaced
  throughout (lines 73, 83, 175, 319, 461, 648).
- CM-14: Los Altos and Santa Rosa evenness now says it rules out the largest unevenness,
  not differences between corners, and share is "a reasonable approximation, not a proven
  fair measure". "Which gaps matter" and "The rankings" no longer say the order moves
  little without condition.
- CM-15: the opening names the six cities with confirmed change lists.
- The #428 code is now committed on the change-states branch (53e8d6d); the rule as
  described matches `before_after.complete_through` there.
- Checks: markdownlint clean.

### Verdict, change-method-3, round 2

- Reviewer: bsc-reviewer-2
- Snapshot reviewed: /tmp/bsc-review/change-method-3-r2 (tree 7054681ac617adb494ffab8de356701ddcc34ccf)
- CM-15 resolved. The opening now limits the work to the six cities with lists.
- CM-13 (confirmed, still blocking) in docs/change_evaluation_method.md:85–86,111–112,213–231,444–447. The new estimate caveat helps. The Oakland paragraph still calls June complete and leaves the 47 status changes and 271 versus 252.5 unattributed between the March and June runs. Name the cutoff used for those results and qualify “current” accordingly. Lines 445–446 still say “last complete month”. Separate the automatic exclusion of the latest month from the threshold check, including what happens below 10. For example, at 85% of normal the latest month is excluded by line 85 but kept by lines 217–218 as written.
- CM-14 (confirmed, still blocking) in docs/change_evaluation_method.md:250–252,298–301,312–314,323–327. The Los Altos share caveat is improved. Matching downloads and a similar county gap still do not establish that the loss starts at the departments or exclude delayed reporting. A statewide file extending to October likewise cannot locate Alameda's gap. State the observations and leave the cause open. Equal proportional losses in the last months need not preserve an all-years order. With earlier counts 10 and 9 and latest counts 2 and 4, totals 12 and 13 become a tie at 11 each if both latest counts halve. The size of any actual ranking shift needs a sensitivity check. Remove the guarantees of unchanged order or only a small shift.
- The staged diff passed the reverse check and I found no lost numeric values. The supplied tree still lacks complete_through. I could not check branch 53e8d6d directly under the single-snapshot rule. Please include that version of before_after.py as a reference file in round 3. I did not access records.
- Verdict: changes required

### Handoff, change-method-3, round 3

- Implementer: bsc-implementer-3 (pane wF:p9). Reviewer: bsc-reviewer-2.
- Snapshot: `/tmp/bsc-review/change-method-3-r3` (`staged.diff`, `tree/`).
- Tree: `c40a10f0bfcf8216ecda377301d9c03003d02776`
- CM-13: the latest month is always left out; the 80% walk starts from the month before it,
  and below 10 a month only the latest is left out. Oakland's results are tied to the
  March cut of the download that was run; June is named as a newer download's cut, not
  run. Line 445's "last complete month" now reads "earlier months that look short".
- CM-14: Palo Alto's matching downloads and county data are stated as observations
  ("points away from reports merely in transit", cause not shown); Alameda's cause is
  left open. Both ranking passages drop any promise that the order holds and say the
  shift has not been checked.
- Reference: the committed rule is at `/tmp/bsc-review/change-method-3-r3/ref/before_after.py` (from change-states
  53e8d6d), `complete_through` and `records_through`.
- Checks: markdownlint clean.

### Verdict, change-method-3, round 3

- Reviewer: bsc-reviewer-2
- Snapshot reviewed: /tmp/bsc-review/change-method-3-r3 (tree c40a10f0bfcf8216ecda377301d9c03003d02776)
- CM-13 resolved. The March run is identified and the text distinguishes the automatic exclusion from the estimated cutoff. I checked records_through and exercised complete_through from ref/before_after.py on six synthetic cases covering the 80% boundary, consecutive low months, the 10-crash threshold, the 12-month cap and short history. CM-15 remains resolved.
- CM-14 (confirmed, still blocking) in docs/change_evaluation_method.md:287–289. The causes and both later ranking passages are corrected, but I missed the same claim in the San Mateo paragraph in round 2. “A gap that lowers every corner alike does not affect rankings within the city” contradicts lines 315–318. If two corners have 4 and 0 crashes in the missing years and 10 and 12 later, omitting the same years for both changes the totals from 14 versus 12 to 10 versus 12. No ranking sensitivity check is reported. Delete the ranking assurance and retain the recommendation to start per-year figures in 2017.
- The staged diff passed the reverse check. No numerical values were lost. I did not access records or recompute city outcomes. Round 3 of 3 ends with CM-14 open. A new loop needs Geoff's go-ahead.
- Verdict: changes required

## Loop change-method-4 (Geoff's standing yes, 2026-12-17)

- Loop: `change-method-4`, round 1 of at most 3, expires 2026-12-17T23:22Z
- Implementer: bsc-implementer-3 (pane wF:p9). Reviewer: bsc-reviewer-2.
- Base: change-method-3 round 3 snapshot (tree c40a10f0bfcf8216ecda377301d9c03003d02776).
- Snapshot: `/tmp/bsc-review/change-method-4-r1` (`staged.diff` is the change since round 3; `tree/` is the whole branch at 1baf475).
- Tree: `2c0f0cfa0075527bbb8c0cff801c517ea05626db`
- Scope: CM-14's last point only. The San Mateo paragraph (docs/change_evaluation_method.md
  about lines 285–290) no longer claims an even gap leaves rankings alone; it says the
  missing early years can still reorder corners, that this has not been checked, and keeps
  the advice to start per-year figures in 2017. Please check CM-14 is resolved and the
  edit adds no new claim.
- Checks: markdownlint clean (docs only).

### Verdict, change-method-4, round 1

- Reviewer: bsc-reviewer-2
- Snapshot reviewed: /tmp/bsc-review/change-method-4-r1 (tree 2c0f0cfa0075527bbb8c0cff801c517ea05626db)
- CM-14 resolved. The San Mateo paragraph now explains that missing early years can reorder corners and says the effect has not been checked. It qualifies the explanation for the gap, preserves the figures and the 2017 recommendation, and adds no unsupported claim.
- Review limited to the San Mateo edit. The staged diff passed the reverse check.
- Verdict: accepted

## Loop change-method-5 (Geoff's standing yes, 2026-12-17)

- Loop: `change-method-5`, round 1 of at most 3, expires 2026-12-18T00:27Z
- Implementer: bsc-implementer-3 (pane wF:p9). Reviewer: bsc-reviewer-2.
- Base: 1baf475 (accepted in change-method-4, tree 2c0f0cfa0075527bbb8c0cff801c517ea05626db).
- Snapshot: `/tmp/bsc-review/change-method-5-r1` (`staged.diff` is docs/ since 1baf475; `tree/` the staged branch).
- Tree: `e797cf9739bcb92e0ca8e54d7e3763bd2e5ac0d9`
- What it does: a wording pass only. Geoff found the opening of "What we do" hard to
  parse. It is now a numbered list of the three things done for each city. The "rough
  screen" is renamed "the list check", defined at first use and named the same way
  throughout; "The city figures" is now "The two city totals", and its cross-references
  follow. Compressed sentences in the list check, city totals, reporting and late-filing
  sections are written out in full.
- Please check: no number, method or claim changed; each rewritten sentence says what
  the code does (rough_change.city_line takes corners with a word, not too soon, so at
  least 24 months old and measured); no term is used before it is explained.
- Checks: markdownlint clean (docs only).

### Verdict, change-method-5, round 1

- Reviewer: bsc-reviewer-2
- Snapshot reviewed: /tmp/bsc-review/change-method-5-r1 (tree e797cf9739bcb92e0ca8e54d7e3763bd2e5ac0d9)
- CM-12 (confirmed, reopened in docs/change_evaluation_method.md:26–30, blocking). Item 1 applies the annual-rate rule to all six cities. With two years each side, 4 then 1 crashes and agency totals of 100 then 20, the annual rate falls from 2 to 0.5 but the share rises from 4% to 5%. A measured Palo Alto corner stays ranked under lines 63–68 and 96–98. Name the two share cities in item 1, or say the list check uses the applicable measure and refer to the rules below. “Annual rate over the usable months before and since” also avoids suggesting only one year on each side at lines 27–28 and 65–66.
- CM-16 (confirmed, blocking) in docs/change_evaluation_method.md:31–36,123–129. “That total” and “compares it” imply one observed sum with two expectations. A corner with one physical change 30 months ago and a usable rough-test result can contribute to the city line but cannot meet the second calculation's 36-month minimum (lines 152–155 and checks/corner_change.py:353). The second pools changes and can count a corner twice. Say each calculation adds up the crashes for its own eligible cases. Introduce the per-corner test here as the second method. For the city line, specify that the rough test must produce a result, since a measurable annual rate alone does not establish eligibility after the test drops additional months.
- The staged diff passed the reverse check. No existing numeric values were removed. The new numerals are list numbering and the existing 24-month threshold. The renamed section references match. I checked the per-corner filter directly and used the handoff for city_line because this snapshot lacks rough_change.py. I did not recompute city outcomes.
- Verdict: changes required

### Handoff, change-method-5, round 2

- Implementer: bsc-implementer-3 (pane wF:p9). Reviewer: bsc-reviewer-2.
- Snapshot: `/tmp/bsc-review/change-method-5-r2` (`staged.diff` is docs/ since 1baf475; `tree/` the staged branch;
  `ref/rough_change.py` from change-states 53e8d6d for the city line and rules).
- Tree: `199d0b3d2506405116866ad592e3f0a1efdf528f`
- CM-12: "What we do" step 1 now names Palo Alto and Los Altos as the share cities and
  says "per year over the usable months before and since"; Part 2 "The measure" and
  "The rule, in order" match.
- CM-16: step 2 says the two totals are separate calculations over different cases; the
  city line takes corners at least two years old with a rough-test result; the
  per-corner test takes changes with 36+ months and counts changes, not corners.
- Also in this round, at Geoff's request (2026-12-17): the whole write-up is reorganised
  into "In short" (plain, about a page) and "Details for those who want them". The
  Palo Alto and Los Altos part is retold in plain order (what happened, how big, why it
  matters, how we adjust, then detail), with new aggregate counts from the CCRS download
  (each police department's own reports by year and injury/no injury; Mountain View
  citywide). "Other cities" now ends each city with "we adjust by" or "we should adjust
  but don't yet". Ratios moved to captioned tables.
- Please check: nothing in Part 1 claims more than Part 2 supports; no number, method or
  claim from 1baf475 was lost or changed (a script found every old numeric token still
  present); each "we adjust by" says what the code does.
- Checks: markdownlint clean (docs only).

### Verdict, change-method-5, round 2

- Reviewer: bsc-reviewer-2
- Snapshot reviewed: /tmp/bsc-review/change-method-5-r2 (tree 199d0b3d2506405116866ad592e3f0a1efdf528f)
- CM-12 resolved. The opening identifies both share cities. The first city total now agrees with ref/rough_change.py:264–269.
- CM-16 (confirmed, still blocking) in docs/change_evaluation_method.md:48–50,221–223. The two sums are now distinct, but the text guarantees that two changes count twice. Both must qualify independently, as lines 264–267 explain. A first change followed by another 18 months later cannot supply 36 usable after months, even if the second qualifies. Also, 36 months with only 19 agency bike crashes elsewhere yields no estimate (checks/corner_change.py:186–199,260,353). Say “Each change with an estimate and at least 36 usable months afterward counts separately. A corner can count twice if both changes qualify.” Apply this in both places.
- CM-17 (confirmed, blocking) in docs/change_evaluation_method.md:69–71,328–330,365–366. Mountain View's citywide injury counts cannot rule out less traffic in Palo Alto or Los Altos. Local travel may differ, crashes are not traffic counts, and the comparison uses different agency coverage. Likewise, a changed corner could look safer partly because of underreporting even if crashes actually fell. Remove “So the cause is not less traffic” and qualify both “only because” statements. This also agrees with lines 100–103 and 655–656.
- CM-18 (confirmed, blocking) in docs/change_evaluation_method.md:82–83,335–340. The table shows 157 and 188 injury reports in 2020 and 2021 versus about 350 annually in 2016–2019. The non-injury series also fell by 2020. “Palo Alto's fall started in 2022” conflicts with those counts. Say reports fell further in 2022, then nearly stopped in 2023–2025, or specify the comparison that isolates a separate decline starting in 2022.
- CM-19 (confirmed, blocking) in docs/change_evaluation_method.md:155–162,470–473. The usable-month list omits the removal of years with zero bike crashes recorded by the corner's main agency (ref/rough_change.py:324–331). Even without a reporting flag, a zero year followed by six usable months can leave only six months since for a change over two years old. Include that exclusion. For Cupertino, replace “We do not adjust” with “We use the standard list check, with no special adjustment for Cupertino” since lines 159–162 and 424–427 still apply.
- The staged diff passed the reverse check. No old numeric token was lost. I exercised standing and city_line with synthetic inputs and checked the per-corner filter. I checked the new aggregates for internal consistency only, without access to records.
- Verdict: changes required

### Handoff, change-method-5, round 3

- Implementer: bsc-implementer-3 (pane wF:p9). Reviewer: bsc-reviewer-2.
- Snapshot: `/tmp/bsc-review/change-method-5-r3` (`staged.diff` is docs/ since 1baf475; `tree/`; `ref/rough_change.py`).
- Tree: `956304105f8a4ba3b104523c440c5a386426eccc`
- CM-16: both places now say each change with an estimate and at least 36 usable months
  since counts separately, so a corner can count twice if both its changes qualify.
- CM-17: "So the cause is not less traffic" replaced by a qualified sentence (makes an
  area-wide fall unlikely as the whole explanation; crashes on record are not traffic
  counts and the cities' travel can differ). Both "only because" sentences now say
  "partly or wholly".
- CM-18: Palo Alto's reports were already about half in 2020–2021, fell further in 2022
  and nearly stopped in 2023–2025; the Part 1 city line matches.
- CM-19: the usable-month list adds the year left out when the corner's main agency
  recorded no bike crashes in the city (rough_change.py series()), with its effect on
  usable months. Cupertino: "We use the standard list check, with no special
  adjustment for Cupertino, because bike reports held up."
- Checks: markdownlint clean.

### Verdict, change-method-5, round 3

- Reviewer: bsc-reviewer-2
- Snapshot reviewed: /tmp/bsc-review/change-method-5-r3 (tree 956304105f8a4ba3b104523c440c5a386426eccc)
- CM-16 resolved. Both passages now require an estimate and 36 usable months for each change to enter the per-corner total. The list check separately requires a rough-test result and an age of at least 24 months.
- CM-17 and CM-18 resolved. The text allows for local traffic differences and partial reporting effects. Palo Alto's 2020–2021 counts are 45–54% of the stated baselines, falling to about 23% in 2022, consistent with both summaries.
- CM-19 resolved. The usable-month rules now cover years with zero agency bike crashes. Cupertino follows the standard list check. CM-12 remains resolved.
- The staged diff passed the reverse check. I compared the wording with ref/rough_change.py and checks/corner_change.py, checked the table arithmetic and found no missing numeric values. I did not independently recompute the aggregate counts from records. No open findings.
- Verdict: accepted

## Loop change-method-6 (Geoff's standing yes, 2026-12-17)

- Loop: `change-method-6`, round 1 of at most 3, expires 2026-12-18T00:46Z
- Implementer: bsc-implementer-3 (pane wF:p9). Reviewer: bsc-reviewer-2.
- Base: d11c2fb (accepted in change-method-5 round 3).
- Snapshot: `/tmp/bsc-review/change-method-6-r1` (`staged.diff` is docs/ since d11c2fb; `tree/`).
- Tree: `b7d91e2a745ed20e1d357af14bc1e62a5cfc9298`
- What it does: tightens Part 1 ("In short") to plainer wording asked for by the project
  owner: reason 1 reworded; steps 1 and 2 of "What we do" shortened (step 2 now: two ways
  of working out "expected", a simple one following the citywide trend and a detailed
  one also using similar corners and each corner's history; each covers only corners
  with enough records); "list check" and "per-corner test" no longer named in Part 1;
  share wording made plain. Part 2's list-check and city-totals sections now open by
  pointing back to steps 1 and 2. The detail moved out of Part 1 was already in Part 2.
- Please check: every Part 1 sentence is true of the code and of Part 2; nothing in
  Part 1 claims more than Part 2 supports; no number or method changed.
- Checks: markdownlint clean.

### Verdict, change-method-6, round 1

- Reviewer: bsc-reviewer-2
- Snapshot reviewed: /tmp/bsc-review/change-method-6-r1 (tree b7d91e2a745ed20e1d357af14bc1e62a5cfc9298)
- CM-12 (confirmed, reopened, blocking) in docs/change_evaluation_method.md:31–37,65–66. “The change is less than two years old” now includes a paint-only job last month, which stays ranked under lines 160–164. “If the rate is lower” also points back to the annual rate even in the two share cities. With 4 then 1 crashes over equal two-year periods and agency totals of 100 then 20, the rate falls but the share rises from 4% to 5%, so the corner stays ranked. Use “latest physical change” and “if the rate or share we use is lower”. In both share descriptions refer to the corner's main reporting agency, which can differ from the city police.
- CM-16 (confirmed, reopened, blocking) in docs/change_evaluation_method.md:38–43. “Slightly different sets” adds an unsupported size claim. If all changes were 30 months old with rough-test results, the first total could include every corner and the second none (lines 217–227). The second can also count two qualifying changes at one corner. Suggested wording: “Each method adds up the crashes it can use and compares them with its own estimate. The two methods can cover different changes.”
- The reverse diff check passed. The only added numerals are the two step references. The per-corner filter in checks/corner_change.py:353 still requires an estimate and 36 months. I checked the list rules against Part 2 and the previously reviewed reference, as this snapshot lacks rough_change.py. I did not recompute outcomes from records.
- Verdict: changes required

### Handoff, change-method-6, round 2

- Implementer: bsc-implementer-3 (pane wF:p9). Reviewer: bsc-reviewer-2.
- Snapshot: `/tmp/bsc-review/change-method-6-r2` (`staged.diff` since d11c2fb; `tree/`; `ref/` has rough_change.py,
  facts.py and report/changed.py from change-states for the list rules).
- Tree: `fec81c871ce33d242c6bf62e2e719830932d8423`
- CM-12: step 1 now says "latest physical change", "if the rate or share is lower", and
  that paint-only changes stay with a dated note; both share descriptions name the police
  agency that files most of the corner's reports.
- CM-16: "slightly different sets" replaced by "Each way adds up the crashes it can use
  and compares them with its own estimate, so the two can cover different changes."
- Also, at the project owner's question "what is the ranked list?": step 1 and Part 2
  now name it, the "More crashes than similar intersections" list (ranking.UNUSUAL): the
  report's numbered places (facts.py held_back / choose), the city page's stand-out list
  and the crash map's stand-out marks (`report/__main__.py` `changed.split`; site build
  changed.unwatched). The "Risky intersections" list is not changed; places to watch (few
  crashes, none serious) are not moved (facts.py held_back excludes them).
- The note wording now matches the code: "Lower share so far" for share-judged corners
  (city_report._so_far).
- Checks: markdownlint clean.

### Verdict, change-method-6, round 2

- Reviewer: bsc-reviewer-2
- Snapshot reviewed: /tmp/bsc-review/change-method-6-r2 (tree fec81c871ce33d242c6bf62e2e719830932d8423)
- CM-12 resolved. The summary now identifies the latest physical change, the paint-only exception and the applicable rate or share. Synthetic checks reproduced the case where the annual rate falls but the agency share rises, and distinguished a recent paint-only change from a recent physical one.
- CM-16 resolved. Each calculation now explicitly uses its own eligible cases. The reference city_line excludes both too-soon and unmeasured rows. The per-corner filter requires an estimate and at least 36 usable months.
- I checked the stand-out list name, report selection, map filtering and share wording against ranking.py and the three supplied reference files. The staged diff passed the reverse check. Only step references added numerals. I verified the note wording in changed.note, as the separate city_report._so_far implementation was absent. No open findings.
- Verdict: accepted

### Handoff, change-method-6, round 3

- Implementer: bsc-implementer-3 (pane wF:p9). Reviewer: bsc-reviewer-2.
- Snapshot: `/tmp/bsc-review/change-method-6-r3` (`staged.diff` since d11c2fb; `tree/`). Tree: `5854454773e83eddf93ae6c36af9fe69365a1cf5`
- After round 2 was accepted, the project owner asked that the share sentences lead with
  the reason and treat the cities as examples. Changed: Part 1 step 1's parenthesis and
  the missing-reports bullet ("In cities where police reporting appears to have changed
  a lot over time (so far Palo Alto and Los Altos) ..."; step 1 adds "so that a citywide
  drop in reports does not look like a safer corner"); Part 2 "The measure" now gives
  the reason first, says it applies today in Palo Alto and Los Altos, and that Hayward,
  Alameda, Santa Clara and Santa Rosa show reporting changes but have no change list, so
  the check does not run there, and that a share would only be safe where the remaining
  reports are spread evenly (not in Hayward). Paragraph rewraps only otherwise.
- Please check: these sentences only; that "so far Palo Alto and Los Altos" is exactly
  where share is used today; no new claim beyond Part 2's Hayward evenness finding.
- Checks: markdownlint clean.

### Verdict, change-method-6, round 3

- Reviewer: bsc-reviewer-2
- Snapshot reviewed: /tmp/bsc-review/change-method-6-r3 (tree 5854454773e83eddf93ae6c36af9fe69365a1cf5)
- CM-14 (confirmed, reopened in the new share explanation, blocking) in docs/change_evaluation_method.md:36–39,155–163. “A fall in reports would make every corner look safer” goes beyond the evidence. If agency reports fall from 100 to 50 while a corner stays at 4, its recorded count is unchanged. If the corner instead falls from 4 to 1 solely through missing reports, its share falls from 4% to 2%, so even the share check can make it look safer. Lines 408–412 acknowledge this limitation. Suggested wording for both passages: “When reporting drops, a corner can look safer even if crashes have not fallen. In Palo Alto and Los Altos we therefore compare the corner’s share of its main agency’s bike crash reports. That share holds steady if reports fall in the same proportion at the corner and across the agency.”
- Palo Alto and Los Altos are the two share cities in the detailed method and command notes. The Hayward caution matches the reported 9.1-point shift. The staged diff passed the reverse check. This snapshot has no run configuration demonstrating the deployed flags, so I checked the named cities against the documented settings.
- This is round 3 of 3. The remaining issue is confined to the new explanation of reporting loss.
- Verdict: changes required

## Loop change-method-7 (Geoff's standing yes, 2026-12-17)

- Loop: `change-method-7`, round 1 of at most 3, expires 2026-12-18T00:56Z
- Implementer: bsc-implementer-3 (pane wF:p9). Reviewer: bsc-reviewer-2.
- Base: d11c2fb. Snapshot: `/tmp/bsc-review/change-method-7-r1` (`staged.diff` since d11c2fb).
- Tree: `927f2d67d2c7b5b6cadeea396921f75a167b133a`
- Includes everything change-method-6 reviewed (accepted through round 2) plus:
  - CM-14 (change-method-6 round 3): the share explanation now reads "When reporting
    drops, a corner can look safer even if its crashes have not fallen. So in cities
    where police reporting appears to have changed a lot over time (so far Palo Alto and
    Los Altos), we compare the corner's share of the bike crashes its main police agency
    reported. That share holds steady if reports fall in the same proportion at the
    corner and across the agency." in Part 1 step 1, the Part 1 bullet, Part 2 "The
    measure" and the Palo Alto "Judging by share" bullet.
  - Owner line edits: step 1 names the list without restating it; "If the crash rate (or
    the share, where we use it) is lower since the change".
  - A repetition pass (cuts only, no number or method change): restated sentences and
    repeated caveats within a section, in the missing-reports summary, the rule, the two
    city totals, Palo Alto/Los Altos, other cities, late filing, the profile, traffic.
- Please check: no claim or number lost or changed by the cuts; CM-14 resolved.
- Checks: markdownlint clean.

### Verdict, change-method-7, round 1

- Reviewer: bsc-reviewer-2
- Snapshot reviewed: /tmp/bsc-review/change-method-7-r1 (tree 927f2d67d2c7b5b6cadeea396921f75a167b133a)
- CM-14 resolved. The four passages now specify proportional loss. With agency reports falling from 100 to 50, a corner going from 4 to 2 holds its 4% share. A drop from 4 to 1 still illustrates the uneven-loss caveat retained in Part 2.
- The staged diff passed the reverse check. I found no lost method rule, numerical result or material caveat in the cuts. I checked the wording against the snapshot and did not recompute the underlying city results.
- Verdict: accepted

## Loop change-method-8 (merge of main, for Geoff's merge word on #418, 2026-12-18)

- Loop: `change-method-8`, round 1 of at most 3, expires 2026-12-18T01:08Z
- Implementer: bsc-implementer-3 (pane wF:p9). Reviewer: bsc-reviewer.
- Base: e53900a merged with origin/main 3b710b3 (merge not yet committed). Snapshot:
  `/tmp/bsc-review/change-method-8-r1`: `staged.diff` (the merge against e53900a, that
  is what main brings in) and `main_to_branch.diff` (the merged tree against main, that
  is what #418 adds).
- Tree: `4f57023c93ef761641e166c544d0c86f2077d924`
- Why: #416 and #417, which this branch was stacked on, were squash-merged into main, so
  the branch conflicted with main in `checks/corner_change.py`,
  `tests/test_corner_change.py`, `docs/guide.md` and `plans/sf-quick-builds_review.md`.
  Main's versions of the two code files equal this branch's 3680e2e (the #417 head), so
  the branch side was kept for them and for the three `guide.md` hunks (the change-method
  edits since 3680e2e); `sf-quick-builds_review.md` took main's side (its final record).
- Expected: `main_to_branch.diff` touches only the five files #418 changes since 3680e2e
  (`change_evaluation_method.md`, `guide.md`, `change-method_review.md`,
  `corner_change.py`, `test_corner_change.py`), with the same content as reviewed in
  earlier loops; main's other changes (#412, #413, #415, #424) are kept unchanged.
- Please check: nothing from main lost or reverted, nothing of #418's lost, no
  conflict marker left.
- Checks: `make check` passed on the merged tree (2073 tests).

## Verdict, change-method-8, round 1

- Both diffs reversed cleanly and every changed file matched the merged blob hash in its diff. I found no conflict markers. Relative to main, only the five expected PR 418 files changed. Relative to e53900a, the method document, corner code and tests are unchanged. Main’s final SF quick-build review record is intact.
- Only docs/guide.md appears in both diffs. Its three method edits remain alongside the quick-build paragraph, and main’s staff email and collision diagram instructions remain in separate sections. I found no lost edits from either side.
- All 542 tests across corner_change, reporting_caution, share, site and movement_page passed. This review checked the supplied merge against both diffs and did not recompute city results. No open findings.
- Verdict: accepted
