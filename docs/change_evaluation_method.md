# How we judge whether a street change worked

Crash data: TIMS (SafeTREC, UC Berkeley) and CCRS (California Highway Patrol).

This page has two parts. "In short" says what the project does and what it has found.
"Details for those who want them" gives the rules, the figures, the gaps in police
reporting city by city, and what was tried and set aside.

## In short

### The question

A city rebuilt a corner: a protected lane, a new signal or a turn ban. Have bike crashes
there gone down since?

Counting the crashes before and after is not enough, for three reasons:

1. Cities often rebuild a corner because it just had a bad few years. A bad stretch
   tends to be followed by a better one even if nothing changes.
2. Crashes everywhere rise and fall for unrelated reasons, such as the 2020 shutdown,
   more e-bikes, or fewer downtown commuters.
3. Crash *reports* change too. A police department can switch records systems, stop
   filing minor crashes, or file them under another code. Fewer reports then does not
   mean fewer crashes.

### What we do

Six cities so far have a list of confirmed street changes: San Francisco, Oakland,
Berkeley, Cupertino, Palo Alto and Los Altos. For each we do three things.

1. **Check each changed corner on the city's "More crashes than similar intersections"
   list** (the numbered places in the city report and on the city page). We compare the
   corner's share of the city's bike crashes before its latest physical change with its
   share since. Using the share means a citywide rise or fall in riding or police
   reporting does not make the corner look safer or worse. If the share is lower by more
   than a tenth since the change, or the change is less than two years old, the corner moves to a section
   called "Changed, still watching". Otherwise, or when there is too little record to
   tell, it stays on the list with a dated note. Readers see only where the corner is
   and what was changed and when, not the shares or counts the rule used.
2. **Add up the changed corners across the city.** We compare the bike crashes at those
   corners since their changes with the number we would expect if nothing had changed.
   We work out "expected" in two ways and report both: a simple one that follows the
   citywide trend, and a more detailed one that also uses similar corners and each
   corner's own history. Each way adds up the crashes it can use and compares them with
   its own estimate, so the two can cover different changes.
3. **Show readers what was changed and when, and no crash counts before and since.**
   Since December 2026 no page gives a changed corner's crashes before and since, a rate,
   a share or a word on how the change has gone. One corner has too few crashes for its
   counts to mean much, and the checks of all the changed corners together so far show
   no clear effect (see "What we found"). Each corner's crash timeline stays on its
   page and on the crash map, with the change marked as a date. The checks still run,
   as tools, and the counts could come back for a test that pools enough corners and
   comes out clear.

### What we found

