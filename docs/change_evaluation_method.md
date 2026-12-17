# How we judge whether a street change worked

This document covers the method behind "Did one corner change?" in the
[guide](guide.md), `python -m bike_safety_ca.checks.corner_change`. It also
covers what two independent methods reviews found in it, and what we now
propose to show in the city reports. The plain account comes first, the
detail after it.

Crash data: TIMS (SafeTREC, UC Berkeley) and CCRS (California Highway Patrol).

## In plain words

**The question.** A city rebuilt a corner: a protected lane, a new signal or
a turn ban. Have bike crashes there gone down since?

**Why counting before and after is not enough.** There are three reasons:

1. Corners are often rebuilt *because* they had a bad few years. A bad stretch
   tends to be followed by a better one with no change at all. Statisticians
   call this regression to the mean, and it makes almost any project look
   like a success.
2. Crashes everywhere rise and fall with things that have nothing to do with
   the corner, such as the 2020 shutdown, more people riding e-bikes, or
   fewer people commuting downtown.
3. Crash *reports* change too. A police department can switch records
   systems, stop filing minor crashes, or file them under another code. A
   fall in reports is then not a fall in crashes.

**What the tool does.** For each changed corner it works out how many bike
injury crashes the corner would most likely have had since the change *if
nothing had been done*, and compares that with the number it had. The
estimate is built in three steps:

- **What corners like it have.** The street model that ranks places on this
  site predicts the corner from the bike crashes at the other corners on its
  streets, and from its car crashes.
- **Its own record.** That prediction is blended with the corner's own bike
  crashes before the change. This step is meant to correct for regression to
  the mean.
- **What happened everywhere else.** The blend is carried forward by the
  change in bike crashes the same police department recorded at every other
  intersection over the same months. That carries the citywide effects of the
  pandemic, of changes in riding and driving, and of changes in that
  department's reporting.

**What the review found.** Two reviewers, working independently, agreed on
three points:

- **The per-corner labels can't be defended in a report.** Those labels are
  "fewer than expected", "more than expected" and "no clear change".
  - How often they would be wrong is not known: no check we have is a sample
    of corners known to be unchanged.
  - "Fewer" can't be reached at a corner expecting under about 3.7 crashes,
    while "more" can.
  - A corner marked "more than expected" would be read as "the project
    failed", and the test can't support that.
  - **We no longer propose showing them.**
- **The city figure depends on an assumption we can't yet check.** The
  figure is 1.08 for San Francisco's quick builds, with a range of 0.96 to
  1.20. Our street model expected far fewer crashes at those corners before
  the projects than they had. Possible causes include:
  - the corners having been picked after a bad stretch, which would make the
    projects look better than they were;
  - the model misreading busy bike streets, which would make them look
    worse;
  - changes in riding or reporting near these corners.

  The data we have can't yet tell these apart. Our first draft divided by a
  check that could itself be biased by how corners were picked. That
  correction is withdrawn.
- **There is a better design.** Compare each changed corner, year by year,
  with matched unchanged corners that had a similar record before. Then check
  that the two moved together before the change. This is the next step to
  build.

**What we propose for the report now.** This is a section that *describes*
rather than judges:

- the changed corners, each with its crashes before and since;
- a year-by-year picture of those corners' bike crashes measured against the
  rest of the city, from four years before the change to four years after;
- the same picture for car crashes, as a check on reporting and traffic.

In San Francisco, the changed corners had about a fifth fewer bike crashes,
measured against the rest of the city, in the four years after their changes
than in the four years before. Car crashes there, measured the same way, moved
by a tenth at most. The corners' bike figure had been lower four years
before than in the three years just before the changes. Three things could
explain the drop, and the counts can't tell them apart:

- the corners being picked after a bad stretch;
- changes in riding or reporting near them;
- the projects themselves.

So the section won't say the projects worked.

**What it cannot see.** We have no counts of riders at each corner. A new
protected lane draws riders, and more riders can mean more crashes even when
each trip has become safer. The counts here are crashes, not risk per trip.

## The method in detail

### Data

