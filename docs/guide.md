# Guide

How to run each part of bike-safety-ca, from the demo city to your own crash
records. The [README](../README.md) says what the parts are for.

## Try it without any data

```bash
uv sync
make walkthrough
```

This opens `notebooks/walkthrough.py`, a [marimo](https://marimo.io) notebook
that runs every step in order on a demo city: the area and its intersections,
the crash tables, the reporting check, the hold-out test, the ranking and the
movement map. Each step calls the same code as the command line.

The demo city has **real streets and made-up crashes**. The streets are
Claremont, California, from OpenStreetMap; the city was picked only because it
is small and far from the case study. `python -m bike_safety_ca.demo` invents
every crash and party from round-number settings, fitted to no police records,
and marks every case number `SYN-`. Charts and the map made from it are
labelled as synthetic. Because the demo knows each intersection's true crash
rate, the notebook can score the ranking against the truth. It also plants
three changes in police reporting for the reporting check to find.

To use the notebook on your own city, build your tables with the commands
below and put your config file's path in the box at the top.

`make demo` is a quicker check with no map at all: it builds a made-up grid
city, fits each ranking on its early years and scores it on the later ones. A
rank score of 0.5 is a coin toss; 1.0 is perfect.

## Use it on your own counts

```python
from crash_corners.crash_history import rank_intersections

ranked = rank_intersections(bike, car, streets)
ranked["score"]  # rank intersections by this
ranked["method"]  # "street-length model" or "hand-built blend"
```

`bike` and `car` are pandas Series of crash counts indexed by intersection.
`streets` maps each intersection to the names of the streets that meet there.
For a city whose tables you have built, `python -m bike_safety_ca.model`
makes these inputs and writes the ranking (see "The intersection ranking").
All 22 cities on the site have a walking map. A city whose settings have
`walking: true` gets one, and it is ranked by its pedestrian crashes too if at
least 100 of them were at intersections: see
[the walking model](walking_model.md).

With fewer than 100 bike crashes in all there is too little to fit the model, so
the ranking falls back to a hand-built blend of the same inputs that needs no
fitting. The model's score is an expected number of crashes; the blend's only
puts intersections in order.

To rank where children are hit, pass child crashes as `bike` only if the area
has about 100 or more of them. With fewer, use the all-cyclist ranking and say
so: across the test cities a ranking built from under 100 child crashes found
later child crashes less well than the all-cyclist ranking did (see
`docs/where_the_ranking_helps.md`). A small city can still get a child
ranking by fitting on a wider area around it and reading the result inside
its limit, as the Los Altos config does.

The parts that hold for any place are a package of their own, `src/crash_corners/`:
the standard crash table, street names, corners from OpenStreetMap streets, the ranking
and the hold-out check. It uses none of the California code. The functions that read street names must be
told the place's rules (`names=`): `ENGLISH` or its own `StreetNames` where names are
English (`src/crash_corners/names.py`), a language's rules from
`src/crash_corners/languages.py`, or `ANY` from there, which reads every script, for a
language without its own. California's are in `src/bike_safety_ca/network/names.py`. Check a
new language's rules on the place's own reports: how many name a street that is on the map.

## Using it for your city: the steps in order

1. Write a config for the city (see "Building the crash tables" for the
   settings to change).
2. Build the area and its streets.
3. Export the crashes from TIMS and build the crash tables.
4. Check for changes in police reporting.
5. Check the ranking on later crashes, then write the ranking.
6. Make the corridor table, the summaries and the crash map.

The sections below follow this order. The streets come before the crashes
because crashes with no coordinates are placed from the street table unless
you give a road-centerline layer.

## The area and its streets

```bash
uv run python -m bike_safety_ca.network --config config/los_altos.yaml
```

This draws the outline of the cities listed in the config from Census
boundary files, fetches the streets inside it from OpenStreetMap (the public
servers can take half an hour, or refuse and need a second try), and builds
the street table. If "Unincorporated" is in the city list, the outline also
takes in the unincorporated pockets between and beside the listed cities, not
the whole unincorporated county. To use your own outline instead, pass
`--area` (GeoJSON, shapefile or GeoParquet) here and to the checks below.

If the public servers refuse the area, or you would rather not load them, cut
the streets from a regional OpenStreetMap extract instead:

```bash
uv sync --extra extract
uv run python -m bike_safety_ca.network --config config/san_diego.yaml \
    --extract path/to/socal-latest.osm.pbf
```

Geofabrik publishes extracts of Northern and Southern California
(download.geofabrik.de, under North America, United States, California). The
cut is written in the same form as a download, with a note naming the
extract, and it takes the ways that touch the area's padded box, as the
server does: cut from an extract three days newer, Santa Monica's 26,309
saved ways were all there, plus one. It holds the map of the extract's date,
so a config that pins `osm_date` refuses it. Reading a regional extract takes
about half a minute and 2.5 GB of memory.

## Building the crash tables

```bash
uv run python -m bike_safety_ca.crashes download --config config/los_altos.yaml
uv run python -m bike_safety_ca.crashes --config config/los_altos.yaml \
    --centerlines path/to/road_centerlines.parquet
```

- `download` fetches CCRS crash, party and injured-person records for the
  config's county and cities from data.ca.gov into `data/raw/crashes/ccrs/`.
- TIMS exports are made by hand (a free account at tims.berkeley.edu) and go in
  `data/raw/crashes/tims/<batch>/` as `Crashes.csv`, `Parties.csv`, `Victims.csv`.
  Every batch folder is read and joined, so an area of several cities can
  take one folder per city's export (see "Setting up a pool" in
  `docs/where_the_ranking_helps.md`).
- The second command reads the TIMS exports, merges CCRS into them, flags
  duplicate reports and reporting gaps, and writes tables to
  `data/processed/crashes/`. With a road-centerline layer it also places
  crashes that have no coordinates from the cross streets the report names.
- Last, it writes the merged crashes again as `crashes_standard_4326.parquet`,
  `crashes_standard_<epsg>.parquet` and `parties_standard.parquet`: plain words
  ("serious", "left turn") in place of California's codes, in a layout that
  crash records from other places can share
  (`src/crash_corners/standard.py`). The site's pages still read the
  merged tables. To add these to tables built earlier, run the command with the
  step `standard`. It reports how many crashes would fall in a different group
  for the ranking; that should be 0.
- Each download records the request it was fetched for, and is reused only
  for that request. If the config's cities, area or map date change, the
  command stops and asks for another folder or `--overwrite`. A file saved
  without such a record (by hand, or by an older version) is used as it is,
  with a warning.
- CCRS gives the Vehicle Code section an officer cited but not the cause
  category TIMS has. The merge takes, for each section, the category TIMS
  gives it in at least 90% of the rows that cite it, and marks those rows
  `cause_category_inferred`. Sections it cannot place stay "Other / unknown".
  Vehicle Code 22517, opening a door when it is not safe, is shown as a cause of its
  own, "Opening a door into traffic", since its category is only "Other hazardous
  violation" (`report.codes.causes`).
- When two reports from one agency match a TIMS crash equally well, the
  nearer one is linked, and a report more than 1 km away loses to any within
  1 km. A report that shares both street names and has no rival within 1 km
  is linked whatever the distance; the merge report counts those more than 1 km
  apart, where one of the two coordinates is wrong. Two different TIMS
  crashes that match one CCRS report equally well are both left unlinked.
- A CCRS report number used again within 60 days replaces the earlier report
  only when the crash dates are within a day or the reports share a street.
  Otherwise both are kept and marked `report_number_conflict`.
- Two agencies' reports of one crash are flagged as possible duplicates and
  left out of counts, unless one lists a cyclist or pedestrian and the other
  does not, or both do and the recorded sexes or ages show different people.
  The pairs are in `crashes_duplicate_reports.csv`; read them if the count
  matters.
- The merge reads only the CCRS files the last download listed, and stops if
  that download was made for other cities than the config's.
  A download that stopped part-way says so in its list, and the merge then
  warns that later years are missing; run `download` again.
- A TIMS crash whose case number names a CCRS report dated more than a day
  away is not linked to it (`case_id_date_mismatch`; `ccrs_tims_links.csv`
  gives the report in `date_mismatch_ccrs_id`). When the two share both
  street names, lie within 150 m, or share one name and lie within 1 km
  (`date_mismatch_corroborated`), the CCRS report is marked a possible
  duplicate of the TIMS row. That needs exactly one such TIMS row that is
  not itself a possible duplicate, and the row must have a date, and a
  point unless the report has none. With several rows, which may be
  different crashes, or a row lacking either, every row is counted, and
  nothing is ever copied from the report to the TIMS row.
  `crashes_merge_report.json` counts each case
  (`ccrs_only_flagged_for_case_id_date_mismatch`,
  `case_id_date_mismatches_kept_as_two_crashes`,
  `case_id_date_mismatches_with_several_tims_rows_kept`,
  `case_id_date_mismatches_kept_because_tims_row_incomplete`) and the CCRS
  injury crashes
  with no injury grade (`ccrs_injury_crashes_without_severity`).
- A bike crash with no age recorded counts toward "all cyclists" but not
  toward the child figures, which cover known ages only. Records found only in
  CCRS often lack an age, so check how many there are (the yearly summary has
  a column for them) before reading a trend in child crashes.

A config holds every local choice. `config/los_altos.yaml` fits Los Altos
together with five neighbouring cities, because the city alone has too few
bike crashes; `config/los_altos_city.yaml` is one city on its own. To set
up another city, copy the second, edit `city`, `county`, `crs`,
`ccrs_county_code`, `ccrs_cities` and the `latitude` and `longitude` box,
and delete `agency_reassignments`, which is Los Altos's own.

Things the code assumes, which may not hold for your city:

- `crs` must be a projected coordinate system in metres. Every distance rule
  (35 m to an intersection, 25 m between joined corners) is in metres, and the
  config is refused otherwise.
- Building from CCRS alone is not supported yet: the merge step needs a TIMS
  export.
- Crash reports are matched to streets with directions and street types
  dropped, because police abbreviate them and leave them out: a report of
  "N Main St" or "Main Ave" fits Main Street. The model and the corridor
  table keep the street type, so Park Avenue and Park Place are two streets;
  a report that says only "Park" goes to the nearer corner, or between
  corners to the longer street. El Camino Real is treated as
  State Route 82, which is true on the San Francisco Peninsula; elsewhere the
  two names simply share one label.
- A report's "150 feet north of Oak" is measured as a compass offset onto the
  named road, not as a distance travelled along it, so a crash on a curving
  or diagonal road can sit some metres off.
- The school-commute flag in the summaries takes the summer break from
  `summer_break` (default 8 June to 14 August) and knows no other holidays.
- `agency_reassignments` rules apply to every year unless given a `from_year`.
- The group names say "18 or under"; printed tables follow `child_max_age`.
- "In the city" means two things: the summaries use the city named on the
  report, the hold-out uses the city-limit outline. The counts can differ.
- The `latitude` and `longitude` box is applied to CCRS coordinates only; TIMS
  coordinates are used as given.
- Use a separate `--out` folder for each city. The merge report records the
  city the crash tables were built for, and the notebook refuses tables built
  for another city; the command-line checks do not look.
- Crashes with no coordinates are placed from the two street names on the
  report. So are crashes whose CCRS point is over 1 km from both streets
  the report names: some early CCRS years hold points tens of kilometres
  off. Such a crash keeps its point when the street names cannot place it,
  and TIMS points are kept as given. The merge report counts both.
- The street names are looked up in `--centerlines` when you give one (a
  county road-centerline layer with `STNAME`, `FULLNAME` and `MUNICIPALI`
  columns). Otherwise they are looked up in the OpenStreetMap street table,
  so run the network command first. With neither, those crashes stay as
  they are.
- Street names are matched loosely ("Oak Street" and "Oak Avenue" are one
  name), and the street table is matched as drawn lines, so two streets that
  cross on a bridge look like an intersection. A crash is placed where the
  two names cross at one place in the report's city (crossings all within
  60 m of each other, as on a divided road, count as one place), or where
  they pass within 15 m without crossing. A looser second pass accepts a
  cross street that stops up to 60 m short of the other road. Section 8.5 of
  `docs/forecasting_model.md` gives the rules in full.
- With `--area`, the network command still builds the config's own outline
  first, so the Census files are fetched anyway.
- The licence here covers the code. TIMS and CCRS data have their own terms
  (see "Crash records"), and nothing here gives a right to pass on the crash
  tables.

## Check for changes in police reporting first

```bash
uv run python -m bike_safety_ca.checks.reporting --config config/los_altos.yaml
```

A ranking built from police reports reads a fall in reports as a fall in
crashes. Departments change records systems, stop filing some kinds of report,
or file under another agency's code, and California's move from SWITRS to CCRS
is a time when this is likely. Run this check before comparing years or
cities.

