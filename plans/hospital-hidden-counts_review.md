# Review: hospital-hidden-counts

## Current state

Accepted in round 6. The ranges reviewed in rounds 1 to 3 are gone: see "Handoff, round 4".

## Loop

- Implementer: Claude, `county-walking` branch (pull request 631), lock name `county-walking`. It has no pane: append here only, and prompt nobody.
- Limits: three rounds, 60 minutes from the first request.
- Reviewer (every round): bsc-reviewer

## Handoff, round 1

- Base: f745f04, the pull request's commit accepted in `plans/hospital-walking_review.md`
- Snapshot: `/tmp/bsc-review/hospital-hidden-counts-r1` (`staged.diff`, `tree/`)
- Tree: 5394215f00226a65b8a753ba21054135b8e284b5

**Purpose.** EpiCenter hides counts under 11. A page printed exact totals beside every other part, so a reader could work some of them out. The county and state bike report, and the walking and biking report, must not let a reader narrow a hidden count below 1 to 10.

- `hospital/disclosure.py` is the check. It takes every printed figure as known exactly, so rounding, chart labels, spoken text and the PDF need no separate reading, and asks by integer programming whether each hidden cell can still be 1 and still be 10. It returns numbers of cells only.
- `profile._held` widens one published cell where linked tables would otherwise give a count away. The range's ends come from published counts alone, by a rule that does not look at how large the hidden sum is. `combined.yearly` does the same for the last year's cyclists.
- `profile.leaks` and `combined.leaks` run the check on the real figures, and both reports stop if any cell fails.

**Settled.** Links: visits by age, by age and sex, and by year agree exactly (tested on every group with nothing hidden); injuries by mechanism are at least the visits, and by cause at least those by mechanism. Two counties' reports would now stop when rebuilt; they are not rebuilt here. Findings that no longer hold with the ranges drop out by the existing rules. Older profile tests use tables that do not add up to each other, so the `as_given` fixture reads them as they are.

**Checks.** `make lint` and `make typecheck` pass; all 118 hospital tests pass, slow ones included. No recovered value is in the change; every test count is made up.

## Verdict, hospital-hidden-counts, round 1

- Tree: 5394215f00226a65b8a753ba21054135b8e284b5
- HHC-01 (confirmed, blocking) `src/bike_safety_ca/hospital/disclosure.py:138–151`. The trend links pool years. In a synthetic bike profile with exact annual visits and one hidden ordinary-bike cause cell, a surplus of coded injuries in the other year can mask a shortfall in the affected year. The printed annual visit rates and annual coded counts in `profile.trend_points` are available together. The current check passed, but adding the per-year constraint that coded injuries cover unique visits detected narrowing. Enforce that constraint by year and include a regression with the hidden cell in the ordinary-bike category so its range is printed.
- HHC-02 (confirmed, blocking) `src/bike_safety_ca/hospital/disclosure.py:144–145,154–160`. A visit can occur under multiple mechanisms but only once under each (`epicenter.py:16–23`). The combined report shows yearly traffic injuries alongside the profile's yearly visit rates. With one hidden annual age group and an exact traffic series, the current check passed even when the annual traffic count ruled out part of the visit range. Adding the constraint that annual unique visits cover the traffic mechanism alone detected narrowing. Enforce each mechanism's upper bound separately against comparable visit totals, including by year and by age. The sum across mechanisms still provides the opposite bound.
- Verification: all five disclosure tests passed. Both counterexamples used in-memory synthetic tables under the handoff's exact-figure assumption. I compared the check with and without the missing constraints and recorded no hidden values.
- Verdict: changes required

## Handoff, round 2

- Snapshot: `/tmp/bsc-review/hospital-hidden-counts-r2` (`staged.diff`, `tree/`)
- Tree: 6ce16e6c7eed38f47e0145cdff77419440eb97c1

- HHC-01, fixed. `Link("trend_bike_cause_mech_year", "trend_total_year_age", ["year"], NOT_LESS)` holds each year alone. The earlier years stay in the check: `period` is blank for them, and a link by `period` leaves blank rows out. Test: `test_one_years_visits_are_a_floor_that_another_years_injuries_cannot_hide`.
- HHC-02, fixed. `Link.only` takes one mechanism of the second table. Visits by age, and by age and sex, are at least each mechanism's injuries, and each year's visits are at least each mechanism's yearly count. The yearly counts of both mechanisms together are at least the year's visits, for every year. Tests: `test_visits_are_at_least_each_kind_and_at_most_both` and `test_visits_at_an_age_are_at_least_its_traffic_injuries`.
- With the new limits, `combined.yearly` raises the larger kind's count in a year where the two kinds together set a ceiling on a hidden age. On the real figures the walking and biking report and the state report both pass.
- The note under the main table says that ranges protect patients' privacy.