- **Crashes.** These are police-reported injury crashes from TIMS and CCRS,
  merged so that each duplicate counts once.
  - Crashes without an injury are left out, because CCRS has reports of them
    and TIMS does not.
  - Each crash is placed at an intersection by the site's placement rules
    (`holdout.placed`, `network/junctions.py`): within 35 m, or up to 100 m
    where the report's street names match. A crash coded farther than that
    from every intersection is not counted.
  - A *bike crash* has a cyclist among its parties. A *car-only crash* has
    motor vehicles alone.
- **Changes.** These are the confirmed changes from
  `config/streets/changes.yaml`, or from another list in the same form, such
  as `config/streets/sf_quick_builds.yaml`.
  - Each one is a corner and the month the change was finished. The corner is
    the intersection within 30 m of the listed point.
  - A later confirmed change at the same corner ends the earlier one's after
    period.
  - Planned changes are notes only.
- **Reporting flags.** The agency reporting table (`checks.reporting`)
  flags agency-years whose count of injury crashes was out of line with that
  agency's usual years, judged against the region. A collapse shared by every
  agency can be flagged too. The module's docstring gives the full rule. San
  Francisco has no flagged agency-year.

### Periods

For a change finished in month *m*:

- The **before** period runs from the start of the records to *m* − 1.
- The **after** period runs from *m* + 2 to the last complete month, which is
  taken as the latest month with a record, less one. It stops before the next
  confirmed change at the corner.
- Months *m* and *m* + 1 count in neither period.
- A change is studied only with at least 12 months before it.
- Every crash in a flagged agency-year is left out.
- The months of the main agency's flagged years are left out of both
  periods. The main agency is the one that filed the most of the corner's
  bike crashes in its two periods, or of the city's when the corner has none.

### Step 1: what corners like it have