At the corners changed by San Francisco's quick-build projects, there were about a fifth
fewer bike crashes in the four years after the changes than in the four years before,
compared with the rest of the city. Checks made in December 2026 ("Checks of the San
Francisco drop" below) point mostly to timing and place. Most of these corners are
downtown, and most changes were made from 2019 to 2021, so the four years after fall
mostly in the pandemic years. Corners with no listed change in the same part of the
city and with as many bike crashes early on fell almost as much. Pooled over the later
years the records reach so far, the fifth to eighth after the changes, the changed
corners' share was back where it was before. The counts can't show that the projects lowered crashes, and they can't rule out a modest
effect either.

The more detailed way of working out "expected" gives a total for the same projects
close to "no change". That can't be read as a verdict either way.

### Where police reports went missing

In some cities the police reports on record fell sharply. A corner changed around then
could look safer partly or wholly because fewer of its crashes were recorded. The share
in step 1 above already allows for a fall that is even across the city. We also adjust
in three ways:

- Counts over the affected years are shown as "at least".
- Years with too few reports are left out, except in Los Altos, where the reports that
  did arrive look evenly spread.
- A corner with under a year of usable months since its change is not judged.

City by city:

- Palo Alto: reports fell from 2020, fell further in 2022, nearly stopped in 2023–2025,
  and appear to have resumed in mid-2026.
- Los Altos: reports fell, mainly from 2024.
- Hayward: a lasting fall from mid-2025.
- Alameda: reports nearly stop from the second half of 2025.
- Santa Clara: reports nearly stop from about April 2026.
- Santa Rosa: a gap in 2021–2023, now past.
- San Mateo: the records for 2015–2016 are thin, which looks like records starting
  later.
- Every city: police file reports late, so the latest months of a download are short.

Palo Alto and Los Altos are adjusted as above, and the checks on changed corners leave
out the late months in every city. The city pages for Hayward, Alameda and Santa Clara
warn of the gap. The rankings do not yet allow for the gaps in Hayward, Alameda, Santa
Clara and Santa Rosa, or for the late months in any city.

### What none of this shows

None of this shows that a project worked, or that it failed. Moving a corner off the
list is a rough way to order it. The city totals and the year-by-year picture describe
what happened at the changed corners, and cannot separate a project's effect from
chance, from how the corners were picked, or from changes in riding and reporting.

## Details for those who want them

Each section below starts with a sentence or two in plain words and then gives the
detail. Code paths and command names are collected in "Commands and files" at the end.

### The records, and how a change is matched to a corner

We count police-reported injury crashes, each placed at an intersection. A change is a
dated entry in a list of confirmed street changes, matched to the intersection at its
listed point.

Crashes:

- Police-reported injury crashes from TIMS and CCRS, merged so each duplicate counts
  once.
- Crashes without an injury are left out, because CCRS has reports of them and TIMS does
  not.
- Each crash is placed at an intersection by the site's rules: within 35 m, or up to
  100 m where the report's street names match. A crash coded farther from every
  intersection is not counted.
- A *bike crash* has a cyclist among its parties. A *car-only crash* has motor vehicles
  alone.

Changes:

- The confirmed changes in the project's change list, or in another list in the same
  form, such as the San Francisco quick-build list.
- Each is a corner (the intersection within 30 m of the listed point) and the month the
  change was finished.
- A later confirmed change at the same corner ends the earlier one's after period.
- Planned changes are notes only.
- A list can mark a confirmed change as paint only, or as a project that only ends at
  the corner. The list check uses those marks.

### The list check: which changed corners stay on the list

The list check is step 1 of "What we do" above. It decides whether each corner with a
confirmed change stays on the "More crashes than similar intersections" list (the
numbered places in the city report, and the stand-out corners on the city page and crash
map). In this part "the ranked list" means that list. The "Risky intersections" list is
not changed, and a corner among the places to watch (few crashes, none serious) stays
there. The check compares the corner only with its own past.

The list check is separate from the per-corner test described under "The two city
totals". The project owner settled its rules on 2026-12-17.

#### The measure

In every city the measure is the corner's share of the bike crashes reported by its
main police agency, the one that files most of its reports. It is worked out over the
usable months since the corner's latest physical change, and again over the usable
months before it. If riding or reporting rises or falls by the same proportion at the
corner and across the agency, the share does not change. Bike crashes a year over the
same months are shown beside the share for reference, and do not decide.

Hayward, Alameda, Santa Clara and Santa Rosa have gaps in reporting but no change list
yet, so the check does not run there. If one gets a list, the share is only safe where
the reports that remain are spread evenly across the city; in Hayward they are not
("Other cities" below).

Which months are usable:

- The month of the change counts as after the change, and no months around the change
  are dropped.
- Years in which a police department's reporting is flagged as unusual ("How a year is
  flagged" below) are left out, except in Los Altos ("Palo Alto and Los Altos" below).
- The latest month, and any months before it that look short of reports, are left out
  ("Late filing" below).
- A year in which the corner's main police department recorded no bike crashes anywhere
  in the city is left out, since the corner's crashes cannot be weighed against it. So a
  change more than two years old can still have under 12 usable months since.

#### Which change counts

- A paint-only change, or a project that only ends at the corner, gets a dated note and
  never takes the corner off the list.
- A place changed only in part counts as changed, and the rule below decides.
- With several changes, the latest confirmed physical change sets the clock. Paint-only
  and ends-here changes do not reset it. Earlier changes are shown as history.

#### The rule, in order

For a corner with a physical change, in order:

1. Under 24 months since the change, it is too soon to tell. The corner leaves the
   ranked list for a section called "Changed, still watching". The age is measured to
   the last month before those that look short of reports ("Late filing" below).
2. A corner can't be judged (the tool's word is "unmeasured") if it has under 12 months
   of usable records since the change, or if its main police agency recorded no bike
   crashes anywhere in the city before the change, or none since. Such a corner stays
   on the list, with a dated note.
