# Plan: validating the corners with unusually many crashes

Written before any of these figures are computed. Once the code is reviewed this
file is committed, and only then is the check run, once. Results are reported
whatever they show, against the criteria below as written here. A later change to
a criterion is recorded as a revision with its reason and does not replace the
original.

## 1. Why

The corners with unusually many crashes have been tested once (section 5.6 of
`docs/forecasting_model.md`): listed corners went on to record 2.8 times their
background. That test has three weaknesses:

- it used the development cities, whose data shaped the model;
- its three windows overlap, so some later years count more than once;
- its criteria were not written down first.

This plan repeats the test where none of these apply and adds three checks that
bear on what the list claims: that a listed corner has more bike crashes than a
corner like it, for a reason that lasts.

## 2. What is tested

The rule as the site applies it (`crash_history.unusual`): a corner is listed when
it has two or more bike crashes on record and a chance of 0.90 or more that its own
rate is above its background (`crash_history.chance_above`). The background is the
model's figure before the corner's own bike crashes are used.

The site reads the chance as the ranking file records it, rounded to four decimals,
so a corner at 0.89996 is listed. Every group in this plan uses the chance rounded
to four decimals by the ranking writer's own operation, pandas
`DataFrame.round({"chance_above_background": 4})` as in `model.ranking.build`
(not Python's scalar `round`, which differs at values such as
0.8999499999999999), so the groups are the corners the site would list. The development-city check in
`checks.unusual.groups` used the unrounded chance; this plan does not.

The model, its settings and the rule are those at the revision the run records.
Nothing about them is changed after this plan is committed.

## 3. Cities and years

- **Cities:** the 42 final-test cities (`config/held_back/final_test`). This is
  a prespecified new analysis of a city and year sample that has been scored
  before: the final test used each corner's later counts for the ranking's
  capture and its hindsight ceiling, and a second pass scored an added regression
  (section 2.6 of the write-up). No grouping of corners by this rule, and no
  figure by such groups, has been computed on these cities.
- **Headline set:** the cities the final test's headline used, those with at least
  `crash_history.MIN_CRASHES` (100) bike crashes at intersections in the fitting
  years. Cities below it are fitted by the blend, which has no background; they are
  listed as not scored. A city at or above it whose fit fails, so that
  `rank_intersections` falls back to the blend, is also not scored: it is named
  in the results with the fallback's reason and left out of every pooled figure,
  the unit redraws and A3's count. The criteria are scored on the cities that
  remain, provided at least 30 do; with fewer, every criterion is unscorable.