It counts injury crashes and bike injury crashes per reporting agency and
year, and compares each year with the agency's own typical year (the median
of its years, leaving out the ones far from it). The `change` column says
what it found:

| `change` | The year's count is |
|---|---|
| `fall` | under 0.4 of the typical year |
| `rise` | over 2.5 times it |
| `possible fall`, `possible rise` | under 0.6 of it, or over 1.67 times: worth a look |

The other agencies are used only to excuse a move they share, so a
region-wide fall such as 2020 is not flagged, and a change in one agency is
never flagged against another. They excuse only part of a large move: the
agency's ratio is divided by the others' ratio, and that divisor is held
between 0.6 and 1.67. So a shared dip to about half is not flagged, and
agencies that collapse together still are. Bike crashes are too few at
the other agencies to show a shared fall, so for them the other agencies'
injury crashes can also excuse a year's fall as shared (they never add a
mark). The unfinished last year is marked only for a full `fall`, as its
latest months are thin while late reports arrive, and a rise in the years
before a collapse is judged again against the level before it, which can
only weaken or clear it. An agency needs a typical
year of at least 20 injury crashes (8 bike crashes) to be judged, and a
count that chance alone would rarely give. It also shows the share of each
agency's crashes found only in CCRS.

What the flags cannot tell you:

- With a single agency there is nothing to compare against (the `basis`
  column says "own history only"), and a real change in crashes looks the
  same as a change in reporting. Expect 2020 to be marked in such a city.
- An unfinished last year is judged against the part of the year up to the
  last crash date, and rises are not marked in it. If the records in fact run
  later than the last crash, reporting stopped early and the year is worse
  than it looks.
- A lasting step where no single year crosses the lines is not marked. The
  table of lasting changes below lists one when the new level is under 0.6
  of the old or over 1.67 times it; a smaller step (a department that settles
  at 0.65 of its old level, say) is in neither. A steady decline over many years is marked at one end or both,
  depending on where its median falls.
- No flag does not show that reporting was steady: a department can stop
  filing minor crashes while its total holds.

So read the yearly tables and the charts, not only the flags.

**Lasting changes of level** (`level_steps.csv`, also printed). The flags
judge one year at a time. This table looks for an agency whose yearly count
settles at a new level: under 0.6 of the old one or over 1.67 times it, with
at least three finished years on each side, at most one of them out of place,
and 20 crashes a year on the higher side. It looks in all injury crashes and
at each severity, and gives the first year of the new level and the typical
year before and after. For a step at one severity, `kind` says where the
crashes went:

| `kind` | Meaning |
|---|---|
| `regraded` | The agency's other severities changed the opposite way by a half to twice as much (`moved` is that share), so the crashes are probably still reported, at another severity |
| `fewer reports`, `more reports` | Nothing else took up the change |

In the 28 cities tried, 18 had at least one agency with a step, and the most
common was a fall in "complaint of pain" crashes, the least serious grade,
with no fall in the total large enough to flag. A ranking of all injury
crashes then compares years, and cities, that count minor crashes
differently. What to know about the table:

- It reports one step per agency and measure. A gap that opens and closes
  again may show as one of its two steps or not at all; the yearly flags are
  for that.
- The year can be one off where a change took two years to complete.
- `regraded` is only used for a severity that is a fifth or more of the
  agency's injury crashes; a rise in serious injuries beside a large fall in
  minor ones is listed as `more reports`.
- The unfinished last year is left out.
- Like a flag, a step is a question for the department. Crashes can really
  fall, and injuries can really get worse.

Two more pictures show what changed:

- **Reports per quarter by report format** (earlier format, CCRS format, in
  CCRS only). This shows when each agency moved to CCRS and whether its volume
  carried over. The format is inferred from the style of the TIMS case number,
  which TIMS does not document, so treat it as a strong hint and not as a
  record of when an agency changed systems. Numbers in no known style are
  shown as "not recognised". The quarter is the crash's, not the date the
  report was filed. It needs a TIMS export.
- **Injury crashes per year by severity.** A shift from one severity to
  another with a steady total points to a change in how injuries are graded,
  so counts by severity should not be compared across it.

Tables and one picture per measure, a small chart per agency, go to
`output/reporting/`.

A flag is a reason to ask the department, not proof that reporting changed.
Where an agency is flagged:

- do not read its later counts as a trend;
- expect a ranking pooled across cities to place its corners too high in later
  test years, because their past crashes still count but new ones are missing;
  score each city on its own instead, or leave the agency out of the test
  (this makes the test fairer; it does not put the missing crashes back);
- keep the flagged years out of any before-and-after comparison.

## Checking the ranking on a real city

With the crash tables and the street table built, the hold-out check finds the
intersections, places each crash at one, and scores every ranking on the
crashes after its cut-off year:

```bash
uv run python -m bike_safety_ca.checks.holdout --config config/los_altos.yaml
```

It scores the whole area and, separately, the config's own city. The output is
counts per ranking only.

The hold-out, corridor and ranking commands read the outlines and the street
table from `data/processed/` and the crash tables from
`data/processed/crashes/`. For a city built into a folder of its own, name
both:

```bash
uv run python -m bike_safety_ca.checks.holdout --config config/davis.yaml \
    --processed data/processed/davis --crashes data/processed/davis/crashes
```

A second check follows the intersections the site lists under "More crashes
than similar intersections" into the later
years. For each window it picks them from the early years by the site's rule and
compares the bike crashes recorded at them afterwards with what their
backgrounds and the model's estimates would each give. It takes the same
options, and its output is sums over groups of corners:

```bash
uv run python -m bike_safety_ca.checks.unusual --config config/davis.yaml \
    --processed data/processed/davis --crashes data/processed/davis/crashes
```

The held-out version of that check carries out `plans/unusual-validation.md`,
written down before it was run: on the final-test cities, fitted through 2020 and
scored on 2021 to 2024, whether the excess persists, whether the same kinds of
crash come back, whether it holds for serious crashes alone, and how the later
counts compare with the model's own draws. It is run once, as the plan says:

```bash
uv run python -m bike_safety_ca.checks.unusual_final \
    --configs config/held_back/final_test \
    --units output/model_candidates/assignment/units.csv \
    --out output/model_candidates/unusual_final_test
```

Two things in the hold-out table guard against reading too much into few crashes:

- A window with fewer than 30 later crashes shows the count, as `too few
  (18)`, in place of a score, and the mean covers the scored windows only.
  This limits what the test can show, not what can be ranked: a city too small
  to be scored on its own is still covered by the score of the wider area it
  was fitted with.
- Children also get an `All-cyclist ranking` row: the ranking fitted to every
  bike crash, scored on later child crashes. Where there were too few child
  crashes to fit the model, a line under the table says to rank children by
  that row's ranking instead.

How a crash is placed matters, so the rules are worth knowing. A crash counts
at an intersection if it lies within 35 m of it, or if the report says it
happened at the intersection of two streets that meet there, within 100 m.
Nearness does not count when the report names two streets and neither meets
at that intersection: that is a freeway crash above a surface street, or a
wrong coordinate. A crash recorded just outside the area's outline, up to
100 m, counts at an intersection inside it by the same rules, unless an
intersection beyond the outline fits it better: a corner on a city limit
has reports with points on both sides of the line. Mapped corners within
25 m of each other are one
intersection, as are the two halves of a divided road's crossing; a few
chains of close corners therefore come out wide, and the intersection table's
`span_m` column says how wide.

```bash
uv run python -m bike_safety_ca.checks.sensitivity --config config/los_altos.yaml
```

runs the check again with one of these choices changed at a time (and, if you
give it other street tables, with streets of another date or a wider area)
and prints the scores side by side. Run it before relying on a ranking: a
result that moves a lot under these choices is not robust. A last table
builds the ranking with and without "complaint of pain" crashes, the least
serious grade, and scores both on later bike crashes (it also says in how
many windows each came from a fitted model and not the fallback): departments
differ in how many of those they file (see "Lasting changes of level"
above), and in the cities tried the ranking was slightly better with them
kept in. Scores depend on the area a city is fitted with: Los Altos is
fitted together with five neighbouring cities (`config/los_altos.yaml`),
and alone (`config/los_altos_city.yaml`) it scores lower. Street data is
© OpenStreetMap contributors, ODbL 1.0; credit them in anything you publish
from it.

A city's rank score depends on how evenly its risk is spread, so a low score
need not mean a poor ranking.

```bash
uv run python -m bike_safety_ca.checks.attainable --config config/berkeley.yaml \
    --crashes data/processed/berkeley/crashes --processed data/processed/berkeley
```

draws later crashes many times from the fitted model's own rates and scores
the ranking on each draw, window by window: the simulated mean is the score
to expect if the model were exactly right about the city, and the share of
draws below the real score says how unusual the real score is. It takes the
fitted parameters as known and skips windows where the model fell back to the
blend. `--synthetic` runs it on the made-up city. See "What the rank score
does and does not tell you" in `docs/where_the_ranking_helps.md`.

## The intersection ranking

```bash
uv run python -m bike_safety_ca.model --config config/los_altos.yaml
```

It needs the Census place outlines (`--boundaries`, `data/raw/boundaries` unless
given) to name the city across the line at a corner on it, and stops without them;
`--no-neighbours` goes on with none named. `python -m bike_safety_ca.model.line_names`
adds the names to a ranking already made. The ranking

ranks every intersection in the area from all years of crashes, placed as the
hold-out check places them. It prints the method used and the number of
crashes the ranking was built from, and writes two files to `output/ranking/`
(`--out` names another folder): `intersection_ranking.csv` and
`intersection_ranking.geojson`, one row or point per intersection, highest
rank first.

| Column | Meaning |
|---|---|
| `rank` | 1 is the highest score |
| `intersection` | Its number among the intersections built from the street table |
| `streets` | Mapped names of the streets that meet there (the first three) |
| `street_keys` | Every street that meets there, under the short name used to match streets |
| `major`, `minor` | The class of the largest road there and of the next largest |
| `in_city` | Whether it lies inside the city limit; empty when there is no city-limit outline |
| `on_city_line` | Whether it lies within 30 m of the city limit, either side; empty when there is no city-limit outline |
| `shared_with` | The other cities within 30 m of it, as `A; B`; empty if none or without the place outlines |
| `score` | What the rank follows |
| `expected_bike_crashes` | The model's estimate of the police-recorded bike crashes at the intersection over the whole of `first_year` to `last_year`, the same years as the two counts below. Not a count per year and not a forecast. Empty when the blend was used |
| `background_bike_crashes` | The model's figure before the intersection's own bike crashes are used: what its car crashes, the size of its roads and its streets' bike record give, over the same years. Empty when the blend was used |
| `chance_above_background` | The chance, from 0 to 1, that the intersection's own rate is above its background. An intersection with two or more bike crashes and a chance of 0.9 or more is listed on the site under "More crashes than similar intersections". Empty when the blend was used |
| `observed_bike_crashes`, `car_crashes` | Bike crashes and motor-vehicle-only crashes placed there |
| `unusual` | Whether the site lists it under "More crashes than similar intersections": two or more bike crashes, a chance of 0.9 or more, and inside the city limit or on its line when there is one. Empty when the blend was used |
| `unusual_very_likely` | Whether it is listed and its chance is 0.95 or more, which the site calls "very likely more than chance". Empty when the blend was used |
| `method` | "street-length model" or "hand-built blend" |
| `spread_power` | The spread power of the rates around the background (1.4 for every city; the background itself is fitted at 1); empty for the blend |
| `fallback_reason` | Why the blend was used; empty for the model |
| `first_year`, `last_year` | The years of the crashes the ranking was built from, the same on every row. The last may be a part year |
| `longitude`, `latitude` | The intersection's point |

- `--top N` writes only the N highest-ranked intersections.
- `--children` builds the ranking from child bike crashes only and writes
  `intersection_ranking_children.csv` and `.geojson`. With fewer than 100
  child crashes at intersections it stops and says so, for the reason given
  under "Use it on your own counts"; `--force` builds it anyway, by the
  hand-built blend.
- `--processed`, `--crashes` and `--area` say where the built tables and the
  outline are, as for the hold-out check.

The ranking covers the whole area the crash tables cover; filter on `in_city`
for the city alone. A corner within 30 m of the city limit is on the city
line (`on_city_line`): the Census limit is simplified, so a boundary street's
corners fall either side of it by chance. Such a corner counts for the city
whichever side it falls, and `shared_with` names the city across the line,
from the Census place outlines in `--boundaries` (default
`data/raw/boundaries`); the crash map, the top-corners list and the site say
so. The neighbour's own ranking has the corner only if its area reaches across
the line. The files give crash counts for single corners. Read
"Crash records" below before passing them on.

### The street note

