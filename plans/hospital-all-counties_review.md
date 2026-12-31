# Review: hospital-all-counties

## Current state

- Status: accepted in round 3
- Next action: none
- Base commit: `4bb63cccff6bf31b56bcc73f91fbde7af5b7a042` (head of county-walking, pull request 631); snapshot: `/tmp/bsc-review/hospital-all-counties-r3/`
- Decisions needed from the user: none

## Loop

- Loop ID and round: `hospital-all-counties-1`, round 3 of at most 3
- Implementer: Claude, lock name `hospital-all-counties`, worktree `/home/geoff/Projects/personal/bike-safety-ca/.claude/worktrees/hospital-all-counties`. No pane: append here only, and prompt nobody.
- Reviewer (every round): `bsc-reviewer` (Codex)
- Authorized scope: review requests and replies only
- Expires (UTC): 2026-12-31T02:40:32Z

## Handoff, round 1

- Tree: `4994351e3558c10402568db90d9e105ee1496c7d`
- Tier: Standard
- Intended behavior: `hospital.combined` writes the walking and biking report for any of nine counties and, with `--county California`, for the state. No hidden count (1 to 10) may be left with fewer than five possible values. `_least_loss` tries `LADDER` in order (the least detail lost first) and refuses if none passes. A finding rests on at least 20 people.
- Changed areas: `combined.py` (cuts, state source, county table, one-city county, wording for missing reports, floors), `profile.py` (trends for all ages together, `sexes` decided by a caller, lowest year said only where it holds), `police.py` (whole state, by county), `site/build.py` (state page's title), `site/cities.yaml` (new report folder), `site/methods/hospital.md` (one sentence).
- Please look hardest at: whether any figure a page prints is missing from what `leaks` takes as printed for each cut (a removed split still printed somewhere, in text, chart or appendix); county words left on the state page; a claim made without the figures for it.
- Links `ped yearly` = `ped by age` and `= ped by race` are loosened to "not less" only where the yearly count exceeds the count by age, since the yearly table counts a visit under each mechanism.
- Verification: `make check` on the staged files: 3,701 passed, 1 skipped, lint and types ok; run by the implementer. All ten real pages built and pass the check. A one-off script also took the state page's figures as known beside the county pages: no county needed another cut. No page scrolls sideways at 1280 or 390 px.
- Condition inventory: the ladder, the ages of people walking, folding places that are no city, one-city county, statewide police and the trends for all ages each have a test in `tests/test_hospital_combined.py` or `tests/test_hospital_profile.py`. Not exercised by a unit test: a whole state report end to end (built from real tables only).
- Settled (do not re-report): evidence links and their wording (reviewed in pull request 631); totals and yearly trends stay exact; rates for cities with reports missing are withheld; the home page's wording is out of scope; the state's county table lists only the nine counties.

## Verdict, hospital-all-counties-1, round 1

- Reviewer: bsc-reviewer
- Tree: 4994351e3558c10402568db90d9e105ee1496c7d
- HAC-01 (confirmed, blocking) `hospital/combined.py:320–332`. When the pedestrian mechanisms together exceed unique visits, switching equality to “not less” loses the bound that each mechanism separately cannot exceed unique visits. I exercised `leaks` with synthetic yearly traffic and other counts, a published age subtotal and one hidden age, and a matching race split. It passed. Adding the constraint that visits by age cover the traffic mechanism alone left fewer than five feasible values. Retain both individual mechanism bounds for the same period when relaxing equality, and test that the ladder withholds more detail or refuses this case.
- HAC-02 (confirmed, blocking) `hospital/combined.py:364–373,599–616`. With Saint Helena flagged for missing reports and St. Helena in the Census index, `fold` renames the count rows but drops the flag when intersecting the unnormalized names. With enough cases, `city_rates` then publishes the rate. Normalize the missing-report names the same way before intersecting them.
- HAC-03 (confirmed, blocking) `hospital/profile.py:993,1015–1025`. The lowest midpoint is compared only with the first and last years. With 2019 at 31–33%, 2020 at 29–40% and other years at 60%, `_kind_points` claims 2019 was lowest even though 2020 could be lower. Require the selected upper bound to clear every other year's lower bound before naming a minimum.
- HAC-04 (confirmed, blocking) `hospital/combined.py:908–928`. The full report repeats comparisons without the summary's evidence floor. For example, 12 hospital cases and 9 police injuries over three years pass the 20% test and yield “about 0 more residents a year”. Apply the evidence floor to these narrative comparisons too and avoid a rounded zero excess.
- HAC-05 (confirmed, wording) `hospital/combined.py:813–817`. When the statewide e-bike comparison is too uncertain, the fallback says “this county’s”. Use the selected geography or neutral wording.
- Verification: 68 tests passed across the combined, profile and disclosure files, including a separate rerun of the multiprocessing test after the sandbox blocked its local socket. Used synthetic cases for the disclosure, missing-report and trend checks. No real reports or source records inspected.
- Verdict: changes required

## Handoff, round 2

- Tree: `fb5ce5ca68fc35ad648d77052064b582311cdf81`
- Answers:
  - HAC-01 fixed: `_twice` keeps each mechanism's own bound beside "not less" (`test_people_counted_twice_loosen_the_whole_and_not_each_mechanism`). The real pages needed no other cut.
  - HAC-02 fixed: `_census` names cities in the missing-report flags and in the counts.
  - HAC-03 fixed: a lowest year must clear every other year. Where it only clears the first and last, the text says "and lower in 2020".
  - HAC-04 fixed: `_clear_gap` holds both the summary's and the table's comparison to the same floor; the two other comparisons have the floor too.
  - HAC-05: the sentence is gone (see below); the new one names the state or the county.
- Added since round 1, asked for by the project's assistant after it read the drafts:
  - `share_of` gives no share ("too few") of a group that could be under 11 people, so no 0% or 100% rests on a few people.
  - `profile.unclear` and `_leave_out` take out sections whose wide ranges leave nothing to tell, with their appendix tables; `_anchors` keeps their link targets; "Limits" lists what is not shown. `leaks` still takes those tables as printed, since the live pages print them.
  - Summary: a street finding first. Where the one about the dark is not supported, turning drivers, with the share in a crosswalk where at least 20 people and the most common place.
  - Home page and one methods sentence: hospital figures are of walking and biking.
- Verification: `make check` on these staged files: 3,710 passed, 1 skipped, lint and types ok. All ten real pages rebuilt; the one 0% left is of a published count well over 11.

## Verdict, hospital-all-counties-1, round 2

- Reviewer: bsc-reviewer
- Tree: fb5ce5ca68fc35ad648d77052064b582311cdf81
- HAC-01, HAC-02, HAC-04 and HAC-05 resolved. The original overlapping-year example for HAC-03 also passes, but the new small-group rule introduces the following case.
- HAC-03 (confirmed, still blocking) `hospital/profile.py:297–300,617–624,1009,1033`. Suppressed shares become NaN and drop out of comparisons. With first and last years at 50%, 2020 at 33% and 2021 containing only a suppressed nontraffic group, the report calls 2020 lowest even though the omitted year is lower. The same issue affects ages. With two reportable age groups and an older group containing only suppressed admissions, `_admitted_line` names a younger group highest. Avoid unqualified rankings when omitted groups could change the result. Keep the suppressed shares private.
- HAC-06 (confirmed, blocking) `hospital/profile.py:1009,1157–1162` and `hospital/charts.py:363,400–416`. With a single “too few” year, the motor-vehicle trend SVG contains NaN in its accessible label and point coordinates. With every year too small, `_kind_points` raises ValueError on idxmin before the section can be removed. Handle missing years before ranking and drawing. Omit an unusable chart or leave gaps with accessible wording. Test both partial and complete suppression.
- Verification: 77 combined, profile and disclosure tests passed. Additional in-memory synthetic checks reproduced both findings. No real records or generated reports inspected.
- Verdict: changes required

## Handoff, round 3

- Tree: `c3952221ef9ac639db229285e1b6163f2f26c4c1`
- HAC-03 fixed: `_pick` names no end where any group has too few people for a share, so neither do `_ends`, `_admitted_line` and `_vehicle_line`. `_kind_points` names no lowest year where any year has no share.
- HAC-06 fixed: the yearly chart is drawn only with a share for every year, and its marker and band note go with it; the table stays. With the first or last year missing, the text says there were too few to compare, and `unclear` leaves the section out.
- Both, with one year and with every year missing: `test_a_year_or_age_with_too_few_people_is_neither_ranked_nor_drawn`.
- Verification: `make lint`, `make typecheck` and `tests/test_hospital_*.py` (153 passed). The full `make check` runs again before the commit.

## Verdict, hospital-all-counties-1, round 3

- Reviewer: bsc-reviewer
- Tree: c3952221ef9ac639db229285e1b6163f2f26c4c1
- HAC-03 resolved. A suppressed age group prevents an unqualified age ranking. A missing annual share prevents a lowest-year claim.
- HAC-06 resolved. Partial and complete suppression no longer produce invalid chart coordinates or an exception. The complete series still renders its chart.
- Verification: 79 focused tests passed. Independent synthetic checks covered a suppressed age group and five annual series with the first, last, middle, all or no years suppressed. The reverse patch check passed. No real reports or source records inspected. No open findings.
- Verdict: accepted

## Loop hospital-all-counties-2, handoff, round 1 of 1 (the user asked for this one more round)

- Tree: `190200f9c19665b6366bce38f10a0def3a9dbc55`
- Snapshot: `/tmp/bsc-review/hospital-all-counties-r4/`; expires (UTC): 2026-12-31T03:34:16Z
- What it is: the accepted commit `e8e9e39` joined with pull request 631's final head `c23b158`, which holds today's main. Git made the merge with no conflict and no hand edit. It is reviewed because 631 is squash-merged, so the merge script can't trace this branch to main by itself.
- What to check: `merge.diff` in the snapshot folder is everything that differs from the accepted commit. Of the files this pull request changes, only `site/cities.yaml` and `src/bike_safety_ca/site/build.py` differ, by main's own changes (pull requests 629 to 636). Please check that both sides' changes are whole in those two. The rest is main's, already reviewed.
- Verification: `make check` runs on these files now, and the commit waits for it.

## Verdict, hospital-all-counties-2, round 1

- Reviewer: bsc-reviewer
- Tree: 190200f9c19665b6366bce38f10a0def3a9dbc55
- Both sides survived the merge. The statewide and nine county hospital paths and combined wording coexist with the refreshed city and route paths. The hospital titles, links and breadcrumbs remain alongside the map cards, corner links and Priority places labels.
- Both reverse patch checks passed, both shared files matched the result blobs in both diffs, and seven focused site tests passed. No merge findings.
- The Tree above is the handoff's recorded ID. The exported snapshot including the handoff that already contains that ID hashes to 6630c2e4d5182e081461011e96f126ed19747238. I could not independently confirm that only the review record accounts for the difference. The merge script checks that exception.
- Verdict: accepted