- **Years:** fitted on crashes through 2020 (from each city's `first_year`), scored
  on bike crashes recorded in 2021 to 2024. One window, so no year is counted twice.
- **Corners:** each city's intersections as the final test placed them
  (`checks.cities.place`), inside the city's own outline. That outline is the
  whole area fitted and scored, so every placed corner can be listed; the site's
  extra allowance for corners just outside the limit, on its line, does not arise.
- **Interval:** for each pooled figure, the 5th to 95th percentile over 10,000
  redraws of whole units with replacement, a unit being the cities that share a
  police agency (`output/model_candidates/assignment/units.csv`), seed 20261124.

## 4. Groups of corners

Chosen from the fitting years only, in each city:

| Group | Rule |
| --- | --- |
| Listed | two or more bike crashes, chance 0.90 or more |
| One crash | one bike crash, chance 0.90 or more (not listed) |
| Other | two or more bike crashes, chance under 0.90 |

For a group, **from background** is the group's share of the city's background
times the city's later bike crashes, and **from the model** the same with the
model's estimates. The scaling takes out any change in the level of crashes
between the two periods; it uses the later city totals, which does not change
which corners are in a group.

**Pooled figures and intervals.** A pooled ratio is the sum over cities of the
numerator divided by the sum over cities of the denominator, never a mean of city
ratios. In each unit redraw the same sums are taken over the drawn cities. A redraw
whose denominator is zero is left out and counted. A figure is **unscorable** if
its observed denominator is zero or more than 1% of its redraws are left out; an
unscorable criterion is reported as such and counts as not passed.

## 5. Checks and criteria

### A. Does the excess persist in new cities? (primary)

**Measure:** the pooled ratio, over the headline cities, of bike crashes recorded
later at listed corners to the number from background.

**Criteria, all of which must hold for A to pass:**

- A1: the 5th percentile of the ratio is above 1.5.
- A2: the pooled ratio of recorded later to from the model is at least 0.67 and
  at most 1.5, endpoints included: the model's estimate of a listed corner's
  excess is about right, neither far too high nor far too low.
- A3: of the headline cities with at least one listed corner and at least 2
  later crashes from background at their listed corners (the eligible cities),
  recorded later exceeds from background in at least two thirds. A3 is
  unscorable with fewer than 5 eligible cities.

**Reported without criteria:** the same figures for the one-crash and other
groups; the table of section 5.6 by the ratio of estimate to background, in six
bands, recorded later against from background and from the model.

### B. Do the same kinds of crash come back?

A corner's own fault would tend to repeat one kind of collision; more riders alone
would add crashes of every kind. But a corner where most riders travel one way can
also repeat the same kinds with no fault. So B tests repeatability against the
city's mix of crashes, and its result is described only as that: "later crashes at
these corners were the same kinds as before more often than chance would give".

- **Usable crash:** exactly two parties, one of them the cyclist; both parties'
  direction of travel recorded; both movements recorded as one of codes A to Q of
  `report.codes.MOVES` (not "other", R, or "not stated", -). Single-party crashes,
  crashes with more than one other party and any crash with a missing direction or
  movement are not usable, in both periods and in the shuffle pool.
- A usable crash's **pattern** is `report.movement.pattern` of its parties.
- A listed corner's **early patterns** are the patterns of its usable bike crashes
  in the fitting years. A listed corner with no usable early crash is left out of B.
- **Measure:** at the included listed corners, the number of usable later bike
  crashes whose pattern is one of that corner's early patterns (the matches), and
  the number of usable later bike crashes there (the denominator).
- **Expected matches:** the later usable crashes' patterns are shuffled among all
  usable later bike crashes at the city's intersections, keeping each corner's
  number of them; the matches are counted again; the mean over 1,000 shuffles per
  city (seed as above) is the city's expected matches. A corner with many early
  patterns matches more often by chance; the shuffle keeps that.
- **Pooled difference:** the sum over cities of (matches minus expected matches)
  divided by the sum of denominators, with the redraws as in section 4.

**Criterion B1:** the pooled difference is above zero, and its 5th percentile over
the unit redraws is above zero.

**Reported without criteria:** the same for the other group, and the number of
usable crashes in each period.

### C. Serious crashes only

Police record fatal and severe crashes more completely and more evenly than minor
ones, so an excess that holds for them alone is less likely to come from how an
area's crashes are recorded.

- Groups as in section 4, chosen from all bike crashes as the site chooses them.
- **Measure:** the pooled ratio of later fatal or severe bike crashes at listed
  corners (worst injury code 1 or 2, as `checks.evaluation` uses) to the number
  from background, scaled to the city's later fatal or severe bike crashes.

**Criterion C1:** the 5th percentile of the ratio is above 1.0, with the
unscorable rule of section 4: a redraw whose cities had no later fatal or severe
bike crash, so that the figure from background is zero, is left out and counted.

### D. A predictive comparison of later counts (reported, technical write-up only)

- **Scale:** for city $c$, $k_c$ is its later bike crashes divided by the sum of
  the model's estimates over all its corners, and $b_c$ the same with the
  backgrounds: the multipliers behind "from the model" and "from background".
- **Model draws:** for each listed corner $i$, a rate from the gamma distribution
  behind `chance_above` (shape: the prior shape plus the corner's count; rate: the
  prior shape over the background, plus 1), times $k_c$; then a Poisson count. The
  corners and cities are drawn independently, so the simulated total varies; the
  observed later total is not fixed.
- **Background draws:** the same with the prior gamma (shape: the prior shape;
  mean: the background), times $b_c$.
- 10,000 draws of every listed corner in every headline city, seed as above.
- **Reported:** the pooled recorded later count at listed corners against the 5th,
  50th and 95th percentiles of each set of draws' pooled totals; and the share of
  listed corners whose later count exceeds their later figure from background,
  against the mean share in each set of draws.
- No criterion: the draws assume the model is right about each corner's spread,
  which is part of what is being checked.

## 6. What the results decide

- **All of A, B1 and C1 pass:** the methods page replaces the development-city
  table under "Corners with unusually many crashes" with the held-out result, keeps
  the old one as an earlier test, and adds one sentence each for B and C. B's
  sentence says only that the same kinds of crash came back more often than
  chance, and that many riders going one way would also produce that. Section
  5.6 of the write-up gets a held-out subsection with every table, D, and this
  plan's criteria.
- **A passes and B1 or C1 fails:** the same, and the methods page says plainly which
  failed and what that leaves open.
- **A fails:** the result is reported on the methods page and in the write-up, and
  the list's description on the site is reconsidered with the user before any
  change. The rule is not tuned on these cities.

## 7. Order of work

1. This plan, reviewed by Codex.
2. Code: `checks/unusual.py` gains the held-out run (A, C and D) and the pattern
   check (B), with tests on made-up data, reviewed by Codex.
3. This plan committed with the code, before the run.
4. One run, its revision and inputs recorded in `run.json` under
   `output/model_candidates/unusual_final_test/`.
5. The write-up, reviewed by Codex.

## 8. Limits this plan does not remove

- The model and the rule were built on other cities; the held-out cities test
  them, not a rule tuned on them. But these cities' 2021 to 2024 crashes have
  been scored before, corner by corner, as section 3 describes.
- An excess that persists can still come from more riders than the streets'
  records suggest; no exposure is measured. B bears on this but cannot settle it.
- Movement and party records are incomplete, unevenly by agency and year, so B
  rests on fewer crashes than A.
- Serious crashes are few at a single corner, so C may be too small to separate
  from 1.0 even if the excess is real; the interval says how small.
