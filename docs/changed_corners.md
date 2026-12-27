# Corners the city has changed

Crash data: TIMS (SafeTREC, UC Berkeley) and CCRS (California Highway Patrol).

This page explains how the site treats an intersection that a city has rebuilt. What
crash records can show about whether a change worked is covered in [How we judge
whether a street change worked](change_evaluation_method.md).

## Overview

The site lists intersections that have had more bike crashes than similar
intersections. Cities have since rebuilt some of them, for example with a protected
bike lane, a new signal or a turn ban. What a reader sees depends on the change.

- **Paint only, or a project that only ends at the corner.** The corner keeps its place
  on the list, with a note saying what was done and when.
- **Any other change, for four years after it.** The corner leaves the list. If it
  would have been one of the city report's numbered places, the report names it in a
  section called "Changed, still watching", which says what was built and when.
  If its bike crashes since the change would put it on the list by themselves, it is
  marked "Still seeing crashes". If a bike crash since the change killed or seriously
  injured someone, a line gives the year, such as "A serious crash was recorded here in
  2025."
- **After four years.** The corner's crashes since the change alone are put through
  the same test as every other corner. If they stand out, it goes back on the list, in
  the place its whole record gives it, with a dated note. If not, it stays off the
  list.

A rebuilt corner should not stay on the list for years because of crashes from before
the work. It also can't be ranked right away on its crashes since the change, because it takes
years of crashes for any corner to stand out, and nearly every changed corner would
drop off.
Four years of watching gives the record since the change time to build up.

The site does not say whether a change worked, and no page gives a changed corner's
crash counts before and since. A single corner has too few crashes in a few years to
judge by, because they rise and fall by chance. Cities also often rebuild a corner just
after a bad run of crashes, and a bad run tends to be followed by fewer crashes even
when nothing is done. Riding and police reporting also change across a whole city.
Our checks of all of a city's changed corners together have so far
shown no clear effect either way. Each corner's crash timeline is still shown, with
each change marked by its date.

## Details

### Which list the rule applies to