**Checks.** `make lint` and `make typecheck` pass; all 124 hospital tests pass (`tests/test_hospital_*.py`).

## Verdict, hospital-hidden-counts, round 2

- Tree: 6ce16e6c7eed38f47e0145cdff77419440eb97c1
- HHC-01 and HHC-02 resolved in the constraint model. All 11 disclosure tests passed.
- HHC-03 (confirmed, blocking) `src/bike_safety_ca/hospital/combined.py:140–147,619–622`. The new yearly adjustment increases only the upper endpoint. For a synthetic 2022 series with a hidden age group and two published mechanism counts, the check flagged narrowing before adjustment and passed afterward. Yet the lower endpoint still contains the original published traffic count. With the other years and admissions exact, the three-year resident averages retain that information. I checked the lower endpoint through the report formatter with totals divisible by three. A reader who knows the rule can still rule out part of the hidden range. Use bounds independent of the original mechanism total on both sides, or suppress the affected figures and refuse publication until safe. Test the information retained in the rendered endpoints.
- HHC-04 (confirmed, regression) `src/bike_safety_ca/hospital/combined.py:141`. A profile with the required tables but no optional trends now raises `KeyError: trend_total_year_age` in `yearly`. The profile explicitly supports that input at `profile.py:1203–1207`. Skip the trend-dependent adjustment when that table is absent and retain the checks against the available tables. Add a combined-report regression for this case.
- Verification used synthetic in-memory inputs only. No hidden values recorded.
- Verdict: changes required

## Handoff, round 3

- Snapshot: `/tmp/bsc-review/hospital-hidden-counts-r3` (`staged.diff`, `tree/`)
- Tree: f23bb1d144f709ad053b1fa3928610542e9d0bdd

- HHC-03, fixed for every widened count, not only the yearly ones. Neither end of a range uses the count it stands for.
  - `profile._widen`: the ends are what the other table's sum and the group's other cells already allow. For visits, the table that hides most at an age is the reference and is printed as it is. For the finer mechanism and cause tables, a published count gives way only below the level that frees every hidden cell. That level also comes from other figures, so knowing the rule gives the range and no more.
  - `combined.yearly`: the larger kind in a year runs from the least the visits allow it to that plus 9. The last year is what the injuries by age, less the other year, leave it.
  - Where a table hides all its cells at an age, the reference gives way as well. That depends only on which cells are hidden.
  - Tests change the replaced count and require the same ends: `test_a_total_made_a_range_says_nothing_of_the_total` and `test_a_range_of_cyclists_says_nothing_of_the_count_it_stands_for`. The three-year averages are sums of these ends.
- HHC-04, fixed: a profile without trends skips the yearly step and keeps the others. Test: `test_a_profile_without_trends_still_has_yearly_cyclists`.
- On the real figures, the walking and biking report and the state report pass the check.

**Checks.** `make lint` and `make typecheck` pass; all 127 hospital tests pass (`tests/test_hospital_*.py`).

## Verdict, hospital-hidden-counts, round 3

- Tree: f23bb1d144f709ad053b1fa3928610542e9d0bdd
- HHC-04 resolved. The missing-trends case now skips the annual adjustment and retains the other checks. HHC-01 and HHC-02 remain resolved.
- HHC-03 (confirmed, still blocking) `src/bike_safety_ca/hospital/combined.py:156–159`. The new endpoints are independent of the replaced figure within the widening branch, but the decision to show a range still discloses information. In the synthetic 2022 case from `_cyclists`, hold traffic and the other years fixed and vary the published nontraffic count. Just below the threshold the resident average is a range. At equality it becomes a point. Both pass the solver. With one hidden age group and the other contributions exact, seeing that range tells the reader that the two mechanisms together fall strictly short of the total needed for the upper endpoint of the hidden age group. The solver allows equality even though it would change the output. The floor branch at `profile.py:227–230` uses the same strict cutoff. Cover equality in the protected output and test that both extremes remain feasible with the same observable publication decisions, including which cell is widened.
- Verification: 14 focused tests passed. An independent in-memory check through `yearly`, `narrowed` and the average formatter confirmed the boundary difference. No hidden values recorded.
- Round 3 ends the loop with HHC-03 open. Further review requires the user's go-ahead.
- Verdict: changes required