3. Otherwise the check compares the corner's share since the change with its share
   before. If it is lower by more than a tenth of the before share, the corner moves to
   "Changed, still watching" and the places below it move up. If not, the corner stays
   on the list with a dated note. The margin (`LOWER_MARGIN`, 10%) keeps a call from
   turning on a hair: a corner with one bike crash before and one since can read a
   little lower only because the city's total grew. Staying on the list is the cautious
   side, since it hides nothing.

The "Changed, still watching" section names only corners that would otherwise have
appeared on the ranked list.

#### The rough test, and the wording of the note

The rough test is no longer shown to readers (December 2026); it is kept as a tool.
It used to set the wording of the note on a corner with a lower share. The rough test works
out how the corner's bike crashes would split between before and since with no change,
given its police agency's bike crashes across the city each year. It leaves out the
month of the change, the month after, and the 12 months before, because corners are
often fixed after a bad run.

Where a count as low as the corner's would happen less than 1 time in 20 with no change,
the note said "Lower share so far". Otherwise it said "Lower share so far, but too few
crashes to tell". The test does not move a corner on or off the list.

#### How to read the result

Read the result as a rough way to order the list, not a finding that a project worked.
The rule compares a corner with its own past, so a corner picked after a bad stretch
will tend to read lower with no change at all (regression to the mean). A few
years of crashes at one corner can rise or fall by chance. That is why readers are not
shown it: "Changed, still watching" lists what was changed and when, and says the corners
are not called fixed.

### The two city totals

Step 2 of "What we do" works out "expected" in two ways. The simple way comes from the
list check and follows the trend in the police department's bike crashes across the
city. The more detailed way is the per-corner test, which also uses similar corners and
each corner's own history. They are separate calculations, each over the cases it can
use, not one total compared with two expectations: a corner changed 30 months ago can
count in the first but not in the second. In the second, each change with an estimate
and at least 36 usable months since counts separately, so a corner can count twice if
both its changes qualify.

#### The list check's city total

The list check's city total (its "city line") takes every changed corner whose change is
at least 24 months old and for which the rough test gave a result. A measurable share is
not enough: the rough test leaves out more months than the share does, so it can have no
result for a corner whose share can be measured.

The city total adds up those corners' bike crashes since the change. It compares the sum
with the number the rough test expects with no change: the number if each corner's
crashes had risen and fallen with its police department's bike crashes across the city.

It also gives the range the ratio of the two would fall in with no change. That range
treats the corners as independent and is not calibrated, so a ratio outside it is a
reason to look, not a result. "Late filing" below has the current totals for Oakland and
San Francisco.

#### The per-corner test

The per-corner test is "Did one corner change?" in the [guide](guide.md). For each
changed corner, it estimates how many bike injury crashes the corner would most likely
have had since the change *if nothing had been done*, and compares that with the number
it had. Three steps:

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

#### The per-corner test's city figure

The per-corner test's city figure combines every change that has an estimate and at
least 36 months of records since it. The tool's function and its command line both use
these same changes. It counts changes, not corners: three corners in the San Francisco
list each have two changes that qualify. Hauer's pooled index is:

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

#### San Francisco's figure

For San Francisco's quick builds the figure is 1.08. It depends on how the corners were
picked, which we can't yet check. If they were picked after a bad stretch, the projects
look better than they were. If the model misreads busy bike streets, they look worse.
The 1.08 is not shown to be too high or too low.

### What the city report shows

Since December 2026 the city report, the city page, the corner pages and the crash map
show changed corners this way:

- a corner that stays on the list has a note saying what was changed and when, with its
  source, and "(paint only)" or "(the project ends here)" where that applies;
- "Changed, still watching" lists the corners off the list for now, with what was
  changed and when, and says they are not called fixed;
- a corner's crash timeline marks each change as a date, with nothing shaded or counted
  before and after it;
- "Changed recently" under a corner gives the changes and their dates.

No page gives crash counts before and since a change, rates, shares or words such as
"fewer so far" or "too soon to tell". The section "How past changes have gone" is gone,
and the written summary is not given those counts. `checks.past_changes` still writes
its counts and its year-by-year picture for checks: the changed corners' bike crashes
against the rest of the city, from four years before the first change through the fifth
year after it (years -4 to +4, nine in all), where at least 10 corners have records for
all nine, with the pooled comparison over years 0 to +3 and the same picture for car
crashes. "Year-by-year profile" below has the San Francisco figures.

### Police reporting gaps