```bash
uv run python -m bike_safety_ca.model.street_note --config config/los_altos.yaml \
    --ranking output/ranking/intersection_ranking.csv
```

writes `street_notes.json` beside the ranking: the stand-out intersections where
bike crashes are high along one of the streets too, with the street and the counts
(no records). Run it after the ranking and before the report step, with the same
`--crashes`, `--processed` and `--area`; the report step reads it into
`corner_states.json`, which every page reads. Without the file no intersection
has the note. A file made from another ranking stops the report step. The rule is
in `src/bike_safety_ca/model/street_note.py`; it changes no rank, list or order.

## Corridors

```bash
uv run python -m bike_safety_ca.checks.corridors --config config/los_altos.yaml --out output/corridors
```

ranks whole streets the same way. A corridor is every street with the same
name and street type once spellings are tidied ("FOOTHILL EXPY" and "Foothill
Expressway" are one; Park Avenue and Park Place are two). With a city limit,
each corridor is split into its part inside the city
and its part outside. Each crash counts in one place:

- at a corner, where the hold-out check placed it;
- otherwise between corners, on the street its report names first.

A corner counts fully for every street through it, so corridor totals add up
to more than the city's total. The forecast for a corridor is the sum of the
intersection model's expected counts at its corners, plus a model fitted to
street length and car crashes for the stretches between, each falling back to
past crashes when there are too few to fit. Expected counts are sums of
estimates that share street averages, so read them to the nearest few
crashes.

The check compares three rankings over the same windows: past crashes on the
corridor, street length alone, and the corridor model. It reports four
measures:

- the rank score;
- the rank correlation with later crashes, which still works when every
  corridor had a later crash;
- later crashes found in the top 10;
- the correlation of crashes per km with later crashes per km, for pieces at
  least 0.5 km long.

A window is scored only with 30 or more later crashes, each counted once.
The "training crashes" and "later crashes" columns are counted the same way,
so they are smaller than the sum of the corridor counts.

`--out` also writes forecast tables for the whole area and the city, for all
cyclists and for children. These are totals per street, with rates left empty
for pieces shorter than 0.5 km.

A city's action report lists its first five streets as "Streets to study" when
the table is in the city's output folder: run the check with the city's own
tables (`--processed data/processed/<name> --crashes data/processed/<name>/crashes`,
else it reads the default tables) and `--out <city's output folder>/corridors`.

## Did crashes fall after a street change?

```bash
uv run python -m bike_safety_ca.checks.before_after --config config/los_altos.yaml \
  --processed data/processed/los_altos
```

compares the bike injury crashes at each dated change in
`config/streets/changes.yaml` (items with `at`) before and after it with the
crashes elsewhere in the city over the same months, and pools the changes into
one index (below 1: fewer crashes than expected without the changes).
`--corridors <file.csv>` adds changed street stretches, one row each with
`street, from_lat, from_lon, to_lat, to_lon, month`; a crash counts on a
stretch when it lies within `--radius` metres (30) of the line between the ends
and its report names the street.

Reporting changes are allowed for: only injury crashes count, the comparison
is with the same police department, years flagged as a reporting fall or rise
(see "Check for changes in police reporting first") are left out of both
periods, and the latest month is left out. The month of a change and the month
after it count in neither period, a later change at the same place ends the
period after an earlier one, and a change needs 12 months after it. Only
changes a source confirms as built (`cutoff: confirmed`) are studied; a planned
change is skipped. One place rarely has enough crashes to tell; read the pooled
index and its interval.

## Did one corner change?

The method, its checks and its limits are written up in
[How we judge whether a street change worked](change_evaluation_method.md).

```bash
uv run python -m bike_safety_ca.checks.corner_change --config config/los_altos.yaml \
  --processed data/processed/los_altos --placebo 2021-01
```

gives each confirmed change at a corner in `config/streets/changes.yaml` one
label: "fewer than expected since the change", "no clear change yet", "more
than expected", or "too soon to tell" while fewer than 36 months of records
(`--too-soon`) follow the change. It is an empirical Bayes before/after study
(the Highway Safety Manual's method). The before/after study above compares a
corner with its own past. When a corner is picked after a bad stretch, its
count can fall even without a project. Here the count expected since the change, with no change, blends what
the rankings' model gives corners like it with the corner's own crashes before,
and follows the trend of the same police agency's other intersections. Once 36
months have passed, "fewer than expected" or "more than expected" needs a count
since that would happen fewer than 1 time in 40 with no change, by the model's
own tails; before that, the corner reads "too soon to tell" whatever its count. Each corner's line gives the counts, the
expected count, its usual range, and what the plain comparison with the
corner's own past would have expected. Two exceptions: a change is skipped,
with the reason, when the police agency recorded fewer than 20 bike crashes at
its other intersections before it; and when it recorded fewer than 20 since
(or no month has passed), the corner reads "too soon to tell" with its counts
but no expected count, whatever the months since.

`--placebo YYYY-MM` adds a pretend change in that month at the corners with the
most bike crashes before it (`--placebo-top`, 50). They are picked by their
crashes alone, without checking the change list, so some may have changed. Nearly
all should read "no clear change yet", and their pooled index should be near 1,
but this is a rough check, not a measure of how often the labels are wrong. The
labels and the pooled figure are for screening only: see the method's review. Reporting changes are handled as in the before/after
study.

`config/streets/sf_quick_builds.yaml` lists San Francisco's quick-build
corridors completed 2018 to early 2022, corner by corner, with their sources;
give it with `--changes`. It is kept out of `changes.yaml`, so the city reports
do not read it. Its header says how it was made and what it leaves out.

## The same checks over many cities

```bash
uv run python -m bike_safety_ca.checks.cities --configs config --pool 'pool_*' los_altos --out output/cities
```

runs three of the checks above for every config whose city has been built
under `data/processed/<config name>/` (its `crashes`, `network` and
`boundaries` folders): the hold-out, the lasting changes of level in police
reporting, and the ranking with and without "complaint of pain" crashes. It
prints the cross-city tables in `docs/where_the_ranking_helps.md` and, with
`--out`, writes the rows behind them, one per agency or per city and window.
It says which configs it left out and why.

Cities are compared as separate samples, so a config that overlaps others
must not be run as one more city. Name it with `--pool` if it is a pooled
area: it is then fitted as a whole and scored inside the limit of each city
that lies in it, beside that city's score when fitted alone. Otherwise leave
it out with `--skip`. Both take patterns on the config name.

## Crash summaries and the crash movement map

```bash
uv run python -m bike_safety_ca.report --config config/los_altos.yaml
```

`summary` prints and writes tables of totals for the whole area and for the
city: injury crashes by year and group, bike crashes by coded cause and by
time of day, and cyclists by age band. `map` writes
`output/crash_movement_map.html`, a single page that opens from disk. It draws
each bike crash with one arrow per party: the direction of travel the
officer recorded, along the street the party was on, the movement before the
crash, and a colour for the kind of road user. The street is the one the report
gives the party, else the one the reporting agency usually describes with that
direction (even where it has no way in, because it ends there or is one-way), else the
nearest, a named one first (`report.street_choice`; spellings, `report.street_match`; `site/methods/crashes.md` has
the test and its misses, and `python -m bike_safety_ca.checks.street_choice
--by-agency` repeats it). That needs the party's street in the standard party table,
which the merge step writes; for tables made before it did, add it with
`python -m bike_safety_ca.crashes streets standard`, or the map uses the nearest street
alone. Where no mapped street runs the
recorded way, the arrow keeps the bare compass direction and the pop-up says
so; a crash shown at a corner only because its report gave no direction is
marked too. At a corner, arrows turn to the streets that actually leave it,
so at a T or a bend each party comes along a real street. Reports do not give
lanes, so each road user is drawn keeping right on a street as wide as its
mapped lanes (a cyclist near the kerb, a motor vehicle turning right from the
right-hand lane, one turning left from the lane by the centre line) and the
crash where their paths first meet. A party is drawn on the other side where
its report says it was travelling the wrong way or in the opposing lane, or
where a cyclist's wrong-side riding is coded, or the directions and movements put
the cyclist there. Coded means the cyclist's own movement is "travelling wrong way", or the cause
is wrong side of road and the cyclist is the party at fault. A wrong-side cause
with no cyclist at fault is shown as "wrong side cited, but not against the cyclist" and
counted on its own; no cyclist is drawn against traffic in such a crash, and it
is not counted as worked out from the directions either. A crash is in one of the
three counts at most. "Crossed into the opposing lane" is drawn across the
centre line and is not counted as wrong-side riding.
Where the movements as reported meet only with the cyclist on the other side,
the cyclist is drawn there with a dotted line. The pop-up says how such a crash is
drawn and why, that the report does not give the cyclist's side and that a direction
may be wrong, and never what the cyclist probably did; where they do not meet at
all, no meeting point is made up: each party is drawn beside the corner (the
dot shows the injury, not where they met) and the pop-up says the report may
have a direction or movement wrong. Turns leave along the real street on that
side. A driver entering traffic pulls out from the kerb, one parking pulls in
to it (a parking space or a driveway; the pop-up says the report does not say
which), and one changing lanes or merging moves over toward the kerb, so each
crosses the line of a cyclist riding along it. In a rear end, the arrow of the
party behind stops just short: behind a party stopped or slowing, or otherwise
the party at fault. The side panel counts the dotted and the not-meeting crashes. How each crash's movements fit is worked out once in Python
(`report.diagram.fit`) and stored on the crash as `fit`, so the map and any
table built from the crash rows agree. The page loads its map library from the internet when opened.

The map changes with zoom. Zoomed out, each intersection with bike crashes
is a circle sized by its count and coloured by its worst injury. In the
middle range each circle with room for it carries its count (a click gives the
others). The circles' size goes by how crowded the city's crashes are, and by the
zoom: small in San Francisco, so that its downtown stays readable, and full size
in a city with few crashes. So one size can mean different counts in two cities,
and the key shows the sizes for the map it is on. The circles of the two views of
the model's corners below are sized in the same way, with the corners in the list
on top of the others and number 1 on top of all. Zoomed out in a crowded city only
the first 10 or 20 of the list have their numbers on the map; the key says so, and
a corner picked from the list has its own. A city with 20 or fewer corners with
unusually many crashes shows them at full size at every zoom, and so does paper. The
picture at the top of a city's report is sized in the same way, but every place it
numbers keeps its number. Zoomed in to a corner, the crashes there
become a collision diagram: each crash shows the paths of the cyclist and the
other party up to where they met, with its injury and whether it was after
dark. Where a turning party's arrow shows less than 45 degrees of the turn, a thin
dashed line in its color carries the turn on past the crash (`onward` in the page's
script): the reported turn, not where the party went. Crashes there with the same reported movements are one drawing with their
count; at a busy intersection only the drawings that repeat most are shown, five at
most, and a dashed box counts the rest; and an intersection with more drawings than the zoom has
room for stays a numbered circle (`cornerGroups` in the page's script). On a map
with no directions, such as the walking map, an intersection with several crashes
is a numbered circle with the kinds of crash that repeat written beside it.
Under the mouse the dashed box says how many crashes it counts and why they are
not drawn, and the words "+N more" beside a circle say what they count, at once
and in the box of a term's meaning (`pin`'s `tip` and `data-tip` in the page's script).
Zoomed in to the diagrams, the key shows each of these marks with its picture, under
"Marks on a diagram"; "How to read a diagram" there explains them at length. A print
carries that long list where it fits the sheet, and otherwise the short one.
Crashes are placed at intersections by the same rules as the hold-out check.
The heading over the map is the city's name in every view, and the buttons after
it keep their places, so the map starts at the same height whichever view is
picked. The picked tab and the first line of the side panel say which view it
is; the Biking and Walking switch says whose crashes they are (a map without
the switch says so beside the name). A phone's heading and a print still name
the view, as do the browser's tab and a shared link's preview.

A pop-up opened from a mark beside the open key steps to the key's right, with
its tip still on its mark, and the map slides if that is not enough
(`clearKey` in the page's script). The key stays as the reader left it.

The side panel opens with one sentence on all the crashes the filters keep (how
many, in which years, fatal and serious apart, and the share at intersections:
`citySays` in the page's script). Below it are the crashes in view, the five
intersections with the most of them (`topHere`; a count of records, not the
model's estimate, that follows the map as it moves) and the four most common
kinds of crash, each with a button for the rest. A kind is named in a few words
there (`brief` in `report/movement.py` shortens the full sentence by rule) and
in full in its details and in print; the kinds where two paths crossed at a
right angle keep the full sentence. Crashes with no other party recorded are
folded under their own line. On a
screen narrower than 760 pixels, such as a phone's, the panel is under the map
and the page scrolls as a whole: the controls, the map, then the panel at its
full length; a row that leads to a place on the map brings the map back into
view. On such a screen the header keeps the title, the biking and walking
switch, the views and Filters. Search, Copy link and Print wait behind one
button, which is open when the address looks for a street (`find=`), and the
marks that Layers offers are in the map's own layers button, with the choice of
background map (on a wider screen that choice is in the Layers menu too). A button on the
map gives it the whole screen (`body.maxed`); the same button or Escape puts
everything back. Up to 480 pixels the lists are a sheet over the foot of the
map with three places: its handle and one line, a peek, and the full height
(a drag, a tap, the arrow keys, or the button at its corner). These choices
last for the visit, in the browser's session storage, and are not in the
address. Patterns
are relative, so the same conflict from any approach counts once; with one
intersection in view, each pattern also says which approaches it came from.
Clicking a pattern picks out its crashes. A "Streets in view" table groups the
crashes by street, however the reports spell it, with the counts of cyclists 18
or under and of serious or fatal injuries and the pattern and cause that repeat
most. "Print this view" prints what is on
screen on a landscape page, with the filters, the key, a scale bar, the data
credits and the panel's tables below the map.

With `--ranking output/ranking/intersection_ranking.csv` (from the
intersection ranking, below), the map gains a "Show" switch between recorded
crashes and risky intersections. The filters choose among recorded crashes
only. They wait behind the "Filters" button, closed until pressed, which says how
many are set. In the other views the button is "Years": the page keeps the years, which choose the recorded
crashes drawn there ("Recorded crashes" under "Layers"), and hides the rest; it
shows them again, as they were left, with the recorded crashes. The years
change no rank, ring, estimate or list: while they leave crashes out, a line
beside them says so, and a corner's card says how many of its crashes are from
those years. The risk view draws a circle at each corner in
the city expected to have at least half a bike crash per 10 years, sized by
that, and lists the model's top corners (`--top`, 20 by default)
with what it saw at each; clicking a row finds the corner on the map. The
model's estimate is of the bike crashes recorded at the corner over all the
years the ranking was built from (the ranking file gives them as `first_year`
and `last_year`); the map, the list and the site show it per 10 years (the
estimate times 10 over the number of calendar years, a part year counted
whole), beside the count on record for those years. It is a rate for
comparing corners at a corner like this, not a forecast: tested on later
years the model's order held up, but its level did not (see section 4.5 of
`docs/forecasting_model.md`). The
command also writes `top_corners.md`, a one-page list of them, and, if the city
has corners with unusually many crashes, `unusual_list.md`, a list of those
(it can run onto a second page when the crash patterns are long). With `--pdf` it prints `top_corners.pdf`, `predicted_risk.pdf` (the risk
view with its list) and, for those corners, `unusual_corners.pdf` (that view
with its list) and `unusual_list.pdf`; this needs Google Chrome or Chromium. The
site publishes the last two as "More crashes than similar intersections: map"
and "More crashes than similar intersections: list", the name the list has on
the city page. Opening the map with `?view=risk` after
its file name starts it on risky intersections, framed on those corners.

With a ranking that has a background (the fitted model's), the map's **Show**
menu has a third choice, **More crashes than similar intersections**: a circle for
each corner of the city's list (`ranking.unusual`), the bigger for the more
extra crashes and the darker where the excess is very likely more than
chance, with the list in the panel. A corner on this list or the risky one opens
the same card (`cornerCard` in the map's template): its name and place on the
list, how many crashes and how bad, how many similar corners have (or the
model's estimate, for a risky one), the conflict that the most of its crashes on
the map share, if two or more do, any dated change, and buttons to its crashes
and to a route study. How sure this is, and the rest, is folded under "About
these numbers". A corner with too few crashes says so in place of the
comparison. The page places the card itself (`seatCard`): beside its corner on a
computer, over the foot of the map on a phone, and over the list where the map
is too narrow for both. A conflict is the other party and its movement
("car or truck right turn"), with the cyclist's movement when it was not
going straight, or "no other party" for a fall or an object hit. Which way
a turning party came is left out, since reported directions are coarse and
would split one conflict in two at a corner on an angle; for a party going
straight it is kept as same direction, opposite direction or crossing. `?view=unusual`
starts the map on that view, and a city's page on the site links to it when
the city's map was made with it.
The shared conflict is worked out when the map is made (`movement.shared`)
and kept with each corner in the page (`p` in `UNUSUAL`). The site reads it
from there for the city page's list, so the page and the map say the same;
a corner is matched by its number in the list and its streets.

When the city's output folder (the one above `ranking/`) has the street model's table
(`corridors/corridor_forecast_cyclists_city.csv`, from `checks.corridors`),
the menu has a fourth choice, streets to study: the city's top five streets
from that table, drawn as lines inside the city with each street's number and
name, and a table of each street's length, crashes on record, the crashes the
model expects and those between corners. Each street is shaded along its length:
it is cut into pieces of about 60 m, and a piece is darker the more of the
street's bike crashes are within 200 m of its middle. The recorded crashes are
not drawn on the whole city. From zoom 14.5 those on the five streets are, in
the colors of the crashes view, with the rest small and gray, and at the closest
zooms every crash is its collision diagram. A listed street's name covers no other
listed name and no street found by the search; another street's label, or a crash
count, that it would cover is left off until the map moves.

Which crashes are a street's is the street model's own match
(`study_streets.matched`), so they add up to the list's "on record"; a crash at
a corner of two of the streets counts on both. The report step works it out
again from the crash table, as the city's folder keeps only the totals. Where a
street's crashes do not add up to its total (a crash table rebuilt since the
corridor table was made, say), the step logs a warning naming the street, and
the city's streets are drawn plain with a line in the key that says so.

The streets are the report's "Streets to study", read the same
way and in the same order (`report.study_streets`), so the map and the report
agree. The Layers menu can draw the same lines, without numbers, over any other
view. `?view=streets` starts the map on them.

With a ranking, the map also marks the corners where one kind of crash is
unusually common: the report's list of them, from the same test (`report.kinds`: the
ranking's corners in the city, the ranking's years, Benjamini-Hochberg at a 10%
false discovery rate). Each has a green diamond, on by default in the view of
more crashes than similar intersections and offered in the Layers menu on the
others. That view's list ends with a table of them, and the pop-up of a corner
in that list names its kind. Each of the two lists opens with one line and its
first ten rows; "How this list is made", under them, unfolds the rest of the
explanation. A small gray check mark on a stand-out corner's circle or ring is a
street change on record (`TICK` in the page's script): a tap on it opens the
corner's pop-up. The site build adds a "Worth looking at" line to a listed
corner's card, the same words as its row on the city page (`worth_looking` in
`site/build.py`). "See these
crashes" in a pop-up or the table opens the corner's crashes with the ones of
that kind picked out and the rest drawn faint, until the filters or the view
change.

The Layers menu of the two model views can also draw the recorded
crashes (every one on the map, whatever the filters), as a dot per place
under the model's circles. Zoomed in to collision-diagram zoom, each of those
crashes is its collision diagram instead, laid out as on the recorded crashes
view, so a corner's crashes can be read one by one inside its ring or square;
a click on one opens its record. The view's own corners get the ring or square
there too, since the diagrams cover their circles.

A ring, square or diamond drawn without a number takes a click anywhere on
its white band, not only on its thin coloured line, and opens what its own
view says of the corner. A pop-up too tall for its room scrolls; while more
lies below, its foot fades and says "More below".

### Changes at a corner

A ranked or stand-out corner's card has a timeline of its bike crashes: a
dot per crash by month, coloured by worst injury. Bars under the years mark
citywide spans when counts read low for reasons that are not the corner's:
COVID-19, a low year, a fall in police reporting, an agency that stopped
filing, and recent months still coming in (`movement.timeline`). The
timeline claims nothing about a trend.

The timeline also marks dated changes at the corner, such as a protected lane
opening, a signal retimed or a crossing rebuilt. They come from the city's
street change lists, the files `config/streets/change_files.yaml` names for it.
The changed-corner marks and the intersection pages use the same lists, so a
change is written down once. A city's config can also name a file of its own:

```yaml
timeline_events: events/los_altos.yaml   # relative to the config
```

The file is a list of changes. `config/events/example.yaml` shows the
format, with made-up places:

| Key | What it is |
| --- | --- |
| `corner` | The intersection's name, for people reading the file (not matched on) |
| `at` | `[latitude, longitude]` of the intersection |
| `date` | When the change was made: `YYYY-MM` or `YYYY-MM-DD` |
| `until` | Optional: when a change that took time ended (construction, say) |
| `label` | What changed, in at most 80 characters, shown in the pop-up |
| `kind` | `bike_lane`, `protected_bike_lane`, `signal`, `crossing`, `traffic_calming`, `road_diet`, `construction` or `other` |
| `source` | A web address where anyone can check the change |

In a street change list, the city's own entries are read (`city: los-altos`
for `city: Los Altos`). An entry is drawn when it gives `at`, and each of its changes then
needs a `kind` and a `map_label` of at most 80 characters (the report's
`label` is longer). A change starts at `from` if given, the start of the
work, otherwise at `month`; a planned one with `likely_done_by` runs until
then. An entry with notes only is not drawn, and one with changes but no `at`
is logged and left off.

How a change appears:

- It goes to the nearest corner the map lists, ranked or stand-out, within
  40 m of `at` (30 m for a street change list, as on the intersection
  pages). One with none that near is left off, since the corner may not be
  listed in this ranking. Each such change in the config's own file is logged as
  a warning; those in a street change list are only counted in the log.
- On that corner's timeline, a numbered dashed green line marks its month.
  A change that took time also gets a green bar above the citywide ones.
- Under the chart, a list gives each change with its source. It says the map
  does not judge what any change did.

The map records which lists its timelines were made from. The site build stops
if they have changed since, and only warns about a map drawn before it kept
that record.

Any mistake in the file stops the map with an error naming the entry. People
who don't edit files can suggest a change with the "Crash timeline: a change
at a corner" issue form. A maintainer checks the source before adding it.

To print the same views every time, list them under `prints:` in the city's
config; `report map --pdf` prints each as `<name>.pdf`, with or without a
ranking:

```yaml
prints:
  - name: city                     # the map's opening view
  - {name: corner-1, at: North San Antonio Road / San Antonio Road / West El Camino Real, zoom: 18}
  - {name: downtown, centre: [37.776, -122.418], zoom: 14}
  - {name: risk-north, centre: [37.40, -122.11], zoom: 15, view: risk}
```

`at` is an intersection with at least one crash, named exactly as the map
names it (click its circle to see the name); the command stops, before
printing anything, if no intersection or more than one has that name. A
`centre` is latitude then longitude. `view: risk` prints the risky intersections
view at that framing.

An entry `{top: N}` stands for `corner-1` to `corner-N`: the city report's
first N places, in its order, each framed on all of the place's corners (at
zoom 18, or the entry's `zoom`, or further out if the corners need it) and
titled with its rank and name. It cannot share a list with a framing of its
own called `corner-1` to `corner-N`.

```yaml
prints:
  - name: city
  - {top: 5}
```

The places are read from the city report's `facts.json`, given to `report`
as `--facts` (a facts file for another city is refused). The report's facts
are written from the map's ranking, so a new city's map is drawn first, then
its report (`python -m bike_safety_ca.actions`), then the map again with
`--facts --pdf` for these prints; without `--facts` they are left as they
are, with a warning. A rank past the report's last place is not printed, and
its old print is removed. Each print's place is recorded beside it in
`printed_places.json`, and the site names the print by that place. The site
serves these prints only as `report` names them (`corner-k.pdf`), not as
copies under the city's prefix.

A city fitted with its neighbours (Los Altos with five others) would
otherwise get a map of every street and crash in all of them. `map_margin_m:
300` in its config keeps the map to the city limit and 300 m around it:
streets are cut at that edge and crashes beyond it are left off (even one
whose report names the city: its place on record is what the map can show),
and the
area menu's second choice reads "within 300 m of Los Altos" instead of
"whole area". The city's own summary leaves out the crashes beyond that edge
too, so the city page and the map count the same ones. The model, the rankings
and the area summary still use the whole area. It needs a city limit.

A city whose limit runs down the middle of a street (Mountain View along El
Camino Real) loses the corners on the far side, and the crashes filed by the
city next door, when its area is the city alone. `area_margin_m: 150` makes
the area the city limit and 150 m around it, kept within the cities in
`ccrs_cities`: list the neighbours there, so the crash tables hold their
reports too. The area, the model and the corner ranking then take crashes by
where they happened, whichever city filed them: corners within 30 m of the
line count for the city on either side, and the rest of the margin feeds the
model and the area's own figures (the area summary takes every crash in it).
The city's summary still takes the crashes its table files under the city
(`CITY`) that its map shows, so a crash just inside the line that the neighbour filed is in the
area's figures and not in the city's.

A city on a county line (Palo Alto, beside San Mateo County) needs both
counties' crashes. Build each county's tables on their own, then join them
into the city's folder:
`python -m bike_safety_ca.crashes.combine --tables <one county>/crashes
--tables <the other>/crashes --out data/processed/<city>/crashes`. A table
missing from one folder is left out, a crash in both folders stops it, and the
output folder must be new or empty; a failed join writes nothing.
Build each county's `merge` step with the city's street table, so the crashes
reported by street names alone get a position and the duplicate checks see it,
as in the city's own build: run the city's `network build` first, then
`python -m bike_safety_ca.crashes merge --config <county config> --raw
<county raw>/crashes --out <city copy of the county tables> --streets
data/processed/<city>/network/streets_<epsg>.parquet --boundaries
data/raw/<city>/boundaries`. Without it the build warns that unlocated crashes
stay unlocated. With "Unincorporated" in
`ccrs_cities`, the area takes the open land of every county that holds a
listed city, not only the config's own county.

Add `--offline` to build the map library (Leaflet,
BSD licence, in `src/bike_safety_ca/report/vendor/`) into the page, so the
single file opens and works with no internet connection. The optional
OpenStreetMap tile background is the exception: it needs a connection and, as
its label on the page says, a web server, so serve the page over HTTP to use
it and do not expect it in a file opened from disk. "Print this view" in a browser,
or headless Chrome's `--print-to-pdf` with a view in the address's `#lat,lon,zoom`,
makes the PDFs to go with it.

The map shows individual crash records and carries the TIMS and CCRS
credits; it, its PDFs and the summary tables may be shared or published (see
"Crash records").

On the site, a pop-up of an intersection that has a page of its own, on either crash map,
links to it: "See this corner's page" (`site/corner_links.py`). The site build writes the
addresses in from the list the pages are made from (`corner_pages.every`), so no map is
drawn again when a page comes or goes, and a map on its own, as in a report, has no link.

#### When someone tells us of a change

City pages, intersection pages and the crash map's cards ask "Know of a change here,
built or planned? Tell us." (`site/change_tips.py`), an email to the site's `contact`.
City pages, the guide and the residents' reports ask again in their steps before a meeting.
Handle each message the same way:

1. Find a public source: a city page, plan, council item or news story. A photo helps
   to find one, and is not a source on its own.
2. Built, with a source and a finish month: add it to the city's list in
   `config/streets`, and answer whether it counts for people walking
   (`walking_answers.yaml`). The four-year rule then applies as to any other
   change: a paint-only change, or one ending at the corner, is `note_only`.
3. Planned: a dated note only. It moves no corner.
4. No source found: leave it out, and say so in the reply.
5. Never write down who sent it, here or on the site.

## Bicycle injuries treated in hospital

Police reports mostly cover crashes with cars. Hospital counts also catch the
falls and other injuries that police seldom see, and say how a county
compares with the rest of California once its residents' ages are allowed
for. The counts come from the California Department of Public Health's
[EpiCenter](https://skylab4.cdph.ca.gov/epicenter/): emergency department
visits and hospital admissions by county of residence, with no city, street
or crash location. Counts under 11 are hidden by the source.

> **You accept EpiCenter's user agreement yourself.** The downloader opens the
> site in a browser window and waits for you to read the agreement and click
> "I Agree"; it never clicks it for you, and stops if the agreement closes any
> other way. The agreement asks, among other things, that you credit
> CDPH/EpiCenter in anything you make from the counts, tell
> <EpiCenter@cdph.ca.gov> of publications, and never try to identify anyone.
> Once you have agreed, leave the window alone until the pull finishes.

```bash
# the county's tables, through a browser window (Playwright is not a dependency)
uv run --with playwright python -m bike_safety_ca.hospital.epicenter \
    --county "Santa Clara" --out data/raw/epicenter/santa_clara
# every California county's residents by year and age, from the Census Bureau
uv run python -m bike_safety_ca.hospital.population --out data/raw/census/pep
# the county report: visits by year and age, and the county against the state
uv run python -m bike_safety_ca.hospital.report --county "Santa Clara" \
    --tables data/raw/epicenter/santa_clara --residents data/raw/census/pep \
    --out output/hospital --pdf
# electric bicycles against other bicycles, all of California
uv run python -m bike_safety_ca.hospital.ebike \
    --tables data/raw/epicenter/santa_clara --residents data/raw/census/pep \
    --out output/hospital --pdf
# all of California by age, sex, e-bike or not, and motor vehicle involved or not
uv run python -m bike_safety_ca.hospital.profile \
    --tables data/raw/epicenter/santa_clara --residents data/raw/census/pep \
    --out output/hospital --pdf
```

The statewide profile gives visits and admissions per 100,000 residents by age
and sex (each visit counted once), how often a motor vehicle was involved
(EpiCenter's "MVT-Pedal Cyclist" mechanism) by age and sex, the e-bike share
and the motor-vehicle share for e-bikes and other bicycles, and the share
admitted, each as a chart with its table in the appendix. The charts add a
95% interval for chance to the range hidden counts allow. Once the two
`*_state_trend_*` tables are pulled it adds trends over 2016–2024: rates by
year for four broad age groups, the motor-vehicle share by year, and the
e-bike share from 2023; without them it leaves the trends out. Its splits by
cause or mechanism count a visit once under each cause it is coded with, so
they are shares of coded injuries.

Use one folder per county; the downloader refuses to mix two. `--pdf` needs
Google Chrome or Chromium. The pull drives the site one table at a time. By
default it pulls only the twenty tables the three reports read; `--all` pulls the
full set (81 tables, much slower), and `--only` names tables to pull
again, such as `--only ed_total_age_groups`.

The pull needs Playwright, which is not a project dependency, and a browser it
can drive. Without `--with playwright` it stops with "No module named
'playwright'". Playwright then looks for its own Chromium; on a machine
without it, either point the downloader at an installed Chrome or install
Playwright's browser once (about 150 MB):

```bash
# use the Chrome already installed (find it with: command -v google-chrome)
EPICENTER_CHROMIUM=/usr/bin/google-chrome uv run --with playwright \
    python -m bike_safety_ca.hospital.epicenter --county "Santa Clara" \
    --out data/raw/epicenter/santa_clara
# or, once per machine, Playwright's own Chromium
uv run --with playwright playwright install chromium
```

### A county's profile

The statewide profile also runs for one county. `--profile` pulls the
profile's tables for that county alone, under the same file names, so they
need a folder of their own; `--county` then uses that county's residents and
names it in the title and the file (`hospital_profile_santa_clara.md`). The
profile refuses tables pulled for a different place, so statewide counts are
never divided by one county's residents. County counts are small, and more of
them are hidden.

```bash
EPICENTER_CHROMIUM=/usr/bin/google-chrome uv run --with playwright \
    python -m bike_safety_ca.hospital.epicenter --county "Santa Clara" \
    --profile --out data/raw/epicenter/santa_clara_profile
uv run python -m bike_safety_ca.hospital.profile --county "Santa Clara" \
    --tables data/raw/epicenter/santa_clara_profile \
    --residents data/raw/census/pep --out output/hospital --pdf
```

Several counties can be pulled after a single "I Agree". Name them after
`--county` (or give `all` for every county) and use `--into` instead of
`--out`: each county goes into a folder of its own inside it, named like
`santa_clara_profile`. The counties are pulled largest first, by residents in
the latest year of the Census files `population` saves (`--residents`, by
default `data/raw/census/pep`). A profile pull takes about ten minutes a
county, so all 58 take most of a day; leave the window alone throughout.

Stopping is safe at any point, by Ctrl-C, closing the window or EpiCenter
ending the session: each table is saved whole before the next is asked for,
and the run ends by saying which counties are finished and which are not.
Start the same command again (and agree again) to carry on: every table
already saved intact is skipped, so a county stopped partway goes on from its
next table.

```bash
EPICENTER_CHROMIUM=/usr/bin/google-chrome uv run --with playwright \
    python -m bike_safety_ca.hospital.epicenter --county Alameda "San Mateo" \
    --profile --into data/raw/epicenter
```

A hidden count is never worked out from totals or other cells. It enters
every calculation as "a whole number from 1 to 10", and the result is given
as a range. The one exception is a total stated as exact, such as the yearly
visits for children or adults: if any cell in it is hidden, the report stops
rather than count the blank as zero. Where printing a group's count would let a reader subtract their
way to a hidden one, the report leaves that group out
(`report.withheld`). `docs/county_rates_method.md` gives the method, including
how all 58 counties would be compared without taking a small county's figure
at face value. That comparison (`rates.fit_prior`) is written and tested on
made-up counties, but no command pulls every county's tables yet.

To see what a report looks like before pulling anything, `uv run python -m
bike_safety_ca.hospital.sample --out output/hospital_sample --pdf` runs the
report on made-up counts for an invented county (`docs/demo/hospital_sample.pdf`).

Every table and chart the reports print carries the credit: *Source:
California Department of Public Health, EpiCenter – California Injury Data
Online. Residents: U.S. Census Bureau, Population Estimates Program.*

## The public site

`site/cities.yaml` lists the cities the public site shows, each with its
county and the output folder its page is made from, plus the county and
state hospital reports. A city's `config:` names its city config: the page
then offers each framing in its `prints:` as a PDF, in that order, labelled
by the intersection a framing names (without one, the opening view and any
`corner-N`). Build it into `output/site/` with:

```bash
uv run python -m bike_safety_ca.site --config site/cities.yaml --out output/site
```

`make site` runs the same command.

To add a city, follow `docs/adding_a_city.md`: `make city` fits its ranking,
writes its report and prints the figures its entry here needs.

It writes a home page (cities by county), a page per city (crash counts,
the crash map with a picture of it, the five corners with more crashes than
similar intersections and the model's top five, at the top of the page, each with
a map whose pins carry the list's numbers and a closed "Show ranks" fold
(the crash map's stand-out corners 6 to 10, risky ranks 6 to 20), the changed
corners still watched, routes from
walkbike-routes where an export exists, links to the hospital pages, the
PDFs), a page per county with a hospital report, a state page and a credits
page. Files are copied by name only (a city's crash map and PDFs, the
hospital reports' pages and PDFs, and the map a walkbike-routes `site.json`
names), never whole folders; the one folder copied is the repository's own
`site/images/`, pictures only. The build then fails if a page links to a file
the site lacks, a file is over 25 MB (Cloudflare Pages' limit), or a page
lacks its data credits. It replaces `output/site/` only if it made it.
`--no-thumbnails` skips the map screenshots, which need Chrome.

The build also writes `404.html`, the page shown for an address the site
lacks. Without one, Cloudflare Pages answers every unknown address with the
home page.

### The site's mark and contact address

The mark is `src/bike_safety_ca/site/logo.svg`. Every page's bar shows it
beside "Home", and the pages the build writes name it as their icon. Two
renderings of it sit beside it and are copied to the site's root:
`favicon.ico` (16, 32 and 48 pixels), which a browser asks for on a page that
names no icon, such as a copied map, and `apple-touch-icon.png` (180 pixels,
on white), which a phone uses for a home-screen shortcut. After changing the
mark, render both again from it.

Each kind of content has a small picture, drawn in `ICONS_BY_SECTION` in
`site/build.py`: hospital injuries (a solid cross), the crash map (a pin),
risky intersections (a crossroads) and walking and cycling routes (a path
between two points). A city page shows them on the buttons that jump to its
sections and beside each section's heading; the home page shows them on each
city's links and beside the hospital reports. The cross takes the site's
green: a red cross on white is the Red Cross's emblem and is not used.

The home page also shows small pictures of each city's maps at the right of
its line: the crash map, then the map of its first walking and cycling routes
study, each a link to that part of the city's page. The build photographs
each map with everything else on its page hidden (`small_map` in
`site/build.py`) and saves it as `crash-map-small.webp` or `map-small.webp`,
144 by 108 pixels and a few kilobytes. The pictures on a city's page are made
the same way, 900 by 600 pixels (`crash-map.webp`, and `map.webp` for each
routes study): the map alone, as it opens, in tens of kilobytes. With no
browser installed, or with `--no-thumbnails`, the pages have the links alone.

A county with more than six cities (`MANY_CITIES`) lists them in two columns:
each link is its picture alone, the line of crash counts is left out, the map
pictures are smaller, and one key above the counties says what the pictures
stand for.

The links and map pictures on the home page, and the buttons at the top of a
city's page, each carry a sentence on what they open, shown when the pointer
rests on them (`_hint` in `site/build.py`). A touch screen does not show it,
so it only adds to the link's name and never holds anything a reader needs.

`site/experimental.yaml` holds the words of the Experimental page
(`experimental/index.html`): the draft maps of places outside California, what
each needs, open questions about data rights, and candidates for new maps. When
the file is there the build writes the page, and a line at the top of the home page
points to it, as maps once one is linked and as places we are exploring until then. A map
is linked only once its entry has a `link` to a public page, or a `folder` under `--root` with
its `crash-map.html` and `crash-map-walking.html`. The build copies a folder's two maps to
`experimental/<name>/` and stops if one has no experimental header, so a `folder` makes the
map public with the next publish. Build those maps with `offline=True`. Local questions are folded; questions about rights follow the maps.

`site/how-to.md` is the guide to using the site, written for the people who
use it and not for people who build it. When the file is there the build
renders it as `how-to/index.html`, every page's bar links it ("How to use"),
the maps and hospital reports included, and the home page points to it under
its opening words. It names the maps' controls as they are labelled, so a
change to a label on a map needs a look at the guide.

The guide's pictures are in `site/images/how-to/`. The build copies the
pictures under `site/images/` (`.png`, `.jpg`, `.jpeg`, `.svg` and `.webp`
files, nothing else) to `images/` in the site, and a page one folder down,
such as the guide or a methods page, names one as `../images/...`. The
pictures are of the demo city, so their streets are real and every crash,
count and rank in them is made up; each picture says so. Retake them after
the city page or the crash map changes:

```bash
uv run --locked python scripts/guide_screenshots.py
```

It needs Chrome or Chromium. It also retakes the README's two pictures of the
demo map in `docs/demo/`, which is rebuilt first when the map has changed. It
builds the demo city's tables, rankings, crash
maps and a one-city site in a temporary folder, with walking on
(`walking: true` in its copy of the demo's config, which adds made-up
pedestrian crashes), photographs them, and prints
the corner and the figures the guide quotes from the pictures, to check
against the guide's words. The route maps' own guide, with its pictures, is
walkbike-routes' `docs/using-the-maps.md`; the two are written the same way
(the idea first, then a picture, then the steps and what the picture shows;
every control in bold), and a change of style in one needs the other.

When a routes export ships that guide (`files.guide` in its `site.json`),
the build publishes it from the newest such export as `how-to/maps.html`,
under the site's own guide, with its pictures beside it at the addresses it
names (`how-to/images/guide/...`). The city page's routes section links it.
Wherever walkbike-routes links its methods pages or this guide on GitHub (in
its methods pages, in its guide, in `site/how-to.md`, and in each copied
map's "How to use this map" and method links, `docs` in the map's data
block) the link goes to the site's copy instead, when the site has one.
Each map's Destination menu (`pages` in its data block) is pointed at the
names the site gives the study's maps; a menu entry for a map the site lacks
stops the build, as do two destinations whose ids would publish under one
file name. A map that keeps its crash layers (`crash_layers` in
`site.json`) is copied as exported; their credits are among the study's
credits on the credits page.

`contact:` in `site/cities.yaml` is shown at the foot of every page the build
writes. An email address becomes a link to write to it, after "Questions or
corrections:"; any other text is shown as it is.

### The check on each crash map

The build stops when a city's crash map and its summary count different
bike crashes in the city. A map made without the city's own tables
(`report map` with no `--processed` and `--crashes`) still names the city and
still opens, but holds another area's crashes; this is how it is caught. The
two counts may differ by ten crashes, or by a twentieth of the summary's count
if that is more: the map also holds the few crashes recorded just outside the
city's outline at an intersection inside it. A map with none of the city's
crashes always stops the build. A count that is wrong by less than the
allowance is not caught.

### Keeping it out of search results

Until `site/cities.yaml` says `public: true`, the build adds a `_headers`
file. Cloudflare Pages reads it and sends `X-Robots-Tag: noindex` with every
file, the copied maps and PDFs included, so search engines list none of the
site. That does not stop anyone who has the address from reading it; for that
see "Private preview" in `plans/site.md`. Other hosts ignore the file.

### One address for each page

The same files are served at more than one name: the site's own domain, its
`www` name, and the `pages.dev` address Cloudflare gives the project. Once
search engines may index the site, they would list those as separate copies.

With `url:` set in `site/cities.yaml` (the address with no path, such as
`https://example.org`), the build adds a canonical link to the head of every
page, the copied maps and reports included, naming that page's address under
`url`. Search engines then list that one address. The addresses are the ones
Cloudflare Pages serves: `ca/los-altos/index.html` is `/ca/los-altos/`, and
`ca/los-altos/crash-map.html` is `/ca/los-altos/crash-map`. The "page not found"
page gets no link, because it is served at any address. A page that already
has a canonical link stops the build.

Every page with the site's bar, the maps and the decks included, has a Share
button (`site/share.py`). On a phone with a share sheet it opens the sheet;
elsewhere it opens a menu with the page's link to copy, a link to email it,
and a QR code of the page's address. The QR code is drawn when the site is
built, from the address under `url` (a build without `url` has none), so the
page fetches nothing from another site. The link and the email take the
address in the browser, so a map shared from the menu keeps its view. The
button is hidden in print. A city's reports (`<city>/report/`, made only by a
local build with `--reports`) are private, so they have no Share button, no
canonical link and no address on the site: the code printed on them opens the
city's page.

Each corner a city page lists, on its two biking lists or its walking list, also has
one page of its own for both at a short address, `<city>/corner/<streets>/` (for example
`palo-alto/corner/colorado-avenue-middlefield-road/`), made by
`site/corner_pages.py`. It is the link to send someone about one intersection.
It says what the city page says about the corner, with its place on each
list and buttons that open it on the biking and walking maps, and holds no crash
record beyond the drawings and timelines the maps show. A walking corner listed on
just two crashes gets no page: its name opens the walking map.

A page also has these parts, each only where there is something to say
(`site/corner_parts.py`):

- **What its crashes share**, with how common that is at the city's other
  intersections in the same years, and whether it is well above that (Fisher's exact
  test on every pattern with enough crashes to show, with Benjamini and Hochberg's
  correction at 10% for how many a city's pages look at; a guide to what stands out, not
  a guarantee).
- **The violation police recorded most** (biking; `site/violations.py`), at most one,
  with who committed it. Crashes that also involved a driver (a parked vehicle counts
  only when it is at fault, as for an opened door) are grouped by recorded
  cause and side at fault, a driver or a cyclist, on the same terms. The largest group is
  said that has at least 4 crashes and a chance under 1% (one-sided binomial test) of so
  many at its share at the city's other intersections. Causes that name no violation, and
  crashes with nobody or both sides at fault, are never said. On signals and signs it
  takes the place of "Someone ran a light or stop sign". A page off the biking lists has
  it too. What is said of one corner's violation, with its source, is in
  `site/violation_notes.json`.
- **Whether it has a traffic signal**, said only where that changes what is worth looking
  at. `python -m bike_safety_ca.site.signals` writes the street map's answers to
  `site/signals.json`, which is under OpenStreetMap's license (ODbL), and those of the
  cities' own lists we may use to `site/signal_lists.json`, with each list's terms. Keep
  the two apart: they are put together only as a page is written. "No traffic signal" needs
  both to say so and the list to be marked `complete`, which none is yet. Where they
  differ, or a corner is under `leave_out`, the page says nothing and its suggestions stay
  general. The police field
  for a working traffic control is not used. Walking pages also say that the driver was
  going straight, only where that is at least 1.25 times its share at the city's other
  intersections, as it is about half of the crashes everywhere.
- **The estimate**: the crashes on record beside what the model expects at a similar
  intersection.
- **How the crashes happened**: for biking, the crash map's own collision diagrams,
  and for walking, the movements police recorded. The build takes the diagrams from the
  city's crash map with one run of headless Chrome (`site/corner_drawings.py`) and keeps
  no copy. With no browser it warns, and the pages go without them.
- **In the city's plan**: what the plan proposes there, with the page or row. A plan's
  saved items are every place it names, so residents' comments, finished projects and
  lists of barriers are left out (`plan_items.proposed`, by the heading each was read
  under, or `config/plans/plan_corrections.yaml` where the heading misleads), as is an
  item that only names the street.
- **Routes** through it in the city's route studies, with links to the route maps.
- **The streets around it**: a small drawing, and the other listed corners on the same
  streets.
- **Send an update**: an email link, with the corner and the city filled in, for a
  change that has been made or planned there (`site/change_tips.py`).

A corner whose streets have no names gets no page. Where the city's ranking
has more than one corner with the same streets, each such address ends in a
short tag for the corner's place, so it keeps naming the same corner however
the ranks change. The city page's tables link to
each corner's page under its name.

A city page's Share menu also offers "Share this page with city staff": a
short, plain message to edit in the sender's own email app, under the subject
"A bike safety map of <city> that may be useful". It says what the page shows
(the comparison with similar intersections and children's school routes only where
the page has them), gives its link,
gives an address for corrections, and
thanks staff for their work. It names no corner and asks for nothing. The
wording is in `share.CITY_LETTER` and `share.CITY_SUBJECT`, to edit in one
place. The page carries it in `<meta name="share-letter">` and
`<meta name="share-letter-subject">` tags in its head, which `share.fill`
reads; a page without them has no such item. The city page also shows the
same draft as a small link in its text (`share.STAFF_SLOT`), since on a
phone Share opens the phone's own share sheet instead of the menu. A corner's
own page has no such message: one about a single corner can read as a
complaint.

### What could help in a city

A city's page is in this order: what could help, the stand-out intersections for walking and
for biking, the risky intersections, the crash map, streets, routes, changed corners, hospital
figures and what to take to a meeting. Walking comes before biking, in the lists and in "What
could help", where more of its crashes than of the bike ones killed or seriously hurt someone
(`build.walking_leads`). An intersection on more than one list says so once.

"What could help" says which changes to streets the crash patterns point to, the action first and
the evidence after (`site/what_helps.py`, which chooses, orders and words the lines), at most
three for biking and three for walking. Below them are the intersections the crash map marks
for one kind of crash. The counts (`site/patterns.py`) come from the crash maps: crashes in the
city itself, in the years its corners are ranked on, at intersections and between them.

- **What is compared**: drivers turning, of the crashes of one driver and one person where the
  report says how the driver was moving; drivers going straight, and crashes after dark, among
  those that killed or seriously hurt someone; and each violation with who committed it, of the
  crashes with a driver.
- **A typical city** is the median of the other cities' shares, each on at least 20
  crashes and over at least 5 cities.
- **What stands out**: a share on at least 10 crashes, at least 5 points and a quarter
  above the typical one, with a chance under 1 in 1,000 (one-sided binomial test) of so
  many at the typical share. Some 850 shares are looked at, so less than one line is
  expected by luck.
- **What is common**: darkness or a driver's movement in 40% or more of the crashes it is
  measured on, said even where that is typical. A violation is said only where it stands out.
- **Order**: what stands out first, then what is only common. In each, the pattern in the most
  crashes that killed or seriously hurt someone is first, then the one in the most crashes.
- **What a line says**: the typical city's share only where the pattern stands out. A line that
  is only common gives how many of the crashes have it (and says so where some reports leave it out), and the fold says why it has no
  comparison. Patterns with the same answer make one line, and one that no
  change to a street answers is not said.
- **Intersections**: the crash map's one-kind marks (`report.kinds`), each counted as its own
  page counts: of the crashes with one other vehicle whose movement is on record. The map counts
  only crashes whose kind it can name, falls among them, so its figures can differ.
- **What is left out**: pedestrians' violations; a driver "not yielding to a pedestrian" in
  a bike crash, which is how some departments code a cyclist in a crosswalk; and whether a city
  has done any of this already, such as a head start at its signals, which the records do not
  hold.

The full report and the residents' report have the same section straight after the opening
(`what_helps.report`). The briefing has the first line for biking and for walking
(`what_helps.briefing`), but only where it still prints on two pages with every part it had.

At its end a city's full report has the whole table, said or not: all crashes and the serious ones, with who
police put at fault, hit-and-runs and the three commonest violations of each side. The
hit-and-runs and drivers' ages are not on the maps. They come from `site/city_totals.json`,
counts only, made again with
`python -m bike_safety_ca.checks.city_totals --root <folder with data/ and output/>` when
the crash tables change. Drivers aged 65 or older are said only where at least 75% of the
drivers' ages are on record, beside the drivers not at fault in the city's two-car crashes
at the same hours.

### The tour decks

Each city has a short slide deck at `<city>/deck/` and the site has one of its
own at `deck/`, for introducing the site to someone (`site/deck.py`). The build
writes them all, with nothing kept by hand. A deck is a tour of the tools: it
does not name the printable reports, and says how to read the maps rather than
what to build.

Where a city has its walking map, its deck shows walking beside biking
(`site/deck_both.py`), whichever leads on the city's page first
(`build.walking_leads`). In order, nine slides at most: the cover, both crash
maps with their counts and any warning on missing police reports, the top
stand-out intersections against similar ones, what could help, one or two
intersections up close, the risky intersections, the walking and biking routes,
the county's hospital figures (bike injuries only) and three questions. The
counts are those of the city's page, and the pictures are taken of the city's
own maps in that build. Pedestrian and bike crashes are never added together.
"Which intersections first?" names one of those on the deck's own stand-out
slide: the first inside the city, or else the first, with the city-line note.

The site's deck shows the same slides from several cities.

- **What could help** gives up to three lines of the city page's section, in its
  words (`what_helps.choose`): the first of each list, then the next of the one
  that leads.
- **Up close** gives an intersection's figures as its own page counts them, what
  its crashes have in common and what is worth looking at. The first choice is
  one on both lists whose crashes the biking map draws clearly. Only one with
  something worth looking at is shown, inside the city where there is one.

A city short of something shows less, rather than something else:

- too few pedestrian crashes at intersections to rank them: the stand-out and
  risky slides say so beside the biking side, and the one up close is a biking
  one;
- fewer than three stand-out intersections: fewer bars;
- no intersection on both lists to show: one of each list, side by side, or of
  one list alone;
- no clear drawing of the crashes up close: their share as a bar;
- nothing that could help: no such slide, and the second question is what the
  crashes have in common;
- no route study: no routes slide, and the last question is another.

### Redrawing every city

After a change to how the maps or the reports look, `make redraw` makes everything
again and shows what changed. It fits no ranking: each city's folder in
`site/cities.yaml` is copied to one of a new date, and its maps and PDFs are drawn
there from the same ranking, crash tables and routes. Run it in the main checkout, or
in a worktree with `ROOT=<the main checkout>`:

```bash
make redraw                                      # today's date, every city
make redraw DATE=2027-01-05b CITIES="oakland"    # a second one that day, one city
make redraw DATE=2027-01-05b STEPS="page"        # one step of it again
```

| Step | What it does |
| --- | --- |
| `maps` | The new folders, several cities at a time. It never writes over a folder it did not begin. Run again after a failure, it skips the cities already finished |
| `compare` | Stops, naming each city, if the crashes, rankings, lists or data files differ from the old folder's. The PDFs are not compared |
| `config` | Puts the new folders in `site/cities.yaml` |
| `pictures` | Retakes the pictures of the how-to guide, apart from the two of route maps |
| `site` | Builds the public site, with the build's own checks, into `output/redraw_<date>/site` |
| `reports` | Builds the city reports and decks into `output/redraw_<date>/reports_private` |
| `page` | Writes `output/redraw_<date>/before-and-after.html`: up to four cities, each view, three zooms, on a phone and a desktop, and one report's map |

If a difference is meant, name it as `compare` printed it, for a city or for all:
`ALLOW="all:STUDY oakland:changes.csv(new-only)"`. The new `cities.yaml` and pictures
are left in the working tree to review and commit. The command commits, uploads and
publishes nothing. `make preview` and `make publish` refuse to upload a build with
report files in it.

### Where each page is

`place:` in `site/cities.yaml` names the folder every page about a place is
under: with `place: ca`, each city's folder and `county/`, `region/` and `state/`
are under `ca/`, as in `/ca/oakland/crash-map`. The home page, `methods/`,
`how-to/`, `credits/`, the general `deck/` and the shared files stay at the top.
`/ca/` has no page of its own yet and sends a reader to the home page (a 302, so
that browsers do not remember it).

`site/layout.py` alone decides this. The build writes the pages as if places were
at the top, so its code, `published-corners.txt` and the links between two pages of
a city need no prefix. One last step then moves the folders and rewrites the
links that cross between a place and the rest of the site. The checks of links
and credits run after it. Code that writes a whole address asks for it with
`Site.whole`.

The same step puts the site's present name and address in what `output/` holds
from before the move (`forwarding.renamed`). It cannot change a PDF.

### Moving to safercorners.org

The site moves from bikesafetyca.org to safercorners.org, with a new Pages
project beside the old one. The old project is left as it is throughout, so
turning the forwarding off brings the old site back.

1. Create the project: `npx wrangler pages project create safer-corners
   --production-branch main --force`.
2. `make preview PROJECT=safer-corners`, and look at the preview: home, a city
   page, its crash map, a corner page, a route map, both kinds of deck, a county
   page, the search and a missing address, on a phone and on a desktop.
3. `make publish PROJECT=safer-corners`, and look at `safer-corners.pages.dev`.
4. Attach `safercorners.org` to the project (Pages, Custom domains), wait for its
   certificate, and look at it again. Add proxied DNS records for `www` and `us`,
   which the last rule below needs.
5. In each domain's zone, add the redirect rules below (Rules, Redirect Rules,
   Single Redirects), each a dynamic redirect with **Preserve query string** on
   and status **302**. Open a few old links: a city, a corner page, a map with
   `?view=` and a `#` place, a methods page, and `/`. Browsers carry the part
   after `#` themselves.
6. After a week with nothing wrong, change the status to **301**.

**To go back**, turn off the two rules in the bikesafetyca.org zone: the old project
answers again at once. Do it while the status is 302, as browsers remember a 301.

In the bikesafetyca.org zone, in this order, then in the safercorners.org zone. Each
is the expression, then the target. They are written by `site/forwarding.py`, which
a test compares with this page, so change them there:

- **Old name: same path**

  ```text
  (http.host in {"bikesafetyca.org" "www.bikesafetyca.org"} and (http.request.uri.path in {"/" "/sitemap.xml" "/robots.txt"} or starts_with(http.request.uri.path, "/methods") or starts_with(http.request.uri.path, "/how-to") or starts_with(http.request.uri.path, "/credits") or starts_with(http.request.uri.path, "/deck") or starts_with(http.request.uri.path, "/images")))
  ```

  ```text
  concat("https://safercorners.org", http.request.uri.path)
  ```

- **Old name: places**

  ```text
  (http.host in {"bikesafetyca.org" "www.bikesafetyca.org"} and not (http.request.uri.path in {"/" "/sitemap.xml" "/robots.txt"} or starts_with(http.request.uri.path, "/methods") or starts_with(http.request.uri.path, "/how-to") or starts_with(http.request.uri.path, "/credits") or starts_with(http.request.uri.path, "/deck") or starts_with(http.request.uri.path, "/images")))
  ```

  ```text
  concat("https://safercorners.org/ca", http.request.uri.path)
  ```

- **New site's other names**

  ```text
  (http.host in {"www.safercorners.org" "us.safercorners.org"})
  ```

  ```text
  concat("https://safercorners.org", http.request.uri.path)
  ```

### Uploading it to Cloudflare Pages

The site is built and uploaded from a laptop, never in CI, because the crash
records are not in the repository. Once, signed in to Cloudflare:

```bash
npx wrangler login
npx wrangler pages project create <name> --production-branch main --force
```

`--force` is needed since wrangler 4.170 (December 2026): without it the
command hands a new project to Cloudflare Workers and fails for want of a
Workers configuration. Workers would serve the same folder, but it accepts a
custom domain only when the domain's DNS is at Cloudflare; Pages accepts a
CNAME from another DNS host. The flag is for creating the project only.

Then, from the checkout that holds `output/`:

```bash
make preview PROJECT=<name>   # rebuild, check, copy, upload to preview.<name>.pages.dev
make publish PROJECT=<name>   # rebuild, check, copy, upload to <name>.pages.dev
```

Both rebuild first, so a site that fails its checks is never uploaded. They
name the branch themselves: left to itself, wrangler takes the git branch
checked out, and an upload from any branch but the project's production branch
is a preview. Cloudflare sends `noindex` with every preview address whatever
the build says.

A new project's addresses refuse connections for a minute or two after the
first upload, until their certificate is issued.

What is uploaded is a copy of the build, `output/site_upload/`, that
`python -m bike_safety_ca.site.upload output/site output/site_upload` makes. To
upload by hand, make it first and upload it, not the build: the build works
too, but slower. Two things differ in it:

- Cloudflare redirects `page.html` to `page` and `folder/index.html` to
  `folder/`. The build's links name the files, so that it opens from any web
  server; the copy's links name the addresses Cloudflare serves, so a reader
  does not wait for a redirect at each one.
- Cloudflare has browsers ask on every page whether each file has changed. In
  the copy, the style sheet, scripts, font and logo are also there under names
  made from their contents (`style.1a2b3c4d5e6f.css`), the pages use those
  names, and `_headers` lets browsers keep them for a year. A changed file gets
  a new name, so nobody is left with an old one.

To check the live site against what was uploaded, compare it with the copy.

The hospital reports keep the page they print as `<name>.html` beside the
PDF; the site shows it. A report printed before that has only its Markdown,
and the site page made from it points to the PDF for its charts: running the
report again with `--pdf` writes the page, and the charts are then on the
site.

The site build gives each report page the site's bar, title, icon and footer
and a link to its PDF under the heading, none of which is printed. On screen
the charts take the column's width. On a phone a chart of two panels is shown
as its panels one under the other, and a chart of one panel or a table too
wide for the screen scrolls sideways in its own box. The stored page is not
changed, so a report need not be made again for any of this.

## City action reports: the facts file

A city's action report (in progress; plans/city-reports.md) is written from one
file of facts, so its text can only repeat figures the data gives:

```bash
uv run python -m bike_safety_ca.actions los-altos mountain-view \
    --root ../bike-safety-ca --out output/reports
```

It reads what the site build reads for each city in `site/cities.yaml`: the
stand-out corners from the ranking, the crashes at each from the city's crash
map, and the city's walkbike-routes studies (each destination's routes under
its mode's first route model, from the run folder beside each export's
`site/`). It writes `output/reports/<city>/facts.json`: the corners in order,
their crash counts, the schools whose routes pass within 30 m, the study's
priority places there, what the corners' crashes share, the next steps from a
fixed menu, and every figure under an id such as `corner.3.injury_crashes`
with its words. A listed corner named in `config/streets/changes.yaml`, a
hand-kept list of street redesigns with their public sources, also gets its
crashes counted before, between and after the changes (`recent_redesigns`, a
list with a record for each such corner), with a caution that a few crashes
cannot show a change in the rate. Each crash from the first change on is listed
on its own (`since`): its month, severity and kind, nothing more. These counts stay in `facts.json` for checks: the report shows only what was
changed and when (since 2026-12-18).
A planned change's crashes are split at its planned `month`; `likely_done_by`,
where the sources suggest when it was done, is kept with it and sets the end of
the change's mark on the crash map.
An item of that file with `notes` in place of `changes` is context for a corner
with no dated change to count around (painted lanes only, say, or a project
planned but not funded): each note is a sentence with its public source, shown
on the corner's card (`street_notes`), and nothing is counted. The rules for choosing and ordering corners
are in the module's docstring (`src/bike_safety_ca/actions/facts.py`). Corners are compared within
the city only. Every report (the staff report, the briefing, the residents' report
and the findings deck) lists the stronger corners in the site's order, by the
model's extra crashes, as the city page, the crash map and the tour deck do. A
serious or fatal crash is said at its corner but does not move it up (since
2026-12-19; from 2026-12-09 each one had added 1 to a corner's score in the
reports). Nearby corners on one street are still grouped into one place. The file holds counts for single corners, like the crash map:
read it before passing it on.

Corners that also stand out but rest on two crashes or fewer, however serious,
come after the stronger ones among the same numbered places, in the site's order
(since 2026-12-20; before then the reports listed up to five of them apart, as
places to watch). The site numbers every stand-out corner once, 1 to N with no
gap, the same on the crash map, the city page, the corner pages, the printed
list and the reports (`corner_states.ORDER["few"]` for the two-crash corners):
the stronger corners, then two-crash corners on modeled routes to school used
by 50 or more students a day, then the other two-crash corners; in each of
those two groups, any with a serious or fatal crash first, then the most
students, then the most extra crashes. Each such place says "Only 2 crashes:
too few to be sure" (and "One was serious" where one was) as a tag beside its
counts on its card, on its slide and in its row of the residents' counts file
(`caveat`); a short lead-in inside the list comes before the first of them, and
the report's opening says how many of its places rest on so few crashes. The
full report
still lists 25 places at most and the briefing 10, so where the stronger
corners fill the list (Berkeley, Oakland, San Francisco) the two-crash corners
are counted under the list, not named. One with at least as many modeled trips
as half of the city's stand-out corners is marked as heavily used.

Each report opens with one table of its places (since 2026-12-22): number,
name, crashes, students a day on modeled school routes, the city plan's page
and a first step. The first step is the first of the place's assigned steps in
the fixed order of `site.city_report.FIRST_STEPS`. Where more than half of a
report's places would start with the police reports of serious or fatal
crashes, that step is said once above the table, and the table and entries
show each place's next step instead (`shown_step`). In the briefing the table
stands in place of the places' cards, which leave no room for both on two
pages. A city set to `hold_brief_details` has no plan column there while its
plan pages are checked. Crashes are drawn one dot each, red for serious or
fatal. Where any single intersection in the report has more than 20
(`site.crash_scale.DOTS_TO`), the whole report uses bars on one scale instead.

A place's entry keeps its counts and their caution, a busy school route, the
plan's pages, dated changes and the first step in view. The rest is a "More
about this place" fold, as are the method, most of the limits and each route
study's findings past the first two. Paper prints every fold open. On a phone
the full report's table leaves out the students and plan columns. The
briefing's table uses short first steps (`SHORT_STEPS`) with a key, and its
parts give way in the order of `site.city_report.FILL`, last first.

A corner's modeled trips are the most people whose routes to one destination,
in one mode, pass through it. A route study models the same people once
walking and once cycling, and a home near several destinations once for each,
so the modes are never added, nor destinations whose homes overlap. The
exception is a study's `nearest` group, such as its BART stations, where each
home goes to its nearest member: those destinations add up (once the study's
site export names the group). The count is a floor that counts nobody twice.
School counts work the same way: the schools add up, since their attendance
areas hold different homes, and the larger mode is the count, so 50 or more
students in one mode marks a heavy children's route.

So that a report never implies a corner lacks a crosswalk or bike lane that is
there, the facts say what OpenStreetMap already shows at each listed corner,
within 30 m: a traffic signal or all-way stop, marked
crosswalks (or crossings at a signal whose markings the map does not give),
bike lanes, shared-lane markings and bike paths. They give no counts, because
one crosswalk is often mapped as several crossings. These come from
`osm_facilities.json` in the city's output folder, cut from a regional extract
in one pass for several cities (about ten minutes for Northern California); it
needs `uv sync --extra extract`:

```bash
uv run --locked python -m bike_safety_ca.actions.facilities los-altos mountain-view \
  --extract /data/osm/geofabrik/norcal-261115.osm.pbf
```

Without that file the facts and the report leave this out. The report gives the
map's date and says the map can be incomplete.

From the city's route studies, the facts also hold, at each listed corner, the
study's priority places and barrier changes within 30 m,
and city-wide (`route_findings`) each study's first priority crossing and
street for walking and for cycling, in its own order, with the change of each
kind that helps the most people. The barrier screen is read from the data the study's route map page
carries, since the export's `site.json` does not list it; without that page the
barriers are left out. Where a study points to a crossing that OpenStreetMap
already maps (a crosswalk where the study says none is mapped, or a signal it
would add), the report says so and asks for a check on site. It then leaves out
the study's "no marked crosswalk" and keeps its other reasons (traffic, lanes to
cross), which are what still make the crossing hard: the study reads only the
junction's own map node, so it misses a crosswalk mapped a few metres along the
road.

Beside the stand-out corners, the facts hold the model's five riskiest
intersections in the city (`modelled_risk`, the crash map's risky intersections
view), each with its expected figure and whether the report lists it. The report
sets the two lists apart: the risky intersections are mostly busy corners, while
a stand-out corner has more crashes than the model expects for a corner like it,
which can point to its layout. It links to the model's methods page.

The report leaves out the route studies' own tags for places (C1, S1): they mean
nothing off the study's map, and each place's link opens the map there.

The report's links are full `https://safercorners.org` addresses, so they work
in a saved PDF. On paper the one address printed is the city's crash map with
its stand-out corners shown (`crash-map.html?view=unusual`). A link to one
corner, in the report, the briefing, the residents' version or the findings
slides, opens the map on that corner's recorded crashes with their collision
diagrams drawn (`crash-map.html?corner=<lat>,<lon>`), as the corner pages do.
A corridor's link opens on its first corner the same way: its corners
together fit only at a zoom too far out for the diagrams.

The site build turns the facts into a printable report at
`<city>/report/`, for a city whose entry in `site/cities.yaml` says
`report: true`, and only when the build is run with `--reports`:

```bash
uv run --locked python -m bike_safety_ca.site --root . --out output/site --reports
```

The page holds nothing the facts file does not: each figure in its words, a
picture of the crash map at each listed place, children's routes to school (for a city with a route study), the shared patterns, the next
steps and the limits. The check against the city's plan stays off it.

`python -m bike_safety_ca.actions.plan_check FACTS ITEMS --ranking CSV` is an
internal check, not published: it tags each listed corner as in, near or not in
the city's own plan, from the plan's items as `plan_items extract` read them
(`data/plans/<city>_plan_items.json`, below), and lists the plan's high-priority
items that no listed corner is near. Each corner's nearest item carries its page
in the plan, which the report's plan references link to.

### The plan's items, read once by a model

The hand-made tables miss things: the Los Altos one left out the plan's
walkway table (Table 17), so a corner on a planned walkway read as not in the
plan. `bike_safety_ca.plan_items` replaces them in two stages, also internal.

Stage 1 reads a plan PDF once with a model (Claude Opus) and costs money. It
is never run by `make site` or a report build:

```bash
uv run --locked python -m bike_safety_ca.plan_items extract los-altos --root /path/to/main/checkout
```

The PDF and its address come from the city's `pdf` and `url` in
`config/plans/plan_sources.yaml`. The model lists every item tied to a place,
from every table and list: projects, spot improvements, bikeways, walkways
and sidewalk gaps, Safe Routes to School items, and problem spots residents
named. Each item says what it is (a project, a resident's words, finished work, a
problem or something else), and one that does not is dropped: reports and corner
pages call only a project the city's plan. Of a place the plan names in another
way alone, a report says that the plan mentions it, but not among the projects it
proposes; a corner page says nothing of the plan. Items saved
before 2026-12-27 do not say, and are judged by the heading they were read under
(`plan_items.proposed`). Where that misleads, `config/plans/plan_corrections.yaml` says
what a list, or some of its rows, is: a network index has streets it leaves as they
are, an appendix can be another group's, and a review tells of other plans. Read two
pages of a new plan's every list before its items are used. Each item has its street and limits as written, its kind (spot,
segment or area), who it serves (bike, walk or both), priority, cost, status,
PDF page, table and a quote of 5 to 30 words. Every quote is checked against
the text of the page it cites; an item whose quote is not there goes to
`dropped` with the reason, never into `items`. The result is
`data/plans/<city id, underscores>_plan_items.json`, with the PDF's SHA-256,
the model, the date, and the tokens and dollars spent. A long plan is asked
about a page range at a time, with the plan's text cached between calls; an
answer cut off at the token limit fails the run.

The command first prints an estimate (about four characters a token; $4 per
million input tokens, $5 to write the cache, $20 per million output) and sends
nothing without `--yes`. A PDF whose items file already has its SHA-256 is not
read again unless `--force`.

Stage 2 is free and needs no model:

```bash
uv run --locked python -m bike_safety_ca.plan_items match output/reports/los-altos/facts.json \
    --ranking output/<city>_<date>/ranking/intersection_ranking.csv \
    --items data/plans/los_altos_plan_items.json
```

It places each item as the plan check places a row (a spot where its street
meets `cross_a`, a segment along its street from `cross_a` to `cross_b`,
streets matched by `road_key`) and writes `plan_match.json` and
`plan_match.md` beside the facts: for each corner and route-study finding, the items in it (within 50 m) or near it (150 m), with
type and PDF page. A match on walking items alone is labelled walking only.
An item whose limits cannot be placed ("city limit", "N of Covington Rd", an
unnamed end) is not guessed: it is listed as needing a human look for every
finding on its street.

### Editing the written passages

For now a city report's pages use the template's own words and this edits
file only: the AI writer's drafts (`make narrative`) stay off the pages
(`WRITER` in `actions/report_edits.py`). The template opens with what the
listed corners are and why they matter: their crashes against the typical
count for corners like them, the ones on routes many children take to
school, the largest shared pattern and how many places rest on only two
crashes or fewer.

The written passages of a city report can be replaced by your own words, part
by part, in `config/report_edits/<city id>.yaml` (`los-altos.yaml`). Each
top-level key is the part it replaces: `summary`, `routes`, `patterns` or
`next_steps` (a paragraph, given as `sentences`), or one line, `corner.3`
(given as `text`):

```yaml
corner.2:
  text: "{corner.2} had {corner.2.bike_crashes}, against {corner.2.typical_crashes}."
summary:
  sentences:
    - "{corner.2} is on a route the city marks for children."
  facts: [corner.2.heavy_school_route]
```

Write numbers, years and place names as slots, the fact ids from `facts.json`
in braces, exactly as the writer does: the page fills each one in from the
facts with what it counts ("5 police-recorded bike crashes"), so the numbers
stay right when the facts are rebuilt. `facts` lists any other fact the part
uses (a next step, a plan, a heavy children's route); in a paragraph, a fact
that belongs to a place goes to the sentences that name that place's slot, and
a sentence can carry its own, written as `- text: "…"` with `facts: […]`.

Every edit goes through the same checks as the writer's text. One the checker
refuses is left out, with its reasons printed while the site builds, and the
writer's text (or the template's) is used instead. To use it anyway, add
`keep_anyway: true`; the build still prints the reasons. A slot that is not in
the facts is never kept.

Running the writer again never touches this file. To record that you have
read your edits against the current facts:

```bash
uv run --locked python -m bike_safety_ca.actions.report_edits check output/reports/los-altos
uv run --locked python -m bike_safety_ca.actions.report_edits stamp output/reports/los-altos
```

`stamp` writes `edits_checked.json` beside the facts. When a fact an edit uses
changes later, the build says which edit, which fact, and its old and new
value, so you can read the wording again and stamp once more.

## Crash records

This repository holds no crash, party or victim record tables, and its tests
use made-up data. Everything built from real records is written under `data/`
or `output/`, which git ignores. Get records from the sources rather than
from a copy, so they are current.

[Data usage rights](data_rights.md) lists every source, and what to check before
adding a place elsewhere. The two sources of crash records and their terms, as
published in November 2026:

- **TIMS** ([terms of use](https://tims.berkeley.edu/about.php#terms)). The
  terms say nothing about passing data on or publishing results built from
  it. They ask that any published work or website using TIMS data credit it
  as: *Transportation Injury Mapping System (TIMS), Safe Transportation
  Research and Education Center, University of California, Berkeley.* They
  also say the data is provided as is and is not an official record, and
  that it may not be used in connection with pending litigation it relates
  to.
- **CCRS** ([data.ca.gov dataset `ccrs`](https://data.ca.gov/dataset/ccrs)),
  published by the California Highway Patrol. The portal labels it "Other
  (Public Domain)" with "No restrictions on public use" and asks for no
  credit. Crediting it as *California Crash Reporting System (CCRS),
  California Highway Patrol, via data.ca.gov* says where the figures came
  from.

Neither source's terms restricts publishing what is built from these
records: tables of totals, rank scores, the figures in `docs/`, and maps of
single crashes such as the crash map and its PDFs (TIMS maps single crashes
on its own site, and CCRS publishes record-level rows openly). Publish them
with both credits. The limits on how the data may be used, listed below,
still apply.

The original crash reports behind the rows are for the confidential use of
the CHP and the local authority that has jurisdiction (Vehicle Code §
20014); that covers the reports, not the published TIMS and CCRS rows. A map
of single crashes still shows real people's crashes, with month, place, age
band and injury, so think about the people in it before publishing a map of
a quiet street with a serious or fatal crash.

### Before you use this on real records

- **No data comes with the code.** You get crash records from TIMS or CCRS
  yourself, and their terms apply to you, not this repository's licence.
- **Record tables stay out of this repository.** The crash map, and
  anything else that draws single crashes, may be published with both
  credits; the record tables themselves are not committed here.
- **Not an official record.** TIMS and CCRS data are provided as is. Records
  are corrected and added after the fact, coordinates can be wrong, and
  police reporting changes over time (see the reporting check). Nothing here
  checks a crash against the original report.
- **Litigation.** TIMS's terms say that data from the site may not be used
  in connection with the pending litigation they describe; read them before
  using TIMS data near a lawsuit. Separately, data compiled or collected to
  plan federally funded highway safety improvements cannot be discovered or
  admitted as evidence in a damages action about a location it covers
  (23 U.S.C. 407, numbered 409 before 2021 and still cited that way on the
  TIMS site).
- **Not an engineering judgement.** A ranking, map or diagram points to
  places worth a closer look. Deciding what is wrong at a corner, and what to
  change, is for a qualified engineer who has looked at it. TIMS's terms tell
  Caltrans staff and those working for Caltrans not to rely on the site's
  data, or on anything made from it, for their decisions.
- **No warranty.** The code is offered under the MIT licence, with no warranty
  of any kind. This note summarises published terms as read in November 2026;
  it is not legal advice, and the sources' own terms govern.