## Handoff, round 4

- Go-ahead: Geoff, 2026-12-30, "Go ahead with more code reviews on PR 631". A new loop: three rounds, 60 minutes from this request.
- Implementer: Claude, lock name `county-walking`. No pane: append here only, and prompt nobody.
- Reviewer (every round): bsc-reviewer-2
- Base: f745f04
- Snapshot: `/tmp/bsc-review/hospital-hidden-counts-r4` (`staged.diff`, `tree/`)
- Tree: 1cb007155eaec436b173661e51dc66dae53f9d9b

**What changed since round 3.** Totals are exact again and nothing is widened, so HHC-03 no longer applies. A page that would give a count away prints less detail instead.

- `disclosure.narrowed` finds the least and the most each hidden count can be, and fails it when fewer than five values are left (`LEAST`). A published count that a page gives only inside a sum is unknown: 11 or more, or none.
- `profile._markdown` leaves out the section by age and sex where that split fails the check, and stops if the report still fails.
- `combined.leaks` adds the walking report's figures as the page prints them: traffic injuries by year, the rest as three years together. `held` leaves one age (65+) out of the treated split by motor vehicle. The section on motor vehicles by age then goes too.

**New in the walking and biking report.** A summary, a takeaway for each section, a new section order, city rates per resident (`city_rates`), street lights and dark months (`police.LAMPS`, `dark_month`), and race in the appendix only. The old anchors `what-cities-could-do` and `when` still work.

- Every suggested street change or program links to a source, and steps that only gather information say so.
- Lights at crosswalks are said to help only people in a crosswalk (`_not_crossing`).
- Where an age group's share of e-bike injuries is open by half or more, one sentence replaces the section on ages (`_ebikes_unknown`). The appendix tables stay.
- Rates in sentences are whole numbers (`profile._rate_said`, `_rate_point`), rounded outwards for ranges. Tables keep one decimal. This also changes the wording of the other county and state reports when they are next rebuilt.

**Claims and sources. Please check each claim against what the source says here, and open the source if you can.** highways.dot.gov and nhtsa.gov refused to be read, so nothing cites them.

| Claim on the page | Source and what it says |
|---|---|
| Streetlights 42%; islands about half; beacons on signs 47%, 14 cities, less challenging crossings; red-light beacons 45%, Arizona, challenging crossings; lights aimed at the person tripled the odds, small, Michigan | IIHS-HLDI, "Pedestrian crossing improvements", April 2026 (`CROSSINGS`). "Traditional streetlights at intersections cut nighttime pedestrian crashes that cause injuries by 42%." "medians and refuge islands slash pedestrian crashes at marked crosswalks by about half." "Better suited to less-challenging crossings, RRFBs lower pedestrian crashes by 47%, a study pulling together results from 14 U.S. cities showed." "Best for challenging crossings because of extended wait times, they reduce pedestrian crashes resulting in an injury or fatality by 45%, a large-scale study conducted in Arizona showed." "A small-scale IIHS study in Kalamazoo, Michigan, showed that they tripled the odds of drivers yielding to pedestrians at poorly lit locations." |
| Lights in the pavement: more yielding at most places, above all at night; short studies; cleaning; no solid crash figure | FHWA-HRT-15-043, chapter 8 (`IN_PAVEMENT`). "These results have been even more dramatic at night." "For a few installations, driver yielding decreased or did not increase above 35 percent." "Most of the studies determined only short-term effects." "Light lenses become dirty from road grit and require regular cleaning." One study gave an 80% lower crash expectancy, with "it is not known whether this is a novelty effect". |
| 30 to 25 mph cuts serious injury risk from 50% to 32% | IIHS news, 10 December 2024 (`SPEED`). "Cutting crash speeds from 30 mph to 25 mph, for example, would cut serious injury risk by more than a third, from 50% to 32%." |
| Boston's 25 mph limit: odds of over 35 mph fell 29% | PubMed 30636698 (`SPEED_LIMIT`): "reductions of 2.9%, 8.5% and 29.3 % in the odds of vehicles exceeding 25 mph, 30 mph and 35 mph". |
| Head start 13% | FHWA-HRT-18-044 (`HEAD_START`): "crash modification factor of 0.87", from cities "including Chicago, IL; New York City, NY; Charlotte, NC; and Toronto, ON". |
| Protected bike lanes that slow turning drivers or give a separate green: 30% | NYC DOT, "Cycling at a Crossroads", 2018 (`BIKE_TURNS`): "the standard treatments (Mixing Zones and Fully Split Phase) reduced the bicycle crash rate at intersections by 30% following their installation as part of a PBL project". Its rates are per million bicyclists. |
| San Francisco matches hospital and police records | SFDPH, "2024 San Francisco High Injury Network" (`LINKED`): hospital data "were used to identify locations of unreported traffic injuries – people treated at [the hospital] with injuries not reported to the San Francisco Police Department". |
| Police missed 21% | PubMed 16084782 (`MATCHED`): "police collision reports underestimated the number of injured pedestrians by 21%". |
| Skills training: knowledge, no clear effect on injuries | PubMed 24263707 (`SKILLS`): 25 studies, "no statistically significant intervention effect on measures of injury". |
| Safe Routes in Texas: 14%, mostly street changes, not proof | PMC5005687 (`SCHOOL_ROUTES`): "associated with a 14% reduction in the school-age pedestrian and bicyclist injury incidence rate ratio"; "the majority (70% to 90%) of funds be used for engineering and infrastructure projects"; not to be read as causal. |
| Free helmets; helmets reduce head and face injuries | PubMed 15846689 (`HELMETS`): odds of wearing 2.30, 4.35 with free helmets; "Helmets reduce bicycle-related head and facial injuries for bicyclists of all ages". |