Fewer reports does not mean fewer crashes. Where a police department's reports on record
fall sharply, the tools treat that city and those years differently, and this section
says how for each city.

A year in which a police agency's reporting was far out of line with its usual years is
called *flagged* here ("How a year is flagged" below). The tools leave flagged years out
of the list check (Los Altos is the exception) and of the report section. They also stop
counting before the latest months that look short of reports, which is a separate matter
that affects every city ("Late filing" below).

#### Palo Alto and Los Altos

**What happened.** Crashes on record from the two cities' police departments fell
sharply, around the time the departments came to share a records system (Tri-Cities).
From 2023, Los Altos reports appear under Palo Alto's agency code, and the project's
config reassigns them.

Mountain View, the neighbouring city, did not fall. Crashes on record there stayed
level: about 380–425 injury crashes a year citywide in 2022–2025, against about 315–410
in 2016–2019. That makes a fall in crashes across the area unlikely as the whole
explanation, though crashes on record are not traffic counts and the two cities' travel
can differ.

**How big.** These counts are each police department's own reports in the CCRS statewide
download, for crashes of every severity.

| Palo Alto police | Per year, 2016–2019 | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 so far |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Injury crashes | about 350 | 157 | 188 | 79 | 8 | 29 | 16 | 112 |
| Crashes without injury | about 360 | 164 | 175 | 82 | 7 | 30 | 5 | 132 |

Palo Alto's reports were already about half the usual number in 2020–2021. They fell
further in 2022 and nearly stopped in 2023–2025.

| Los Altos police (both agency codes) | Per year, 2016–2019 | 2023 | 2024 | 2025 | 2026 so far |
| --- | --- | --- | --- | --- | --- |
| Injury crashes | about 74 | 50 | 15 | 33 | 14 |
| Crashes without injury | about 86 | 37 | 8 | 17 | 25 |

Los Altos's fall came mainly from 2024.

The fall was not mainly in crashes without injury. In Palo Alto, injury crashes and
crashes without injury fell by about the same share. In Los Altos, crashes without
injury fell somewhat more, but injury crashes also fell, to about a fifth to a half of
usual. The project counts only injury crashes in any case, because TIMS has no crashes
without injury.

Three more measures of the size:

- Los Altos against its neighbour. Measured against Mountain View police's trend, Los
  Altos crashes on record ran about half short in 2024–2026. Bike crashes ran about half
  short in 2023, 2024 and 2026, but not in 2025.
- Palo Alto's bike crashes. In the project's own records they fell further than its
  injury crashes as a whole (table under "More detail" below).
- Palo Alto's reports appear to have resumed in mid-2026. Its injury crashes on record
  ran at about 24–33 a month from June 2026, against about 8 a month in the year before.

**Why it matters.** A corner changed around then could look safer partly or wholly
because fewer of its crashes were recorded.

**So we adjust**, by:

- Giving a count over flagged years as "at least N", in both cities.
- Judging by share, as in every city ("The measure" above), so a gap in reporting that
  is even across the agency does not read as a fall at the corner. The share counts
  only the crashes that agency reported at the corner. Only the next two points, on
  which years are kept, are particular to these two cities.
- Keeping the flagged years in Los Altos. The reports that remain there look even by
  area, hour and season, so the share is a reasonable approximation, though not a proven
  one ("More detail" below).
- Leaving the flagged years out in Palo Alto, as in every other city. So few Palo Alto
  bike reports remain for 2023–2025 that the share means little. A corner whose main
  police agency recorded no bike crash in the city before the change, or none since,
  can't be judged. 3 Palo Alto
  corners are in that position.
- Not judging a corner whose change is at least 24 months old but has under 12 usable
  months since. This applies in every city. The corner stays on the list with a note.

**More detail.**

- The evenness check in Los Altos. Reports that look even by area, hour and season do
  not show that every corner lost the same share of its reports: two corners in one area
  can lose different shares while the area's total stays in step. The check only rules
  out the largest unevenness.
- Not just late filing. A fresh state download on 2026-12-17 matched the November copy
  for 2016–2025, and the county transport agency's data shows the same gap. That points
  away from reports merely still in transit, but does not show where the loss happens or
  rule out much later filing.
- The agency codes. The Los Altos counts above add both codes.