`crash_history.fit_street_model` is fitted to every intersection's bike
crashes in the before period:

  μᵢ = c · (bike average of i's streets)^b · (i's car crashes, blended with
  its streets')^a

with negative binomial variance μ + α·μ (spread power 1).

- The streets' bike average leaves corner *i*'s own count out of its direct
  sum.
- The corner is still one of the observations the coefficients and α are
  fitted to, and it is in the road-length prior. This is ordinary in-sample
  empirical Bayes, not a strict leave-one-out.
- From the fit we keep μᵢ and the gamma prior's shape kᵢ = μᵢ/α.

### Step 2: the blend

With Nᵢ the corner's own bike crashes before the change, the posterior rate
over the before period is gamma with:

- shape kᵢ + Nᵢ;
- mean bᵢ = μᵢ · (kᵢ + Nᵢ) / (kᵢ + μᵢ).

The weight on the own count is μᵢ / (kᵢ + μᵢ) = α / (1 + α). **At spread power
1 that weight is the same at every corner,** whatever its expected count or
the length of its record. So a group of corners that the model reads low is
never fully trusted to its own record.

The method follows Hauer (1997) and the *Highway Safety Manual*, Part B,
chapter 9.

### Step 3: the trend

R₀ and R₁ are the main agency's bike crashes at every other intersection in
the before and after periods.

- R₁ / R₀ carries the blend forward. It also makes up for the different
  lengths of the two periods.
- Other changed corners stay in the comparison. With 161 changed corners, a
  small share of the city's crashes, this moves the result only slightly, in a
  direction that depends on how those corners changed.
  Leaving them out could bias it the other way, because the rest of the city
  would then be a group picked for its quieter record.
- A change is skipped when R₀ < 20.
- A change gets no estimate when R₁ < 20 or the after period has no months.

### The expected count, the range and the label

The expected count comes from 200,000 simulated draws (seed 414). Each draw
takes:

- λ ~ Gamma(kᵢ + Nᵢ, mean bᵢ);
- T = G₁ / G₀, with G ~ Gamma(R + ½);
- Y ~ Poisson(λT).

Some properties of this simulation:

- **The trend's mean** is (R₁ + ½)/(R₀ − ½), slightly above R₁/R₀. The
  difference is negligible at city counts.
- **The model's coefficients are taken as known.** Their uncertainty is not
  in the range.
- **The label** follows the corner's count since the change, n:
  - *too soon to tell* below 36 months since;
  - otherwise *fewer* if P(Y ≤ n) < 1/40;
  - *more* if P(Y ≥ n) < 1/40;
  - else *no clear change yet*.
- **The tails are conditional on the model.** They leave out time variation
  beyond the trend and the uncertainty of the fit, so their real error rate
  is not known.
- **The two labels are not equally reachable.** "Fewer" needs P(Y = 0)
  < 1/40. Under a plain Poisson count that takes an expected count over 3.7,
  and more with the gamma spread, so 3.7 is a floor, not a guarantee.
  Below it a corner can be labelled "more" but never "fewer".
- **"Too soon to tell"** also stays whenever R₁ < 20, however many months
  have passed.

### The city figure

The city figure pools the changes that have an estimate and 36 months or
more since; `run` and the command line both use these rows. The unit is a
change, not a corner: three corners in the SF list each have two changes
that qualify. Hauer's pooled index is:

  θ = (Σnᵢ / ΣE[Yᵢ]) / (1 + ΣVar(λᵢTᵢ) / (ΣE[Yᵢ])²)

with a normal 95% interval.

**The interval assumes the changes are independent, and they are not.**

- Changes with the same dates and agency share a trend. For two equal rates
  sharing T exactly, the trend's part of the variance is twice what the sum
  assumes. Trends differ by date and by which corner is left out, so the
  net effect is smaller and not known.
- Corners on one corridor share local shocks.
- A corner with two changes reuses its counts.
- Changed corners also sit in each other's trend and street averages. That
  can move the index either way.

The interval is a working approximation. Its real coverage is not known, and
resampling corridors alone would not settle it.

## What we checked, and what we found

All figures are for the San Francisco quick-build list: 186 confirmed
changes at 161 corners, 164 of them with 36 months or more since. Records run
through October 2026.

### Placebo in place

`--placebo YYYY-MM` pretends a change happened in a given month at the 50
corners with the most bike crashes before it.

- In San Francisco the pooled index was 0.99 (pretend changes in 2019) and
  0.95 (2021).
- In the Los Altos area it was 1.25 and 1.20, with ranges that include 1.
- The `placebo` function does not check the change list, so a pretend corner
  can be one that really changed. Neither result is a sample known to be
  unchanged, so neither measures how often the labels are wrong.

### Sensitivity of the city figure

These runs come from a one-off script that calls `corner_change.run` with
each variant. Every row pools the same 164 changes, except where the table
says otherwise.

| Variant | City figure (working 95% range) |
| --- | --- |
| As built: same agency, every other corner | **1.08** (0.96–1.20) |
| Every agency, flags applied first | 1.08 (0.96–1.20) |
| Trend from corners 300 m or more from any listed change | 1.07 (0.94–1.19) |
| Trend from the 500 corners of those with most bike crashes, over all years | 1.14 (1.01–1.27) |
| Trend from corners 150–800 m from a listed change | 1.10 (0.98–1.23) |
| 2020 and 2021 left out (161 changes) | 1.09 (0.95–1.22) |
| First 36 months after each change only | 0.97 (0.81–1.13) |
| Killed or seriously injured only (49 crashes since) | 1.33 (0.95–1.72) |
| Own past times the city trend, no blend: Σ since / Σ (before × R₁/R₀) over the same 164 | 0.92 (435 / 472.6) |

Read these with care:

- **The "500 corners" group was picked on crashes in every year,** including
  the after period. That uses the outcome to choose the comparison.
- **The distance groups were drawn once,** around every listed corner, and
  can include corners on the same project corridors that were changed but
  not listed.
- **The figure is not stable over time.** It is lower over the first three
  years after than over the full period.

### The check before the change, and why it was withdrawn

We ran a placebo in time. It pretended each change happened 36 months
earlier, with its after period ending at the month before the real change.
The two-month gap after the pretend date leaves at most 34 months counted.
A change needed 12 months of records before its pretend date, so 171
changes qualified; a change in April 2018, for one, did not. The 36-month
rule for a verdict was switched off for this run. It read 1.34 (1.16–1.53).

The first draft took this as a measure of the model's bias and divided by
it. Both reviewers showed why that is wrong:

- **Its window may be the selection window.** The pretend after period is the
  34 months before each project was finished. We don't know when each
  project was chosen, or on what. If those years informed the choice, and
  corners were picked after a bad stretch, the check would read high even
  with a right model and no effect, and dividing by it would invent a
  benefit.
- **It shares data with the real test.** Its after window lies inside the
  real test's before period, so the noise in those years pushes the two
  figures in opposite directions.
- **It mixes in earlier projects.** Some windows include work done earlier
  at the same or nearby corners.

The correction (about 0.81) is withdrawn, as is the conclusion it led to.
The 1.08 is not shown to be too high or too low.

We also tried calibrating the model to the changed corners as a group, by
scaling it to their own before count. That gave 0.93 (0.83–1.04), and 1.10
for the same check in time. Each fit scaled to every listed corner, including
ones already changed by then. It rests on the same unresolved question, so it
is not adopted either.

### Year-by-year profile

To tell a bad stretch from a lasting misfit, we followed the changed corners
year by year, from four years before their first listed change to four years
after. We used the 144 corners that have all nine years.

Each figure is a per-corner comparison, not the group's share of the city.
For each corner and year, we take the corner's crashes and the crashes at
every intersection outside the 161 listed ones in the same months. Then we
add both up over the 144 corners and give the first per 1,000 of the second.
Some notes on how this was counted:

- Year 0 covers the ten months from two months after the change, scaled to
  a year.
- The summaries below pool counts rather than averaging the yearly figures.
- No reporting flags apply, since San Francisco has none.
- The profile runs through later listed work: 18 of the 144 corners have
  another listed change inside it.
- Both lines are counted from January 2015.

The car-only line is counted the same way over car-only crashes.

| Year from the change | −4 | −3 | −2 | −1 | 0 | +1 | +2 | +3 | +4 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Bike injury crashes | 1.27 | 1.61 | 1.43 | 1.62 | 1.17 | 1.19 | 1.11 | 1.09 | 1.33 |
| Car-only injury crashes | 0.67 | 0.63 | 0.69 | 0.66 | 0.62 | 0.70 | 0.73 | 0.71 | 0.69 |

Year 0 starts two months after the change.

- **Before and after.** Pooled over years −4 to −1 the figure was 1.48.
  Over years 0 to +3, 46 months, it was 1.14: a ratio of about 0.77.
- **The run-up.** The figure was 1.27 in year −4 and about 1.5 in years −3
  to −1. Against year −4 alone, the after figure is about 0.90 of the before.
  A bad stretch before the corners were picked would look like this. So would
  local changes in riding or reporting. Neither the dates of the decisions
  nor the rules for choosing corners are known here.
- **The car-only line** stays between 0.62 and 0.73. It rises from 0.66 in
  year −1 to 0.73 in year +2. A steady line would not prove steady traffic or
  reporting: changes in volume and in risk can offset each other.
- **Year +4** is a fifth bin after the change, at 1.33. Most of it falls in
  2024–2025.
- **The severity split is too small to read year by year.** Killed or
  seriously injured comes to 2 to 11 crashes a year. Minor injuries follow
  the total.

This profile is a description, not a test. It shows the pattern that a
matched comparison would have to explain.

### Reporting changes

- **Source system.** In San Francisco, nearly every bike injury crash through
  2025 is from TIMS. CCRS records begin in 2026.
  - The switch falls in the after period of changes followed into 2026, not
    in all of them. Changes that a later change ends before 2026 miss it.
  - In 2026 a similar share was placed by intersection centre lines: 51% at
    changed corners, 48% elsewhere. That alone does not prove reporting was
    equally complete.
- **Agency.** San Francisco has one main agency. Where several report:
  - the trend follows the main agency only;
  - the corner's count includes every agency.

  A change at the minor agency would then read as a change at the corner.
  Freezing the agency mix before follow-up is a stated limit.
- **Injury coding.** Counting all injury crashes guards against moves
  between injury grades. It does not guard against moves across the line
  between injury and no injury.
- **Crash mix.** A protected lane can change *what* happens: more falls
  alone or bike-to-bike crashes, which police record less often. That could
  look like a fall in crashes.
- **Late reports.** The last month is dropped. Nothing tests whether the
  months before it are complete.

### Traffic and exposure

- **Citywide changes** are carried by the trend. Leaving out 2020–21 moves
  the figure from 1.08 to 1.09.
- **Local changes** are not carried by the trend.
  - Downtown and South of Market emptied more than the city did in 2020–22.
  - The comparison group moves the figure by about ±0.06.
  - The car-only figure moved from 0.66 in year −1 to 0.73 in year +2. It
    cannot rule a local change in traffic or reporting in or out.
- **Riders drawn to the new lane** count in the total: the figure is about
  crashes, not risk per trip. SFMTA's public counters on some of these
  streets could show whether riding there grew faster than citywide.
- **Spillover.** We ran pretend changes at the 358 unlisted corners within
  30 to 150 m of a listed one, each dated by the earliest listed change
  nearby. All 358 entered the pooled figure, which read 1.07 (0.92–1.23). Many
  of those corners are on the same project corridors, so this cannot rule
  out crashes moving along a corridor. Crashes not placed at any
  intersection are not counted, so the test cannot see crashes that moved to
  mid-block.

## The two reviews

Codex (round 1, loop `change-method-1`) and a second, independent Claude
reviewer each read this write-up and the code, and neither saw the other's
report. They agreed on the points below.

| Finding | Response |
| --- | --- |
| Labels' error rate is unknown (no known no-change sample); "fewer" is unreachable below about 3.7 expected; 164 tests at once | Labels are not proposed for any report. They stay in the tool for screening, with the asymmetry stated above. |
| Placebo in time may overlap the selection window; dividing by it could invent a benefit | Correction and conclusion withdrawn. |
| "Leave-self-out" overstated | Corrected (Step 1). |
| Constant EB weight at spread power 1 | Stated (Step 2). Testing spread power 2 or a fitted power, chosen by calibration at corners like these, is on the list. |
| City figure pooled different rows in the code and the table | Fixed: `run` now pools only changes with 36 months or more since, with a test. |
| Pooled interval assumes independence | Stated. A corridor bootstrap that refits the model is one candidate, to be validated; no interval method is established yet. |
| Comparison groups chosen with outcome data, or contaminated by corridors | Stated beside the table. |
| Agency mix, injury threshold, crash-mix and completeness limits | Stated under "Reporting changes". |
| Before period from 2015 assumes a stable share for years | The profile shows the share moving. A capped before period, about five years, is on the list. |
| A matched comparison is the better design (both); the stacked form below is the second reviewer's suggestion | Proposed as the next step (below), as a proposal. |

## The next step: a matched comparison, year by year

Both reviewers recommended matched comparisons. This is our proposal for one,
to be reviewed before it is built:

1. **One stack per change.** Each stack holds the changed corner and a few
   unchanged corners.
   - Controls are picked from corners at least 150 m from any listed change,
     on other streets, with no listed work in the window.
   - They are matched on bike crashes in the earliest years available
     (about −4 to −3), on car-only crashes and on the street model's
     prediction.
   - Years −2 and −1 are kept out of the matching, so that the check in
     step 3 is not just the matching played back.
   - A control used in several stacks is counted once in the error.
2. **Counts per corner and year, from −4 to +4.** Records from January 2015
   to October 2026 give 142 months, so not every change has every year. The
   number of corners in each year is shown.
   - A Poisson model is fitted with a fixed effect for each corner in each
     stack and one for each stack-year.
   - The corner effects absorb a misfit of the street model only where it is
     constant over time.
   - Errors are clustered by project corridor.
3. **A check that changed and matched corners moved together in years −2
   and −1.** If they did not, the section says the figure can't be given.
   Passing does not prove they would have moved together afterwards.
4. **The figure** is the average of the after years, with its range and the
   year-by-year picture.

Until that exists and has been reviewed, the report section describes and
does not judge.

## Limits that remain

- **No rider counts** at corners.
- **Projects missing from the list,** or done in stages, blur the periods.
- **Cities pick corners for reasons nothing here measures.** A matched
  comparison reduces this but cannot remove it.
- **A council reader will take any figure as a verdict.** The wording must
  say what was measured and what was not.