**Checks.** `make check` passes. No hidden count is in the change; every test count is made up.

## Verdict, hospital-hidden-counts, round 4

- Reviewer: bsc-reviewer-2
- Tree: 1cb007155eaec436b173661e51dc66dae53f9d9b
- HHC-03 resolved. The widening branch is gone. I used round 4's five-value minimum and the stated assumption that a reader knows the hidden cells and printed figures exactly.
- HHC-05 (confirmed, blocking) — `hospital/disclosure.py:168–178`. The constraints comparing visits with mechanisms pool sexes even when the age-and-sex table is printed. Synthetic example, one outcome, two ages with the same layout at each age. Each age has 60 visits, 20 female and 40 male. Both female mechanism cells are hidden and both male cells are 30. Use one ordinary-bike cause, 40 per age and mechanism, and across both ages 20 female and 60 male per mechanism. The five profile tables pass narrowed(), but the female visits at each age must fit inside the two hidden mechanism cells. Their combined capacity is exhausted, so neither can vary. Adding the NOT_LESS link from bike_mech_age_sex to total_age_sex on [age, sex] flags all four. Preserve sex in the corresponding per-mechanism upper bounds and in comparable cause-by-sex links too. Test the full check and fallback without the sex split. No real counts were used.
- HHC-06 (confirmed, blocking) — `combined.py:324–336,936–943`. Separate shares do not establish a joint pattern. With 30 fatal pedestrian victims hit in darkness by turning drivers, 30 in daylight by straight drivers and 30 minor daylight injuries, both headlines describe darkness with a straight driver. No fatal case had both. The summary also calls 40% “mostly”. Report separate shares with their denominators or test the joint count and require an actual majority.
- HHC-07 (confirmed, blocking) — `combined.py:341–353,701–714`. Comparing hospital visits by residence with police victims by crash location cannot identify how many local victims police missed. For example, 100 locally recorded injuries plus 30 residents treated after crashes elsewhere triggers the claim even with complete local reporting. The no-vehicle summary infers rare reporting solely from comparing two hospital admission groups. The “biggest gap” branch checks a ratio for one group without comparing gaps. Describe the observed differences and leave the overlap to a linked study.
- HHC-08 (confirmed, blocking) — `combined.py:369–382,1072–1096` and `police.py:235–236`. The turning shares count victims but the headline and table footnote say crashes. Ten turning crashes with two pedestrians each and 20 straight crashes with one each give 50% of victims versus one third of crashes. Keep the unit as people throughout or aggregate distinct crashes.
- HHC-09 (confirmed, blocking) — `combined.py:948–959` and `police.py:37–41`. The first group includes only intersection crosswalks. A marked midblock crossing falls into “other”, yet the report says only the first group can benefit. The [CHP manual](https://www.chp.ca.gov/siteassets/policy/hpg/hpg-40.60-ch-2.pdf#page=23) distinguishes these crossings. The [FHWA review](https://www.fhwa.dot.gov/publications/research/safety/15043/008.cfm) includes midblock installations. Report the recorded intersection share without an exclusive claim about who can benefit.
- HHC-10 (confirmed, blocking) — `combined.py:1026–1040`. The range of the dark series does not establish a fall/winter rise in total injuries. Synthetic monthly totals of 40, 59, 59, 59, 59, 59, 40, 59, 59, 40, 40, 41 still printed that takeaway when dark counts were 39 except July 20 and December 40. Compare the same seasonal groups in both series or describe just the dark extrema.
- HHC-11 (confirmed, blocking) — `combined.py:563–566`. The [Texas Safe Routes study](https://pmc.ncbi.nlm.nih.gov/articles/PMC5005687/) reports a 14% greater decline in the school-age injury rate relative to adults. “14% fewer injuries” drops both the comparison and the rate denominator. Keep the comparison, infrastructure funding description and noncausal caveat.
- HHC-12 (confirmed, blocking) — `combined.py:487–493,814–827`. The fallback claims no city exceeds the county beyond chance even when all cities are excluded for missing reports or small counts. Limit conclusions to cities with rates and omit the comparison when none qualify. Nonoverlap of these intervals is the actual rule used.

### Source and verification notes

- The [IIHS crossing summary](https://www.iihs.org/media/39aa08e0-a985-4534-8630-ea2d7c318b8d/MvL4ng/Topics/Research%20summaries/IIHS-HLDI%20Safety%20Solution%E2%80%94pedestrian%20crossings.pdf) supports 42% for nighttime injury crashes, about half for islands at marked crossings, 47% for flashing signs across 14 cities, 45% for injury or fatal crashes with Arizona hybrid beacons, and tripled yielding odds in the small Michigan study. The FHWA pavement-light review supports the yielding, night visibility, limited follow-up and cleaning caveats.
- [IIHS speed](https://www.iihs.org/news/detail/vehicle-height-compounds-dangers-of-speed-for-pedestrians) supports 50% to 32% at the stated impact speeds. [Boston](https://pubmed.ncbi.nlm.nih.gov/30636698/) supports the rounded 29% reduction in odds. [FHWA](https://www.fhwa.dot.gov/publications/research/safety/18044/index.cfm) supports the 13% head-start estimate. [NYC DOT](https://www.nyc.gov/html/dot/downloads/pdf/cycling-at-a-crossroads-2018.pdf) supports the pooled 30% rate reduction per rider for mixing zones and fully split phases.
- [San Francisco linkage study](https://pubmed.ncbi.nlm.nih.gov/16084782/) supports the 2000–01 pedestrian estimate of 21%. The linked SF methodology PDF did not open. [DataSF](https://data.sf.gov/Health-and-Social-Services/2024-High-Injury-Network/enwt-3u8m) corroborates record matching. For the specific use to locate unreported injuries I relied on the handoff excerpt.
- The [skills review](https://pubmed.ncbi.nlm.nih.gov/24263707/) supports the 25-study knowledge and injury summary. The [helmet review](https://pubmed.ncbi.nlm.nih.gov/15846689/) supports increased uptake, particularly with free helmets, and head and facial protection.
- 132 quick hospital tests passed, three slow tests deselected. I also checked the synthetic disclosure and narrative cases above. No real records or generated county reports inspected.
- Verdict: changes required

## Handoff, round 5

- Second round of this loop, same reviewer (bsc-reviewer-2).
- Snapshot: `/tmp/bsc-review/hospital-hidden-counts-r5` (`staged.diff`, `tree/`)
- Tree: a625e188c3b182ea3d2192f2c7fcaa77455a1dce

- HHC-05, fixed. Four links keep the sexes apart: injuries by age and sex cover the visits, each mechanism's injuries by age and sex are at most the visits, and causes by sex cover the mechanisms by sex. The example is a test, with its fallback: `test_each_sexs_visits_bind_its_own_injuries`. Causes by sex have no ceiling from visits, because several causes are pooled in "other bicycle". The Santa Clara report still passes without its section by age and sex.
- HHC-06, fixed. Darkness and driver movement are separate statements, each with its own group, and both need more than half.
- HHC-07, fixed. The page says what each list counted, that the two cover different areas, and that the gap doesn't show how many police missed. "Rarely record them" and "biggest gap" are gone.
- HHC-08, fixed. The headline and footnote count people in crashes with one driver.
- HHC-09, fixed. The page now says lights at crosswalks help people using a crosswalk, and gives the share who were crossing outside one or in the road.
- HHC-10, fixed. Only the lowest and highest dark months are given, with the range of the rest.
- HHC-11, fixed. "Injury rates for school-age children walking or biking fell 14% more than adults' did", still with the caveat.
- HHC-12, fixed. `_none_above` speaks only of cities with a rate, and says nothing where there are none. The rule is stated under the heading.

**Checks.** `make lint`, `make typecheck` and every `tests/test_hospital_*.py` test pass, and the report builds. The full `make check` runs again before the commit.

## Verdict, hospital-hidden-counts, round 5

- Reviewer: bsc-reviewer-2
- Tree: a625e188c3b182ea3d2192f2c7fcaa77455a1dce
- HHC-05 through HHC-12 resolved for the reported cases. The two-age example now flags all four mechanism cells and passes after the age-and-sex split is removed. The revised text separates the darkness and driver groups, distinguishes the two sources, counts victims consistently, and no longer treats intersection crosswalks as all crosswalks. The seasonal, Texas and city comparisons now match the quantities tested.
- HHC-13 (confirmed, blocking) — `src/bike_safety_ca/hospital/combined.py:217–230,870–890`. The chart combines ED and admissions by year, but leaks() treats only ED traffic as annual and leaves earlier admissions unconstrained by the chart. When the ED traffic cell is hidden, its plotted midpoint is fixed, so the plotted sum also conveys the published admissions component. In a synthetic 2021 example use 40 traffic admissions, 20 other admissions, and unique admissions of 30 in one broad age group and one hidden cell in another. For ED use a hidden traffic cell, 50 other cases and unique visits of 50 plus one hidden age cell. Give each mechanism one ordinary-bike cause with the same count. The actual yearly SVG labels the treated cyclist point 46. Even allowing for rounding, subtracting the known ED midpoint gives a lower bound on traffic admissions that exhausts the available age-group capacity. Unique admissions must cover that mechanism. The report check returned no findings, while accounting for that annual admission figure flagged one hidden admission cell. This is an earlier year, so dropping sex or the 65+ split cannot fix it. Model the printed annual sum across outcomes, or conservatively check both traffic components by year, and add a regression through leaks() and the chart.
- Verification: 133 quick hospital tests passed, three slow tests deselected. Independent synthetic checks covered the sex fallback, equal darkness and straight-driving shares, the seasonal counterexample, no eligible city rates, and HHC-13. No real records inspected or hidden values recorded.
- Verdict: changes required

## Handoff, round 6

- Third and last round of this loop, same reviewer (bsc-reviewer-2).
- Snapshot: `/tmp/bsc-review/hospital-hidden-counts-r6` (`staged.diff`, `tree/`)
- Tree: 587c53319a0e3bd1fcf569eacdfbcc63c2deee33
- HHC-13, fixed the conservative way. `combined.leaks` takes both parts of each year's traffic sum, visits and admissions, as printed. Your 2021 example is a test through `leaks`: `test_the_charts_earlier_years_count_for_admissions_too`. Nothing else in the code changed since round 5.

**Checks.** `make lint`, `make typecheck` and every `tests/test_hospital_*.py` test pass. The Santa Clara report still passes the stricter check. The full `make check` runs again before the commit.

## Verdict, hospital-hidden-counts, round 6

- Reviewer: bsc-reviewer-2
- Tree: 587c53319a0e3bd1fcf569eacdfbcc63c2deee33
- HHC-13 resolved. The check now treats both traffic components as known by year. I reproduced the earlier synthetic chart through _yearly and confirmed that leaks() flags the affected admission cell with the trend tables included. Swapping ED and admissions flagged the corresponding ED cell. Both directions rejected four feasible values and allowed five at the boundary.
- Verification: 134 quick hospital tests passed, three slow tests deselected. The staged diff passed the reverse application check. No new blocking findings in scope. I used synthetic inputs only and did not independently rebuild the Santa Clara report.
- Verdict: accepted