The last piece of detail is Palo Alto's ratios in the project's own records (TIMS and
CCRS merged). Each ratio is the city's yearly count divided by its own 2016–2019
average, divided by the same figure for all cities in our records together. 1.0 means
the city moved with everyone else. The ratios count every injury crash in the city,
including those other agencies such as the Highway Patrol filed, and allow for the trend
in every city. The counts above are Palo Alto police's own reports. So the two do not
match: in 2023 the police's own injury reports were about 2% of usual, and the ratio was
0.21.

| Palo Alto ratio | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 |
| --- | --- | --- | --- | --- | --- | --- |
| Injury crashes | 0.63 | 0.70 | 0.46 | 0.21 | 0.37 | 0.24 |
| Bike crashes | not given | not given | 0.25 | 0.07 | 0.19 | 0.07 |

#### Other cities

Palo Alto and Los Altos matter most, and are already cautioned. Of the cities below only
Cupertino has a change list, so no other changed-corner result depends on them. Their
gaps matter for the rankings instead: even a gap that takes the same share from every
corner can reorder corners whose crashes fall in different years. We should adjust but
don't yet: in Hayward, Alameda, Santa Clara and Santa Rosa the rankings count the short
months and years, and how far they move has not been checked. In Hayward, Alameda and
Santa Clara the gap affects the latest year or two. Yearly charts read the gap as a fall
in crashes, and those cities' pages warn of it.

**Every city: late filing.** Police file reports late, so the latest months of every
download hold too few. The checks on changed corners leave those months out, and the
rankings do not yet ("Late filing" below).

**Hayward.** A lasting fall from mid-2025. Injury crashes ran at about 66–96 a quarter,
against about 135–180 before. Bike crashes ran at 1–3 a quarter, against 3–17. The fall
was not even: across 16 areas the largest change in share was 9.1 points, so a share
measure would not be safe there.

**Alameda.** The police department's reports nearly stop from the second half of 2025.
Injury crashes ran at 7–22 a quarter, against about 40–66, and no bike crash is on
record after September 2025. The download has crashes into October 2026. Where the
reports are held up is not known.

**Santa Clara.** The police department's reports nearly stop from about April 2026. The
last three quarters hold 10, 13 and 5 injury crashes, against about 80–107, and 2026
holds 1 bike crash.

**Santa Rosa.** A real gap in 2021–2023, now past. Injury crashes and bike crashes were
both back near normal by 2025–2026 (table below). The city page's check flags the
department's step (about 679 injury crashes a year before, 384 after). The reports that
remained were spread across the city much as before: comparing 2016–2019 with 2021–2023
across 16 areas, the largest change in any area's share was 2.8 percentage points. That
rules out the largest unevenness, not differences between corners. If Santa Rosa had a
change list, the flagged years would be left out of the before and after.

**San Mateo.** No bike crash is on record for 2015–2016, and injury crashes ran at about
half in those two years (table below). That looks like records starting later rather
than a department filing less. 2021–2022 show a mild dip. The missing early years can
still reorder corners whose crashes fall in different years, and that has not been
checked. We should adjust but don't yet: a per-year figure should start in 2017.

**Cupertino.** Injury crashes fell below the trend from 2019, when the county sheriff's
reports there stepped down (about 137 a year to 71). Bike crash reports held up (table
below), so no years are left out there.

The ratios behind these entries, defined as for the Palo Alto table above:

| City and year | Injury crashes | Bike crashes |
| --- | --- | --- |
| San Mateo, 2015 | 0.53 | none on record |
| San Mateo, 2016 | 0.45 | none on record |
| San Mateo, 2021 | 0.83 | 0.83 |
| San Mateo, 2022 | 0.75 | 0.62 |
| Santa Rosa, 2021 | 0.48 | 0.24 |
| Santa Rosa, 2022 | 0.58 | 0.45 |
| Santa Rosa, 2023 | 0.72 | 0.51 |
| Santa Rosa, 2025 | 0.75 | 0.93 |
| Santa Rosa, 2026 | 0.84 | 0.85 |
| Cupertino, from 2019 | about 0.7 | 0.76–1.08 in most years, 0.56 in 2021 |

Filling these gaps needs records requests to the police departments: Palo Alto, Los
Altos, Hayward and Alameda.

#### How a year is flagged

The reporting check compares each police agency's yearly injury crashes and bike injury
crashes with its own usual year, against the other agencies. A flag prompts a question
to the department. It is not proof.