The rule applies to one list, "More crashes than similar intersections". That list is
the numbered places in the city report and the stand-out corners on the city page and
the crash map. The "Risky intersections" list, which ranks corners by the model's
prediction, is not affected. A watched corner with two bike crashes or fewer, which
the report would list after the others, is taken off the list like any other and
named under "Changed, still watching" with "too few to be sure", as the city page
names it (since 2026-12-20; before then it stayed among the report's places to watch).
A corner that has left the list after its four years is not listed either.

Eight cities have lists of changes so far: San Francisco, Oakland, Berkeley, Cupertino,
Palo Alto, Los Altos, Mountain View and Menlo Park (one corner).

### What readers see

- **City report.** "Changed, still watching" lists each watched corner with what was
  built and when, its source, and any mark or serious-crash line. It names only corners
  that would otherwise have been among the report's numbered places.
- **City page.** Its list of stand-out corners leaves watched corners out. A section
  called "Changed, still watching" names each one the crash map rings, with what was
  built and when, any mark and any serious-crash line, and links its page where it
  has one. On its risky list a watched corner keeps its rank, with a dated note.
- **Crash map.** A watched corner has a dashed gray ring and no number, and the corners
  below it move up. A watched corner can have a ring on the map without a line in the
  report, when it would not have made the report's numbered places. A corner back on the list has a tick beside its ring, and its pop-up
  says what was changed and when. A corner that has left the list has no mark.
- **Corner pages.** The same words, and the crash timeline. A watched corner's note
  reads "Changed, still watching: &lt;what was built, and when&gt;.", with nothing on which
  list it is off, since it keeps its risky rank.

### What counts as a change

The changes come from lists in `config/streets/`, one per city or source.
`change_files.yaml` there says which lists each city uses.

- **San Francisco.** SFMTA's quick-build updates and project pages. Each change is dated
  to the month a source gives for the end of the work. Three projects are marked paint
  only: Brannan Street, California Street and Mission Street/Geneva Avenue. Projects
  finished since July 2022 are in a second list, `san_francisco_changes.yaml`, where
  Guerrero Street, Larkin Street, Franklin Street and Lincoln Way are paint only. The
  list check reads both files, which `change_files.yaml` names; each change is in one of
  them. Two rebuilds after the 2019 quick-builds are in it: 6th Street from Market Street
  to Howard Street (August 2025) and Taylor Street from Turk Street to Ellis Street. SFMTA
  dates Taylor Street only to 2024, so it is entered as December, the latest month it can
  be, and its corner is watched a few months longer than it might need.
- **Oakland.** The City of Oakland's "Oakland Bikeway Projects" open dataset, dated to
  the month each project was done. Many of these projects were striped as part of
  repaving, and most are paint.
- **Berkeley, Cupertino and Palo Alto.** City project pages. Each date is kept with its
  source and the words that give it. Projects whose dates could not be confirmed are
  kept apart, with the reason.
- **Los Altos.** Known street redesigns from public sources.
- **El Camino Real.** Caltrans's repaving, with bike lanes and new crosswalks, was
  finished by October 2025. It is listed for all four cities it runs through: Mountain
  View, Los Altos, Palo Alto and Menlo Park. Mountain View's list also has the
  California Street pilot.

The walking map uses the same lists and the same rule, with pedestrian crashes. Which
changes count there is answered for each in `walking_answers.yaml`: see "Changed corners"
in [The walking model](walking_model.md). An entry added to a list needs an answer there.

In Oakland, Berkeley, Cupertino and Palo Alto, each project is matched to the
intersections along it: those on the project's street within 20 m of the line of the
project. In San Francisco the sources give each project's ends, and the main cross
streets between them were listed from the street grid. Projects finished in the same
month at one intersection count as one change. A project dated only to the year cannot
say when the record since the change starts, so a corner with one is left out of the
change list, along with any other work dated there.

Which changes count:

- Only a change a source confirms as built. A change a source gives only as planned
  does not count, and the corner is ranked as usual.
- A list can mark a confirmed change as paint only, or as a project that only ends at
  the corner. Such a change gives the corner a dated note and never takes it off the
  list.
- Any other confirmed change is physical, and starts the four years. A corner changed
  by only part of a project, or along only one of its streets, counts as changed.
- Where a corner has several changes, the latest physical one starts the four years. A
  paint-only or ends-here change does not restart them.

Each entry in a list gives the location of its corner. The change belongs to the
nearest intersection within 30 m of that point, and an entry with no intersection that
near is not used. The ranking numbers intersections its own way, so the corner's
ranking figures are also found by location, at the nearest ranked intersection within
30 m. The report and the map match a listed corner to its change in the same way.

### How the decision is made

A corner is listed when it has at least 2 bike crashes and a chance of at least 9 in 10
that its own long-run rate of bike crashes is higher than at similar intersections.
Here "similar intersections" stands for the number of bike crashes the ranking's model
expects at the corner from its streets and its car crashes, before its own bike crashes
are counted.

A changed corner is judged by the same test, applied to its record since the change.

- **Crashes counted.** The corner's bike crashes from the second month after the month
  of the change to the last month the records are complete. The month of the change and
  the month after are left out, since the work may not be finished in the month listed.
- **Expected crashes.** The ranking gives the number of bike crashes expected at the
  corner over the whole record. That number is multiplied by a share: the corner's
  police department's bike crashes at intersections across the city in the months
  counted, over the same in all the months of the record that can be used. The
  department's crashes are taken a year at a time and spread evenly over that year's
  months, so six usable months of a year with 12 crashes count as 6, whenever in the
  year the crashes happened. A citywide rise or fall in riding or in reporting then
  raises or lowers the expected number along with the count.
- **The bar.** The ranking does not take a corner's count at face value. It pulls each
  corner's estimate part of the way toward what similar intersections see. The record
  since a change gets the same pull the ranking would give any corner expected to have
  that many crashes. The test then asks for a chance of 9 in 10 that the corner's rate
  is higher than similar intersections'. A small count can be luck, so the fewer crashes
  expected, the more times that number a corner needs to reach that chance (see the
  example below), and it always needs at least 2.

"Still seeing crashes" marks a watched corner whenever its record since the change
passes the test. The test is run again each time the records are updated, so the mark
can come and go. It does not put the corner back on the list, and no count is shown. In
the first months after a change the record is too short for most corners to pass, so
the lack of a mark early on says little.

The serious-crash line, "A serious crash was recorded here in &lt;year&gt;.", appears on
a watched corner when a bike crash after the month of the change killed or seriously
injured someone. Every month on record counts for this line, including years of short
police reporting and the latest months, because the line only reports that a crash
happened and makes no comparison. It does not change the corner's place.

The four years run from the month of the change to the last month the records are
complete. At their end, three things can happen.

- If the record since the change passes the test, the corner is back on the list, in
  the place its full record gives it, with a note saying what was changed and when.
- If it does not pass, the corner leaves the list. It gets no mark on the map and no
  line in the report.
- If there is no usable month since the change, or the ranking has no figures for the
  corner, it stays in "Changed, still watching" until there are.

An example: San Francisco closed Market Street to private cars in January 2020. Market
Street at Grant Avenue was on the list. Over 2015 to 2026 it had 10 bike crashes, where
similar intersections would have about 3.1. Since the change it has had 2 bike crashes,
where about 1.6 were expected over the same months. With that few expected, the test
needed 5 crashes to pass, so the corner is off the list. Market Street at 7th Street,
changed at the same time, has had 12 bike crashes since, where about 5.0 were expected.
It needed 11, so it is back on the list with a note.

### Short police reporting and late months

In some cities the number of police reports on record fell sharply for a few years.
Palo Alto's police filed about 350 injury crash reports a year in 2016 to 2019 and 8 in
2023. Los Altos's reports fell mainly from 2024. A corner changed in those years would
show few crashes since the change because few were recorded, and would leave the list
because of a gap in the records. The tools mark a police department's year as short
when its reports fall far below what the neighboring cities' trend predicts (see "How a
year is flagged" in the [method page](change_evaluation_method.md)). Those years are
left out of both the crashes counted and the expected number, as is any month in a year
in which the department recorded no bike crash at all. Los Altos is the exception. The
reports that did arrive there look evenly spread by area, hour and season, so its short
years are kept, and the expected number falls with the department's own reports.

Police also file reports late, so the latest months of each download are short. In the
December 2026 downloads, Oakland's injury crashes on record ran at about 70% of their
usual level from April 2026 and about half from July, and Cupertino's thinned from July.
The tools always leave out the latest month. Walking back from the month before it,
they also leave out each month with fewer injury crashes than 80% of the median month
in the 12 months before those 12, up to 12 more months. Where a typical month has fewer
than 10 injury crashes, only the latest month is left out. The count since a change and
the four years both end at the last month kept.

### Why four years

We tested ways of setting the watch on corners with no listed change within 30 m, in
22 cities' records from 2015 to 2025. For each corner and starting year we pretended a
change had been made and applied the list's test to the window that followed. We then
compared the result with the corner's other years: those outside a six-year span from
the starting year, the same for every window length, so that longer windows were not
judged against fewer years. 20 of the cities had enough years for this. A corner the
window put back on the list was called ordinary if in those other years it had no more
bike crashes than similar intersections would expect. Each city's counts were averaged
over the starting years, then added up across cities.

We tried windows of 3, 4 and 6 years, a watch that runs until similar intersections
would expect a set number of crashes (with a limit of 6 years), and a length set by each
city's bike crash count (3 years in the busiest cities, longer elsewhere).

Busy corners, where similar intersections see at least one bike crash every four years,
are 416 of the roughly 46,000 unchanged corners. Of every 20 busy corners a four-year
window put back on the list, about 3 were ordinary in their other years. For each of
the other windows it was 4 or 5.

Quiet corners are judged poorly at every length. About half of those a window put back
were ordinary in their other years. In most cities the typical quiet corner on today's
lists is expected to have 0.01 to 0.05 bike crashes a year, one every 20 to 100 years. A
watch that waits for one expected crash would last about 30 years at 0.03 a year, so
nearly every quiet corner runs to the limit. Six years put 70% more quiet corners back
on the list than three did, about half of them still ordinary. Longer windows also tilt
the list toward quiet corners. Busy corners made up 8% of the corners put back under a
3- or 4-year window, and 5% under the watch that waits for one expected crash.

So the watch is four years, for every corner.

### The effect in December 2026

These counts were made before San Francisco's second list, El Camino Real, Mountain View
and Menlo Park were added. Across the six cities listed then, 18 changed corners that stood out on crashes over the whole
record were off the lists (14 in San Francisco, 2 in Berkeley and 2 in Oakland), 10 were
back on (8 in San Francisco, 1 in Berkeley and 1 in Cupertino), and 9 were watched (3 in
Berkeley, 3 in Oakland, 2 in Palo Alto and 1 in Los Altos). Compared with the rule this
one replaced, 3 corners that were on the list are now watched. Until these changes,
San Francisco's report applied neither rule: its changed corners kept their places. One watched corner
is marked "Still seeing crashes", Casita Way at Jardin Drive in Los Altos. These counts
leave out corners with a paint-only or ends-here change, since the rule leaves them on
the list.

### Known limits

- About half of the quiet corners the test puts back on the list may be ordinary, and
  no length of watch we tried did better.
- The check that chose four years judged each window against the corner's years
  outside a six-year span. When it was run again with an eight-year span, in the 17
  cities with enough years, four years did no better for busy corners than six or eight
  years, or than a watch for a set number of expected crashes with a limit of 8 years.
  About a third of the busy corners put back were ordinary under every rule.
- The expected number since a change assumes the corner's crashes would have risen and
  fallen with its police department's crashes across the city. It does not allow for a
  change in riding or reporting near the corner alone.
- There are no counts of riders at corners. A new protected lane can draw riders, and
  more riders can mean more crashes even if each trip is safer.
- The ranking itself still counts the latest months, which are short, and in some
  cities the years of short reporting. Both can move a corner's expected number.
- A rebuilt corner whose change is missing from the change lists, or dated only to the
  year, is ranked as if nothing had changed.

### What we tried and set aside

**Counts before and since on each corner's page.** Until December 2026 the pages gave a
changed corner's bike crashes before and since its change, or the number a year. One
corner has too few crashes for those counts to mean much, and a reader would take them
as a verdict.

**Comparing the corner's share before and since.** Under the rule this one replaced, a
corner changed less than two years before was watched. After that, the rule divided the
corner's bike crashes by its police department's bike crashes across the city, once for
the years before the change and once for the time since. It took the corner off the
list when the share since was more than 10% lower than the share before. A corner with
less than a year of usable records since the change stayed on the list. A corner that
reached the list on a bad run of crashes tends to have fewer afterward by chance, so it
passed that comparison whether or not the change did anything.

**Labels on single corners.** No page uses words such as "fewer so far" or "too soon to
tell", or the per-corner test's labels, such as "fewer than expected since the change".
Their error rate is not known, and readers would take "more than expected" to mean the
project failed.

**The San Francisco chart.** The report once drew a chart of the corners changed by San
Francisco's quick-build projects. For each year it divided their bike crashes by those
at the city's intersections with no listed change, and showed the result per 1,000. In
the four years after the changes that figure was about a fifth lower than in the four
years before (309 bike crashes before and 186 after, at the 144 of the 161 changed
corners with all nine years on record), which read as a benefit of the projects. Checks in December 2026 pointed
mostly to other causes.

- **Timing.** Most of the changes were made from 2019 to 2021, so the four years after
  fell mostly in the pandemic years.
- **Place.** Counting all 161 changed corners, bike crashes went from 340 in the four
  years before to 211 in the four years after. 109 of the corners are downtown (the
  Financial District, SoMa, the Tenderloin and Market Street), and they account for the
  whole drop, from 319 to 180. The other 52 went from 21 to 31.
- **Similar corners.** Corners with no listed change, in the same part of the city and
  with as many bike crashes in the third and fourth years before, fell almost as much.
  From the two years before the changes to the four years after, their figure fell to
  82% of its earlier level, against 77% for the changed corners.
- **Later years.** Pooled over the fifth to eighth years after the changes, the
  changed corners' figure was back where it had been before. The records thin out over
  those years: 159 of the 161 corners reach the fifth year and 123 the sixth, but only
  53 reach the seventh and 15 the eighth. For the chart's 144 corners, the fifth year
  alone was still about a tenth below the years before.
- **Substantial against light work.** From the two years before the changes to the
  four years after, the 86 corners of substantial projects (concrete or K-rail
  separation, bike signals, fewer traffic lanes, turn bans, boarding islands, Market
  Street's car ban) fell to 76% of their earlier figure, against 88% for their similar
  corners. Pooled over the fifth to eighth years after, as far as each corner's records
  reach, they were 10% above their figure in the four years before. Over the same two
  years before and four after, the 32 corners of light projects (posts or parking
  protection) fell to 64%, and their similar corners fell further, to 60%.

The report no longer draws the chart in any city. The figures are in "Checks of the San
Francisco drop" on the [method page](change_evaluation_method.md).

### Code

- `python -m bike_safety_ca.checks.rough_change` decides each corner's state
  (`watching`, `noted` or `cleared`) and writes `rough_change.json` in the city's output
  folder. `--watch-years` (default 4) sets the watch, and `--keep-flagged` keeps the
  short years (Los Altos). It reads the city's lists from
  `config/streets/change_files.yaml` and records them in `rough_change.json`; the site
  build stops when a city's folder was made from other lists. `--walking` does the same
  for the walking map, in `rough_change_walking.json`. It needs the city's ranking
  (`ranking/intersection_ranking.csv` in the same folder) and stops with an error
  without it.
- `report/changed.py` turns that file into the map's marks and notes.
  `actions/facts.py` drops the corners that have left the list and gathers the watched
  ones for the report.
- `checks/past_changes.py` reads the change lists and matches them to intersections;
  it no longer counts crashes or writes a file.
