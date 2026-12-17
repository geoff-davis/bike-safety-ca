# How we judge whether a street change worked

A city rebuilt a corner: a protected lane, a new signal or a turn ban. Have bike crashes
there gone down since? This page says what the project does about that question today,
how it handles gaps in police reporting, what its checks found, and what was tried and
set aside.

Crash data: TIMS (SafeTREC, UC Berkeley) and CCRS (California Highway Patrol).

Counting crashes before and after is not enough, for three reasons:

1. Corners are often rebuilt *because* they had a bad few years. A bad stretch tends to
   be followed by a better one with no change at all (regression to the mean), so almost
   any project looks like a success.
2. Crashes everywhere rise and fall for unrelated reasons, such as the 2020 shutdown,
   more e-bikes, or fewer downtown commuters.
3. Crash *reports* change too. A police department can switch records systems, stop
   filing minor crashes, or file them under another code. Fewer reports then does not
   mean fewer crashes.

## What we do

Six cities so far have a list of confirmed street changes: San Francisco, Oakland,
Berkeley, Cupertino, Palo Alto and Los Altos. For each changed corner in those cities we
do three things:

- Check whether its bike crashes have gone down since the change. If they have, or the
  change is too recent to tell, the corner moves off the ranked list into a section
  called "Changed, still watching".
- Add up all of a city's changed corners and compare their bike crashes since the change
  with the number expected if nothing had been done. We work this total out two ways.
- Show the corner's crashes year by year in the full city report.

None of these shows that a particular project worked.

### The records and the change lists

- Crashes: police-reported injury crashes from TIMS and CCRS, merged so each duplicate
  counts once.
  - Crashes without an injury are left out, because CCRS has reports of them and TIMS
    does not.
  - Each crash is placed at an intersection by the site's rules (`holdout.placed`,
    `network/junctions.py`): within 35 m, or up to 100 m where the report's street names
    match. A crash coded farther from every intersection is not counted.
  - A *bike crash* has a cyclist among its parties. A *car-only crash* has motor
    vehicles alone.
- Changes: the confirmed changes in `config/streets/changes.yaml`, or in another list in
  the same form, such as `config/streets/sf_quick_builds.yaml`.
  - Each is a corner (the intersection within 30 m of the listed point) and the month
    the change was finished.
  - A later confirmed change at the same corner ends the earlier one's after period.
  - Planned changes are notes only.
  - A list can mark a confirmed change as paint only, or as a project that only ends at
    the corner. The rough screen uses those marks.

### The rough screen for the ranked list