- The flags the tools use come from one table, the same one the city page's caution
  reads. A city's own police are judged against the neighbouring cities' police. A year
  is flagged short when its reports are under 60% of what the neighbours' trend
  predicts, and a count that low would come by chance at most 1 time in 100. A year
  next to a short one is flagged partly short when its reports are under 85% of that
  prediction, a count that low would come by chance at most 1 time in 100, and the
  Highway Patrol's reports in the city did not fall alike. The years 2015–2019 set each
  police's usual level and are never flagged.
- The Highway Patrol and the county sheriff are judged the same way, department by
  department, with short years only. A city that contracts with the sheriff for policing
  is judged on the sheriff's reports in the city.
- The older agency reporting table, which also marks rises and possible falls, is kept
  as a diagnostic. The tools no longer read it.
- San Francisco has no flagged agency-year.
- City pages warn where a department the city relies on files far fewer reports for a
  lasting stretch.

### Late filing

Police file reports late, so the last months of each download hold too few. This applies
to every city. The checks on changed corners now stop counting before those months. The
rankings do not yet.

In the December 2026 downloads:

- Oakland's injury crashes on record ran at about 70% of their usual level from April
  2026 and about half from July. Bike crashes ran at about a third.
- Cupertino's records thinned from July 2026, and Fairfield's from September.

#### The rule

The tools set aside the latest months that look short of reports. The latest month is
always left out. Walking back from the month before it, a month is also set aside while
it holds under 80% of the median month in the year before the latest 12. At most 12
months are set aside this way. Where a usual month has under 10 injury crashes, the rule
is not applied, and only the latest month is left out.

This is an estimate, not a test of completeness: a month at 85% of usual is kept though
it may still be missing reports, and a real fall in crashes below 80% would be set aside
with the late months.

Where the rule is used:

- The list check, the past-changes counts and the per-corner test count crashes only to
  that month.
- The list check's "too soon" age is measured to it.

#### The effect

These counts were made when the list check still judged corners by bike crashes a year.

- Oakland: these results come from the download the list check was run on, which counts
  through March 2026. In a newer download the rule keeps months through June 2026, which
  has not been run. With March as the cut, 47 corners moved to "too soon", and 1 whose
  rate had read lower no longer did, so it went back on the ranked list. The city line
  went from 282 crashes since the changes against 266.7 expected, to 271 against 252.5.
- San Francisco lost 1 month. 3 corners whose rate had read lower no longer did. The
  city line did not change (430 since, 442.3 expected).
- Berkeley lost 1 month, with no change.
- The per-corner test's city figures for San Francisco, 1.08 (0.96 to 1.20), and
  Oakland, 1.25, did not change. Berkeley's went from 1.56 to 1.58.

#### The rankings are not yet adjusted

The risk ranking and the "more crashes than similar" ranking count every month to the
end of the records, thin ones included. Their "`records to <month>`" label gives the
last crash date, not the last month the tools count. The thin months are a few out of
about 140, but they can still reorder corners, and how much has not been checked.

### What the checks found

We ran the per-corner test's city figure in several other ways, followed the changed
corners year by year, and looked for changes in traffic and reporting that could explain
the result. None of this shows the 1.08 to be too high or too low.

All figures are for the San Francisco quick-build list: 186 confirmed changes at 161
corners, 164 of them with 36 months or more since. Records run through October 2026.

#### Sensitivity of the city figure

A one-off script ran the per-corner test's city figure once for each variant. Every row
pools the same 164 changes unless the table says otherwise.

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

#### Year-by-year profile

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
  the after figure is about 0.90 of the before. We know neither the dates of the
  decisions nor the rules for choosing corners.
- The car-only line moves little, with a small rise from year −1 to year +2. A steady
  line would not prove steady traffic or reporting: changes in volume and in risk can
  offset each other.
- Year +4 is a fifth bin after the change, outside the pooled after figure. Most of it
  falls in 2024–2025.
- The severity split is too small to read year by year: killed or seriously injured
  comes to 2 to 11 crashes a year. Minor injuries follow the total.

This profile is a description, not a test. It shows the pattern a matched comparison
would have to explain.

#### Checks of the San Francisco drop

In December 2026 we ran five checks on the profile, as counts only. Each ratio is the
share after divided by the share before. A ratio below 1 means a smaller share of the
city's bike crashes.

- **Longer before.** With six or eight years before in place of four, the ratio is 0.80
  in place of 0.77. A bad stretch just before the changes explains little of the drop.
- **Later years.** The records reach year +7 at most: no listed change is old enough
  for year +8. Each later year is held by fewer corners: +4 by 159 of the 161 listed
  corners, +5 by 123, +6 by 53 and +7 by 15, with 170 crashes in all. Pooled, those
  years against years −4 to −1 for the same list give 1.01: the share comes back. Year +4
  alone, the chart's last year, is still about a tenth below. The
  rough check is a different measure. It sets the crashes since each change against
  those expected from the corner's own history and the city's trend. It leaves out the
  change's month and the next, and the 12 months just before. It gave 0.97 (430
  crashes since against 442 expected). Its period since runs through October 2026, so it
  takes in the later years, which is part of why it shows no clear change.
- **Look-alike corners.** These are corners with no listed change in the same part of
  the city (inside the downtown box below, or outside it) with the same bike crashes in years −4 and −3, up to five for each changed
  corner. From years −2 and −1 to years 0 to +3, they fell to 0.82 of their figure. The
  changed corners fell to 0.77.
- **Downtown.** 109 of the 161 corners lie in a box over the Financial District, SoMa,
  the Tenderloin and Market Street. Those 109 carry the whole drop (0.71, 319 crashes
  before against 180 after). The other 52 rose, from 21 crashes to 31.
- **Timing and kind.**
  - Corners first changed before 2020 gave 0.75, and those changed from 2020 on gave
    0.79.
  - We sorted the 30 projects from SFMTA's quick-build updates and project pages:
    - 19 substantial: concrete or K-rail separation, bike signals, fewer traffic lanes,
      turn bans, Market Street's car ban, boarding islands.
    - 8 light: posts or parking protection.
    - 3 paint or markings only.
  - The 86 corners of substantial projects gave 0.75 against 0.88 for their look-alikes.
    In years +4 to +7 they gave 1.10, and the rough check gave 0.98.
  - The 32 light corners gave 0.67 against 0.60 for their look-alikes.

The same checks in Oakland show the changed corners' share rising rather than falling:
1.44 for the 376 corners with all nine years, from 70 crashes to 71. Berkeley has no
changed corner with all nine years. Neither city's report shows the profile: the
past-changes counts (`checks.past_changes`) have not been run for either.

So the report no longer draws the chart or its pooled figure in any city. San Francisco
was the only city where it showed, and there it read as a benefit the counts cannot
show. Soon after, the counts before and since each change came off every page as well
("What the city report shows"). `checks.past_changes` still writes the profile for
checks like these.

#### Traffic and exposure

- Changes in traffic across the whole city are allowed for: the trend carries them.
  Leaving out 2020–21 barely moves the figure (sensitivity table).
- Changes near the changed corners alone are not allowed for.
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

#### Reporting changes

These are the ways a change in how crashes are recorded could look like a change in
crashes at San Francisco's changed corners.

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
  tested whether the months before it were complete. The tools now also set aside
  earlier months that look short of reports ("Late filing" above). That takes one more
  month from San Francisco and leaves the 1.08 unchanged.

### What we tried and set aside

The first version of this work put a label on each changed corner and corrected the city
figure. Two independent reviews led us to drop both. The per-corner test remains as an
analysis tool, so its method is kept here as background.

#### Labels on single corners

The test's labels on single corners can't be defended in a report. Their error rate is
not known, and readers would take "more than expected" as "the project failed". The
reports do not show them. They stay in the tool for screening.

The next five sections are how the test reaches an expected count and a label.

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

The street model is fitted to every intersection's bike crashes in the before period:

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

The list check has its own thresholds, set out under "The list check" above.

#### Placebo in place

A placebo run pretends a change happened in a given month at the 50 corners with the
most bike crashes before it.

- In San Francisco the pooled index was 0.99 (pretend changes in 2019) and 0.95 (2021).
- In the Los Altos area it was 1.25 and 1.20, with ranges that include 1. Read these two
  with caution: Los Altos and Palo Alto show low bike-crash counts since 2023, years
  that follow both pretend dates.
- The placebo run does not check the change list, so a pretend corner can be one that
  really changed. Neither result is a sample known to be unchanged, so neither measures
  how often the labels are wrong.

#### The check before the change, and why it was withdrawn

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