`python -m bike_safety_ca.checks.rough_change` sorts each listed corner that has a
confirmed change. It compares the corner only with its own past: its bike crashes a
year since its latest physical change with before (in Palo Alto and Los Altos, its share
of its police's bike crashes). A corner whose physical change is under 24 months old, or
whose measure is lower since, leaves the ranked list for a section called "Changed,
still watching". Otherwise it stays ranked, with a dated note: that includes paint-only
and project-ends-here changes, and corners with too few months of records since to
measure. The screen is separate from the per-corner test described under "The city
figures". The project owner settled its rules on 2026-12-17.

Which change counts:

- A paint-only change, or a project that only ends at the corner, gets a dated note and
  never takes the corner off the list.
- A place changed only in part counts as changed, and the rule below decides.
- With several changes, the latest confirmed physical change sets the clock. Paint-only
  and ends-here changes do not reset it. Earlier changes are shown as history.

The rule, in order:

1. Under 24 months since the change, it is too soon to tell. The corner leaves the
   ranked list for the section "Changed, still watching". The age is measured to the
   last month before those that look short of reports ("Late filing" below).
2. With under 12 months of usable records since, the corner is unmeasured. So is a
   corner judged by share when its police recorded no bike crashes on one side or both,
   and a corner judged by crashes a year with no usable months before the change. It
   stays ranked, with a dated note.
3. Otherwise the screen compares bike crashes a year since the change with before, or
   the corner's share of its police's bike crashes where that is the measure. If the
   rate is lower, the corner moves to "Changed, still watching" and the places below it
   move up. If not, it stays ranked with a dated note.

Only corners the list would have shown are named in that section. The rates count the
month of the change as since and drop no months around it. Flagged agency-years are left
out, except in Los Altos ("Palo Alto and Los Altos" below). So are the latest month and
any months before it that look short of reports ("Late filing" below).

The note on a corner with a lower rate also draws on a rough test of how the corner's
bike crashes would split between before and since with no change, given its police
agency's bike crashes across the city each year. The test leaves out the month of the
change, the month after, and the 12 months before, because corners are often fixed after
a bad run. Where a count as low as the corner's would happen less than 1 time in 20 with
no change, the note says "Fewer so far". Otherwise it says "Fewer so far, but too few
crashes to tell". The test does not move a corner on or off the list.

Read the result as a rough sort for the list, not a finding that a project worked. The
rate rule compares a corner with its own past, so a corner picked after a bad stretch
will tend to read lower with no change at all. A few years of crashes at one corner can
rise or fall by chance. "Changed, still watching" is worded to avoid calling a corner
fixed, and the section says so.

### The city figures

Two figures add a city's changed corners together. One comes from the rough screen and
one from the per-corner test.

The screen's city line adds up every changed corner old enough to read: bike crashes
since the change, against the number expected with no change. The expected number comes
from the rough test above. The line also gives the range that ratio would fall in with
no change. The range takes the corners as independent and is not calibrated, so a ratio
outside it is a reason to look, not a result. "Late filing" below has the current lines
for Oakland and San Francisco.

The per-corner test is "Did one corner change?" in the [guide](guide.md)
(`python -m bike_safety_ca.checks.corner_change`). For each changed corner, it estimates
how many bike injury crashes the corner would most likely have had since the change *if
nothing had been done*, and compares that with the number it had. Three steps:

1. Predict the corner from corners like it. The street model that ranks places on this
   site uses the bike crashes at the other corners on its streets, and its car crashes.
2. Blend that prediction with the corner's own bike crashes before the change. This is
   meant to correct for regression to the mean.
3. Carry the blend forward by the change in bike crashes the same police department
   recorded at every other intersection over the same months. That carries the citywide
   effects of the pandemic, of changes in riding and driving, and of changes in that
   department's reporting.

The test also puts a label on each corner. No report shows those labels ("Labels on
single corners" below has the reasons and the method in detail). Its city figure is
still used.

The city figure pools the changes that have an estimate and 36 months or more since.
`run` and the command line both use these rows. The unit is a change, not a corner:
three corners in the SF list each have two changes that qualify. Hauer's pooled index
is:

  θ = (Σnᵢ / ΣE[Yᵢ]) / (1 + ΣVar(λᵢTᵢ) / (ΣE[Yᵢ])²)

with a normal 95% interval.

The interval assumes the changes are independent, and they are not.

- Changes with the same dates and agency share a trend. For two equal rates sharing T
  exactly, the trend's part of the variance is twice what the sum assumes. Trends differ
  by date and by which corner is left out, so the net effect is smaller and not known.
- Corners on one corridor share local shocks.
- A corner with two changes reuses its counts.
- Changed corners also sit in each other's trend and street averages, which can move the
  index either way.

The interval is a working approximation. Its real coverage is not known, and resampling
corridors alone would not settle it.

For San Francisco's quick builds the figure is 1.08. It depends on how the corners were
picked, which we can't yet check. If they were picked after a bad stretch, the projects
look better than they were. If the model misreads busy bike streets, they look worse.
The 1.08 is not shown to be too high or too low.

### What the city report shows

The full city report has a section, "How past changes have gone", that *describes* and
does not judge:

- each changed corner's bike crashes in up to 48 months before its first confirmed
  change, and from two months after its last;
- a year-by-year picture of those corners' bike crashes against the rest of the city,
  from four years before the first change through the fifth year after it (years -4 to
  +4, nine in all), shown only where at least 10 corners have records for all nine; the
  pooled comparison uses years 0 to +3;
- the same picture for car crashes, as a check on reporting and traffic.

"Year-by-year profile" below has the San Francisco figures.

### Reporting problems

Fewer reports does not mean fewer crashes. The tools leave out the years in which a
police agency's reporting is flagged as unusual. They stop counting before the latest months
that look short of reports. They judge corners in Palo Alto and Los Altos by a
different measure. The next section explains each.

## Police reporting gaps

In this section a *ratio* is the city's yearly count divided by its 2016–2019 average,
relative to the same ratio for all cities in our records together. A ratio of 1.0 means
the city moved with everyone else.

### The check

`python -m bike_safety_ca.checks.reporting` compares each police agency's yearly injury
crashes and bike injury crashes with its own usual year, against the other agencies.

- The agency reporting table flags agency-years (one police agency in one year) whose
  injury crash count was out of line with that agency's usual years, judged against the
  region. A collapse shared by every agency can be flagged too. The module's docstring
  gives the full rule.
- The report section and the rough screen also leave out a year marked only as a
  possible fall (or rise) when the years on both sides are certain ones.
- San Francisco has no flagged agency-year.
- City pages warn where a department the city relies on files far fewer reports for a
  lasting stretch (`city_drops`).

A flag prompts a question to the department. It is not proof.

### Late filing

This applies to every city. Police file reports late, so the last months of each
download hold too few. In the December 2026 downloads:

- Oakland's injury crashes on record ran at about 70% of their usual level from April
  2026 and about half from July. Bike crashes ran at about a third.
- Cupertino's records thinned from July 2026, and Fairfield's from September.

The tools now set aside the latest months that look short of reports
(`complete_through`). The latest month is always left out. Walking back from the month
before it, a month is also set aside while it
holds under 80% of the median month in the year before the latest 12. At most 12 months
are set aside this way. Where a usual month has under 10 injury crashes, the rule is not
applied, and only the latest month is left out. This is an estimate, not a test of completeness: a month at 85% of usual is
kept though it may still be missing reports, and a real fall in crashes below 80% would
be set aside with the late months. The months kept can still be a little short.

- The rough screen, the report section "How past changes have gone" and the per-corner
  test count only to that month.
- The screen's "too soon" age is measured to it.
- Corner pages end their "since" counts there and say so.

The effect:

- Oakland: these results come from the download the screen was run on, which counts
  through March 2026. In a newer download the rule keeps months through June 2026, which
  has not been run. With March as the cut, 47 corners moved to "too soon", and 1 whose rate
  had read lower no longer did, so it went back on the ranked list. The city line went
  from 282 since against 266.7 expected to 271 against 252.5.
- San Francisco lost 1 month. 3 corners whose rate had read lower no longer did. The
  city line did not change (430 since, 442.3 expected).
- Berkeley lost 1 month, with no change.
- The per-corner test's city figures for San Francisco, 1.08 (0.96 to 1.20), and
  Oakland, 1.25, did not change. Berkeley's went from 1.56 to 1.58.

### Palo Alto and Los Altos

The two police departments share a records system (Tri-Cities). From 2023, Los Altos
reports are filed under Palo Alto's agency code, and the project's config reassigns
them.

Palo Alto's ratios:

- Injury crashes: 0.63 in 2020, 0.70 in 2021, 0.46 in 2022, 0.21 in 2023, 0.37 in 2024
  and 0.24 in 2025.
- Bike crashes: 0.25 in 2022, 0.07 in 2023, 0.19 in 2024 and 0.07 in 2025.

A fresh state download on 2026-12-17 matched the November copy for 2016–2025, and the
county transport agency's data shows the same gap. That points away from reports merely
still in transit, but does not show where the loss happens or rule out much later
filing.

Reports appear to have resumed in mid-2026. Palo Alto's injury crashes on record ran at
about 24–33 a month from June 2026, against about 8 a month in the year before.

In Los Altos, measured against Mountain View police's trend, crashes on record ran about
half short in 2024–2026. Bike crashes ran about half short in 2023, 2024 and 2026, but
not in 2025. The reports that remain look even by area, hour and season. That does not
show that every corner lost the same share of its reports: two corners in one area can
lose different shares while the area's total stays in step. It only rules out the
largest unevenness, so judging a Los Altos corner by its share is a reasonable
approximation, not a proven fair measure.

How the two cities are treated:

- Counts over flagged years are given as "at least".
- The rough screen judges a corner by its share of its own police agency's bike crashes,
  not by crashes a year (`--by-share`). A fall on every street alike leaves that share
  alone. The share counts only the crashes that agency reported at the corner.
- Los Altos keeps its flagged years (`--keep-flagged`), on that approximation.
- In Palo Alto so few bike reports remain for 2023–2025 that the share means little. A
  corner whose police recorded no bike crash on one side is "unmeasured". 3 Palo Alto
  corners are.
- Filling the gap needs a records request to the departments.

### Other flagged cities

Of these cities only Cupertino has a change list, so no other changed-corner result
depends on them.

- San Mateo: no bike crash is on record for 2015–2016, and injury crashes ran at about
  half (ratios 0.53 and 0.45). That looks like records starting later rather than a
  department filing less. 2021–2022 show a mild dip (injury 0.83 and 0.75; bike 0.83 and
  0.62). The missing early years can still reorder corners whose crashes fall in
  different years, and that has not been checked. A per-year figure should start in
  2017.
- Santa Rosa: a real gap from 2021. Injury ratios were 0.48 in 2021, 0.58 in 2022 and
  0.72 in 2023. Bike ratios were 0.24, 0.45 and 0.51. Both were back near normal by
  2025–2026 (injury 0.75 and 0.84; bike 0.93 and 0.85). The city page's check flags the
  department's step (about 679 injury crashes a year before, 384 after). The reports
  that remained were spread across the city much as before: comparing 2016–2019 with
  2021–2023 across 16 areas, the largest change in any area's share was 2.8 percentage
  points. That rules out the largest unevenness, not differences between corners.
- Hayward: a lasting fall from mid-2025. Injury crashes ran at about 66–96 a quarter,
  against about 135–180 before. Bike crashes ran at 1–3 a quarter, against 3–17. The
  fall was not even: across 16 areas the largest change in share was 9.1 points. A share
  measure would not be safe there.
- Alameda: the police department's reports nearly stop from the second half of 2025.
  Injury crashes ran at 7–22 a quarter, against about 40–66, and no bike crash is on
  record after September 2025. The download has crashes into October 2026. Where the
  reports are held up is not known.
- Santa Clara: the police department's reports nearly stop from about April 2026. The
  last three quarters hold 10, 13 and 5 injury crashes, against about 80–107, and 2026
  holds 1 bike crash.
- Cupertino: injury crashes fell to about 0.7 of the trend from 2019, when the county
  sheriff's reports there stepped down (about 137 a year to 71). Bike crash reports held
  up (0.76–1.08 in most years, 0.56 in 2021), so the change screen there is left as is.

### Which gaps matter

- Palo Alto and Los Altos matter most, and are already cautioned.
- In Hayward, Alameda and Santa Clara the gap affects the latest year or two. Even a gap
  that takes the same share from every corner can reorder corners whose crashes fall in
  different years, and Hayward's looks uneven. How far the rankings move has not been
  checked. Yearly charts read the gap as a fall in crashes, and those cities'
  pages warn of it.
- Santa Rosa's 2021–2023 gap is past, and by area the reports left were spread much as
  before.
- A records request may be worth making for Hayward and Alameda as well as the two
  Tri-Cities departments.

### The rankings

The risk ranking and the "more crashes than similar" ranking count every month to the
end of the records, thin ones included. Their "`records to <month>`" label gives the
last crash date, not the last month the tools count. The thin months are a few out of
about 140, but they can still reorder corners, and how much has not been checked. This
is reported here, not changed.

## What the checks found

All figures are for the San Francisco quick-build list: 186 confirmed changes at 161
corners, 164 of them with 36 months or more since. Records run through October 2026.

### Sensitivity of the city figure

A one-off script called `corner_change.run` with each variant. Every row pools the same
164 changes unless the table says otherwise.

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

- The "500 corners" group was picked on crashes in every year, including the after
  period, so the outcome helped choose the comparison.
- The distance groups were drawn once, around every listed corner, and can include
  corners on the same project corridors that were changed but not listed.
- The figure is not stable over time: it is lower over the first three years after than
  over the full period.

### Year-by-year profile

In San Francisco, measured against the rest of the city, the changed corners had about a
fifth fewer bike crashes in the four years after their changes than in the four years
before. Car crashes, measured the same way, moved by a tenth at most. The bike figure
had been lower four years before than in the three years just before the changes. A bad
stretch before the corners were picked, changes in riding or reporting near them, or the
projects themselves could each explain the drop, and the counts can't tell them apart.
So the report section does not say the projects worked.

To tell a bad stretch from a lasting misfit, we followed the changed corners year by
year, from four years before their first listed change through the fifth year after,
using the 144 corners with all nine years.

Each figure is a per-corner comparison, not the group's share of the city. For each
corner and year, we take the corner's crashes and the crashes at every intersection
outside the 161 listed ones in the same months, add both up over the 144 corners, and
give the first per 1,000 of the second.

- Year 0 covers the ten months from two months after the change, scaled to a year.
- The summaries below pool counts; they do not average the yearly figures.
- No reporting flags apply: San Francisco has none.
- The profile runs through later listed work: 18 of the 144 corners have another listed
  change inside it.
- Both lines are counted from January 2015. The car-only line is counted the same way
  over car-only crashes.

| Year from the change | −4 | −3 | −2 | −1 | 0 | +1 | +2 | +3 | +4 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Bike injury crashes | 1.27 | 1.61 | 1.43 | 1.62 | 1.17 | 1.19 | 1.11 | 1.09 | 1.33 |
| Car-only injury crashes | 0.67 | 0.63 | 0.69 | 0.66 | 0.62 | 0.70 | 0.73 | 0.71 | 0.69 |

- Pooled over years −4 to −1, the figure was 1.48. Over years 0 to +3 (46 months) it was
  1.14: a ratio of about 0.77.
- Year −4 was lower than years −3 to −1, which were about 1.5. Against year −4 alone,
  the after figure is about 0.90 of the before. A bad stretch before the corners were
  picked would look like this. So would local changes in riding or reporting. We know
  neither the dates of the decisions nor the rules for choosing corners.
- The car-only line moves little, with a small rise from year −1 to year +2. A steady
  line would not prove steady traffic or reporting: changes in volume and in risk can
  offset each other.
- Year +4 is a fifth bin after the change, outside the pooled after figure. Most of it
  falls in 2024–2025.
- The severity split is too small to read year by year: killed or seriously injured
  comes to 2 to 11 crashes a year. Minor injuries follow the total.

This profile is a description, not a test. It shows the pattern a matched comparison
would have to explain.

### Traffic and exposure

- Citywide changes are carried by the trend. Leaving out 2020–21 barely moves the figure
  (sensitivity table).
- Local changes are not.
  - Downtown and South of Market emptied more than the city did in 2020–22.
  - The comparison group moves the figure by about ±0.06.
  - The car-only line's small rise cannot rule a local change in traffic or reporting in
    or out.
- Riders drawn to the new lane count in the total: the figure is about crashes, not risk
  per trip. SFMTA's public counters on some of these streets could show whether riding
  there grew faster than citywide.
- Spillover: we ran pretend changes at the 358 unlisted corners within 30 to 150 m of a
  listed one, each dated by the earliest listed change nearby. All entered the pooled
  figure, which read 1.07 (0.92–1.23). Many are on the same project corridors, so this
  cannot rule out crashes moving along a corridor. Crashes not placed at any
  intersection are not counted, so the test cannot see crashes that moved to mid-block.

### Reporting changes

- Source system: in San Francisco, nearly every bike injury crash through 2025 is from
  TIMS. CCRS records begin in 2026.
  - The switch falls in the after period only of changes followed into 2026. Changes
    that a later change ends before 2026 miss it.
  - In 2026 a similar share was placed by intersection center lines: 51% at changed
    corners, 48% elsewhere. That alone does not prove reporting was equally complete.
- Agency: San Francisco has one main agency. Where several report, the trend follows the
  main agency only, but the corner's count includes every agency. A change at the minor
  agency would then read as a change at the corner. Freezing the agency mix before
  follow-up is a stated limit.
- Injury coding: counting all injury crashes guards against moves between injury grades,
  but not across the line between injury and no injury.
- Crash mix: a protected lane can change *what* happens, with more solo falls or
  bike-to-bike crashes, which police record less often. That could look like a fall in
  crashes.
- Late reports: when these checks were run, only the last month was dropped, and nothing
  tested whether the months before it were complete. The tools now also set aside earlier
  months that look short of reports ("Late filing" above). That takes one more month from San Francisco and
  leaves the 1.08 unchanged.

## What we tried and set aside

The first version of this work put a label on each changed corner and corrected the city
figure. Two independent reviews led us to drop both. The per-corner test remains as an
analysis tool, so its method is kept here as background.

### Labels on single corners

The test's labels on single corners can't be defended in a report. Their error rate is
not known, and readers would take "more than expected" as "the project failed". The
reports do not show them. They stay in the tool for screening.

The rest of this section is how the test reaches an expected count and a label.

#### Periods

For a change finished in month *m*:

- Before: from the start of the records to *m* − 1.
- After: from *m* + 2 to the last month counted ("Late filing" above), stopping before
  the next confirmed change at the corner.
- Months *m* and *m* + 1 count in neither.
- A change needs at least 12 months before it to be studied.
- Every crash in a flagged agency-year is left out.
- The months of the main agency's flagged years are left out of both periods. The main
  agency filed the most of the corner's bike crashes in its two periods, or of the
  city's when the corner has none.

#### Step 1: what corners like it have

`crash_history.fit_street_model` is fitted to every intersection's bike crashes in the
before period:

  μᵢ = c · (bike average of i's streets)^b · (i's car crashes, blended with its
  streets')^a

with negative binomial variance μ + α·μ (spread power 1).

The streets' bike average leaves corner *i*'s own count out of its direct sum. The
corner is still one of the observations the coefficients and α are fitted to, and it is
in the road-length prior: ordinary in-sample empirical Bayes, not a strict
leave-one-out. From the fit we keep μᵢ and the gamma prior's shape kᵢ = μᵢ/α.

#### Step 2: the blend

With Nᵢ the corner's own bike crashes before the change, the posterior rate over the
before period is gamma with shape kᵢ + Nᵢ and mean bᵢ = μᵢ · (kᵢ + Nᵢ) / (kᵢ + μᵢ).

The weight on the own count is μᵢ / (kᵢ + μᵢ) = α / (1 + α). At spread power 1 that
weight is the same at every corner, whatever its expected count or the length of its
record. So when the model reads a group of corners low, the blend never fully trusts
their own record.

The method follows Hauer (1997) and the *Highway Safety Manual*, Part B, chapter 9.

#### Step 3: the trend

R₀ and R₁ are the main agency's bike crashes at every other intersection in the before
and after periods.

- R₁ / R₀ carries the blend forward and makes up for the periods' different lengths.
- Other changed corners stay in the comparison. The 161 changed corners hold a small
  share of the city's crashes, so this moves the result only slightly, in a direction
  that depends on how those corners changed. Leaving them out could bias it the other
  way: the rest of the city would then be a group picked for its quieter record.
- A change is skipped when R₀ < 20.
- A change gets no estimate when R₁ < 20 or the after period has no months.

#### The expected count, the range and the label

The expected count comes from 200,000 simulated draws (seed 414). Each draw takes:

- λ ~ Gamma(kᵢ + Nᵢ, mean bᵢ);
- T = G₁ / G₀, with G ~ Gamma(R + ½);
- Y ~ Poisson(λT).

Notes:

- The trend's mean is (R₁ + ½)/(R₀ − ½), slightly above R₁/R₀. The difference is
  negligible at city counts.
- The model's coefficients are taken as known. Their uncertainty is not in the range.
- The label follows the corner's count since the change, n:
  - *too soon to tell* below 36 months since;
  - otherwise *fewer* if P(Y ≤ n) < 1/40;
  - *more* if P(Y ≥ n) < 1/40;
  - else *no clear change yet*.
- The tails are conditional on the model. They leave out time variation beyond the trend
  and the uncertainty of the fit, so their real error rate is not known.
- The two labels are not equally reachable. "Fewer" needs P(Y = 0) < 1/40. Under a plain
  Poisson count that takes an expected count over 3.7, and more with the gamma spread,
  so 3.7 is a floor, not a guarantee. Below it a corner can be labeled "more" but never
  "fewer".
- "Too soon to tell" also stays whenever R₁ < 20, however many months have passed.

The rough screen for the ranked list has its own thresholds, set out under "What we
do".

### Placebo in place

`--placebo YYYY-MM` pretends a change happened in a given month at the 50 corners with
the most bike crashes before it.

- In San Francisco the pooled index was 0.99 (pretend changes in 2019) and 0.95 (2021).
- In the Los Altos area it was 1.25 and 1.20, with ranges that include 1. Read these two
  with caution: Los Altos and Palo Alto show low bike-crash counts since 2023, years
  that follow both pretend dates.
- The `placebo` function does not check the change list, so a pretend corner can be one
  that really changed. Neither result is a sample known to be unchanged, so neither
  measures how often the labels are wrong.

### The check before the change, and why it was withdrawn

A placebo in time pretended each change happened 36 months earlier, with its after
period ending the month before the real change. The two-month gap after the pretend date
leaves at most 34 months counted. A change needed 12 months of records before its
pretend date, so 171 qualified (one in April 2018, for example, did not). The 36-month
rule for a verdict was switched off. The check read 1.34 (1.16–1.53).

The first draft took this as a measure of the model's bias and divided by it. Both
reviewers showed why that is wrong:

- Its window may be the selection window. The pretend after period is the 34 months
  before each project was finished, and we don't know when or on what each project was
  chosen. If those years informed the choice, and corners were picked after a bad
  stretch, the check reads high even with a right model and no effect, and dividing by
  it invents a benefit.
- It shares data with the real test. Its after window lies inside the real test's before
  period, so noise there pushes the two figures in opposite directions.
- It mixes in earlier projects: some windows include earlier work at the same or nearby
  corners.

The correction (about 0.81) and the conclusion it led to are withdrawn. The 1.08 is not
shown to be too high or too low.

We also tried scaling the model to the changed corners' own before count, as a group.
That gave 0.93 (0.83–1.04), and 1.10 for the same check in time. Each fit scaled to
every listed corner, including ones already changed by then. It rests on the same
unresolved question, so it is not adopted either.

### The two reviews

Codex (round 1, loop `change-method-1`) and a second, independent Claude reviewer each
read this write-up and the code. Neither saw the other's report. They agreed on three
points:

1. The labels on single corners can't be defended in a report.
2. The city figure (1.08 for San Francisco's quick builds) depends on how the corners
   were picked, which we can't yet check. The correction in our first draft is
   withdrawn.
3. A matched comparison, year by year, is a better design. It is the next step to build.

The table has each finding and our response. A quoted name is the section that sets the
finding out.

| Finding | Response |
| --- | --- |
| "The expected count, the range and the label"; also 164 tests at once | Labels are not shown in any report. They stay in the tool for screening. The rough screen is a separate sort for the ranked list. |
| "The check before the change, and why it was withdrawn" | Correction and conclusion withdrawn. |
| "Leave-self-out" overstated | Corrected (Step 1). |
| Constant EB weight (Step 2) | Testing spread power 2 or a fitted power, chosen by calibration at corners like these, is on the list. |
| City figure pooled different rows in the code and the table | Fixed: `run` now pools only changes with 36 months or more since, with a test. |
| "The city figures": the interval assumes independence | A corridor bootstrap that refits the model is one candidate, to be validated; no interval method is established yet. |
| "Sensitivity of the city figure": how comparison groups were chosen | Stated beside the table. |
| "Reporting changes" | Stated there. |
| Before period from 2015 assumes a stable share for years | The profile shows the share moving. The report section caps each corner's before period at 48 months. A cap for this tool, about five years, is on the list. |
| Matched comparison is the better design (both); the stacked form is the second reviewer's suggestion | Proposed as the next step (below). |

## The next step: a matched comparison, year by year

Both reviewers recommended matched comparisons. Our proposal, to be reviewed
before it is built:

1. One stack per change: the changed corner and a few unchanged corners.
   - Controls come from corners at least 150 m from any listed change, on
     other streets, with no listed work in the window.
   - They are matched on bike crashes in the earliest years available
     (about −4 to −3), on car-only crashes and on the street model's
     prediction.
   - Years −2 and −1 are kept out of the matching, so the check in step 3 is
     not just the matching played back.
   - A control used in several stacks is counted once in the error.
2. Counts per corner and year, from −4 to +4. Records from January 2015 to
   October 2026 give 142 months, so not every change has every year. The
   number of corners in each year is shown.
   - A Poisson model is fitted with a fixed effect for each corner in each
     stack and one for each stack-year.
   - The corner effects absorb a misfit of the street model only where it is
     constant over time.
   - Errors are clustered by project corridor.
3. A check that changed and matched corners moved together in years −2 and
   −1. If they did not, the section says the figure can't be given. Passing
   does not prove they would have moved together afterward.
4. The figure: the average of the after years, with its range and the
   year-by-year picture.

Until that exists and has been reviewed, the report section describes and
does not judge, and the rough screen stays a sort for the list.

## Limits that remain

- No rider counts at corners. A new protected lane draws riders, and more riders can
  mean more crashes even when each trip is safer. The counts are crashes, not risk per
  trip.
- Projects missing from the list, or done in stages, blur the periods.
- Cities pick corners for reasons nothing here measures. A matched
  comparison reduces this but cannot remove it.
- Late filing: the rule for which months to count is a rule of thumb. A month just
  over its 80% line can still be short of reports. Where a usual month has under 10
  injury crashes the rule is not applied, so thin months at the end stay in the counts.
- A council reader will take any figure as a verdict. The wording must say
  what was measured and what was not. That is why "Changed, still watching"
  calls no corner fixed.