#### The two reviews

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
| "The expected count, the range and the label"; also 164 tests at once | Labels are not shown in any report. They stay in the tool for screening. The list check is a separate step that orders the ranked list. |
| "The check before the change, and why it was withdrawn" | Correction and conclusion withdrawn. |
| "Leave-self-out" overstated | Corrected (Step 1). |
| Constant EB weight (Step 2) | Testing spread power 2 or a fitted power, chosen by calibration at corners like these, is on the list. |
| City figure pooled different rows in the code and the table | Fixed: the tool now pools only changes with 36 months or more since, with a test. |
| "The per-corner test's city figure": the interval assumes independence | A corridor bootstrap that refits the model is one candidate, to be validated; no interval method is established yet. |
| "Sensitivity of the city figure": how comparison groups were chosen | Stated beside the table. |
| "Reporting changes" | Stated there. |
| Before period from 2015 assumes a stable share for years | The profile shows the share moving. The report section caps each corner's before period at 48 months. A cap for this tool, about five years, is on the list. |
| Matched comparison is the better design (both); the stacked form is the second reviewer's suggestion | Proposed as the next step (below). |

### The next step: a matched comparison, year by year

A matched comparison sets each changed corner beside a few unchanged corners that had a
similar record, and follows both year by year. Both reviewers recommended it. Our
proposal, to be reviewed before it is built:

1. One stack per change: the changed corner and a few unchanged corners.
   - Controls come from corners at least 150 m from any listed change, on other streets,
     with no listed work in the window.
   - They are matched on bike crashes in the earliest years available (about −4 to −3),
     on car-only crashes and on the street model's prediction.
   - Years −2 and −1 are kept out of the matching, so the check in step 3 is not just
     the matching played back.
   - A control used in several stacks is counted once in the error.
2. Counts per corner and year, from −4 to +4. Records from January 2015 to October 2026
   give 142 months, so not every change has every year. The number of corners in each
   year is shown.
   - A Poisson model is fitted with a fixed effect for each corner in each stack and one
     for each stack-year.
   - The corner effects absorb a misfit of the street model only where it is constant
     over time.
   - Errors are clustered by project corridor.
3. A check that changed and matched corners moved together in years −2 and −1. If they
   did not, the section says the figure can't be given. Passing does not prove they
   would have moved together afterward.
4. The figure: the average of the after years, with its range and the year-by-year
   picture.

Until that exists and has been reviewed, the report section describes and does not
judge, and the list check only orders the list.

### Limits that remain

These limits apply to everything above.

- No rider counts at corners. A new protected lane draws riders, and more riders can
  mean more crashes even when each trip is safer. The counts are crashes, not risk per
  trip.
- Projects missing from the list, or done in stages, blur the periods.
- Cities pick corners for reasons nothing here measures. A matched comparison reduces
  this but cannot remove it.
- Late filing: the rule for which months to count is a rule of thumb. A month just over
  its 80% line can still be short of reports. Where a usual month has under 10 injury
  crashes the rule is not applied, so thin months at the end stay in the counts.
- A council reader will take any figure as a verdict. The wording must say what was
  measured and what was not. That is why "Changed, still watching" calls no corner
  fixed.

### Commands and files

For those who want to run the checks or read the code.

- The list check: `python -m bike_safety_ca.checks.rough_change`.
  - By default a corner is judged by its share of its main police agency's bike crashes
    (`judge_by_share`, on in every city). `--by-rate` judges by bike crashes a year
    instead, for comparison.
  - `--keep-flagged` keeps the flagged years (Los Altos).
- The per-corner test: `python -m bike_safety_ca.checks.corner_change`. In code its
  function is `corner_change.run`, which pools the same changes as the command line.
  - `--placebo YYYY-MM` runs the placebo in place (the `placebo` function).
- The reporting check: `python -m bike_safety_ca.checks.reporting`. The module's
  docstring gives the full rule for a flag.
- `city_drops`: the lasting falls in a department's reports that city pages warn of.
- `complete_through`: the last month counted under the late-filing rule.
- `holdout.placed` and `network/junctions.py`: the rules that place a crash at an
  intersection.
- `config/streets/changes.yaml`: the confirmed changes.
  `config/streets/sf_quick_builds.yaml`: the San Francisco quick-build list, in the same
  form.
- `crash_history.fit_street_model`: the street model fitted in step 1 of the per-corner
  test.
