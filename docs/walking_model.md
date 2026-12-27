# The walking model

Status: 26 December 2026. This is how the project ranks intersections by
their pedestrian crashes, and how well that does. The setting is on for the
22 cities on the site. The bike model it is built from is described in
[the intersection crash model](forecasting_model.md); every bike ranking is the
same with the walking setting on or off.

Every figure is a total over many intersections, or a score; no individual
crash is described.

## In short

- **What it is.** The bike model, given pedestrian crashes instead of bike
  crashes, and told two more things about each corner: how many shops and
  services are within 200 m, and how many bus stops are within 100 m.
- **For finding risky corners, it is about level with the bike model
  unchanged.** On cities it had never seen, its list caught 31.6% of later
  pedestrian crashes and the unchanged model's 31.3%. Both did better than a
  list of past pedestrian crashes, at 25.0%.
- **The gain is in the similar-corner figure**, the number of crashes a corner
  like this one usually has. Without shops and bus stops that figure is too low
  on shopping streets, so corners there look worse than they are. With them, its
  average error falls from 14.6% to 3.3%.
- **For fatal and severe crashes in California it was slightly weaker** than the
  unchanged model: 32.0% caught against 32.4%.
- **It does not measure risk per person.** It estimates how many crashes police
  are likely to record at a corner. A busy corner can rank high because many
  people walk there.

## The idea

The bike model works out what a corner usually has from its car crashes and
from the record along its streets, and then moves part of the way towards the
corner's own count. Pedestrian crashes can be read the same way, with one
difference: they gather where people walk, and nothing in the crash records
says where that is.

Counts of people walking exist for few corners. Shops, restaurants, clinics,
places of worship and bus stops are mapped nearly everywhere, and people walk
to them. So the model uses them as a partial stand-in for how many people are
on foot.

As with the bike model, two lists are read from the result. The **risky** list
puts the highest estimates first. The **stand-out** list names corners whose own
record is well above what similar corners have.

## How well it does

The test used 34 California cities that had not been used for pedestrian
crashes before. The lists were made from crashes in 2015 to 2020 and scored
once, on the 3,961 pedestrian crashes at corners in 2021 to 2024. The headline
covers the 29 cities with at least 100 pedestrian crashes at corners in the
first period. Ranges are the middle 90% of 10,000 redraws of the police
agencies.

### Finding risky corners

The share of later crashes caught, averaged over lists of up to 5% of a city's
corners. A perfect list, made knowing the later crashes, would score 63.7%.

| List | Later crashes caught | Walking model's lead, points | Cities where it leads, of 29 |
| --- | ---: | ---: | ---: |
| Walking model | 31.6% | | |
| Bike model unchanged, on pedestrian crashes | 31.3% | 0.2 (-0.1 to 0.6) | 17 |
| Textbook model with street information | 30.6% | 0.9 (0.5 to 1.3) | 22 |
| Past pedestrian crashes, ties broken by car crashes | 28.7% | 2.9 (2.0 to 3.8) | 23 |
| Past car crashes | 27.2% | 4.4 (3.2 to 5.6) | 24 |
| Past pedestrian crashes | 25.0% | 6.6 (5.2 to 8.0) | 27 |
| Random order | 2.5% | 29.0 (26.6 to 31.3) | 29 |

The first difference could be chance. The others are larger than chance would
explain.

### What similar corners have

Later crashes for each one the model expected, by the number of shops and
services within 200 m. A figure of 1.00 is right; above it, the model expected
too few.

| Model | None | 1 to 5 | 6 to 20 | Over 20 | Average error |
| --- | ---: | ---: | ---: | ---: | ---: |
| Bike model unchanged | 0.81 | 1.04 | 1.21 | 1.40 | 14.6% |
| Walking model | 0.97 | 1.04 | 0.99 | 0.95 | 3.3% |

It also predicted later counts better in 24 of the 29 cities.

### Stand-out corners

The walking model named 277 stand-outs, against 312 from the unchanged model.
Those 277 went on to have 192 crashes where similar corners had 78: 2.5 times as
many (2.2 to 2.8), and 0.97 of the number the model estimated for them. The 55
corners that left the list were not false alarms as a group: they still had 49
later crashes against 27 at similar corners.

### Fatal and severe crashes

Of the 867 later crashes that killed or severely injured someone, the walking
model's list caught 32.0% and the unchanged model's 32.4%, a difference of -0.4
points (-0.9 to 0.1). Averaged over cities it was 31.7% against 32.4%. The
cities used earlier to choose the model leaned the same way, more strongly
(-1.5 points, -2.4 to -0.7). So the shops and bus stops may cost a little here,
and they do not help.

### Outside California

In 12 places outside California not used before, the walking model caught 29.5%
of later crashes, the unchanged model 27.2% and past crashes 20.3%. The average
error of the similar-corner figure was 3.8% against 34.2%.

### What was fixed in advance

The versions compared, the measure and five marks to pass were written down
before the first scoring. Two things were added after the model was chosen and
before the final cities were scored: 19 cities were held in reserve, and the
rule for reporting fatal and severe crashes was set. The 19 have not been
looked at.

## Limits

- **Crashes, not risk per person.** Shops and bus stops only partly stand in for
  walking. Against Toronto's counts of people walking, they removed 99 of the
  174 stand-outs that the counts themselves removed.
- **Only what police record.** Reporting differs between cities and years.
- **Not why.** The model cannot say what makes a corner stand out, and the
  records often do not say which crosswalk was used.
- **Today's map, older crashes.** The map data is from late 2026 and the crashes
  start in 2015, so a shop that opened in 2023 counts for earlier years too.
- **Map coverage is unchecked.** Nobody has checked how complete the shops and
  bus stops are in California. Results held in the 10 test cities with few
  mapped stops.
- **One pair of periods**, the first of which includes the start of the pandemic.
- **Street changes are not in the model.** A corner rebuilt since 2015 is ranked
  on its whole record.
- **Small cities.** With fewer than 100 pedestrian crashes at corners there is no
  walking ranking. Such a city can still have a walking map, of the recorded crashes
  and the streets alone.

## The details

The method is the bike model's ([section 11](forecasting_model.md#11-the-model))
with the same spread, floor of 100 crashes and rule for a stand-out. What differs:

| | Bike | Walking |
| --- | --- | --- |
| Crashes ranked | Those involving a bicycle | Those involving a pedestrian, bicycle or not |
| Car crashes, as background | No bicycle and no pedestrian | The same |
| Extra terms | None | log(1 + bus stops within 100 m) and log(1 + shops and services within 200 m) |

Shops are anything OpenStreetMap tags as a shop. Services are its restaurants,
cafes, fast food, bars, pubs, nightclubs, ice cream shops, food courts, banks,
pharmacies, clinics, doctors, dentists, hospitals, social facilities, libraries,
post offices, community centers, places of worship, cinemas, theaters and
marketplaces. The list is in `src/bike_safety_ca/model/nearby.py`. It, the two
distances and the logarithm were fixed before the final test; changing one
needs a new test.

### Tried since

These were tried on cities already used, so none has been checked on fresh ones,
and none is in the model.

- **Stand-outs with two crashes.** They went on to have 0.80 of the crashes
  estimated for them, so two crashes are too few to be sure.
- **Crashes between corners.** Using those along the streets that meet at a
  corner helped slightly.
- **Borrowing from other cities.** It helped small cities slightly.

## Running it

The city's settings need `walking: true`; all 22 cities on the site have it. The
shops and bus stops come from a regional OpenStreetMap extract, such as
Geofabrik's `norcal-latest.osm.pbf`:

```bash
uv run python -m bike_safety_ca.model.nearby --config config/oakland.yaml \
  --processed data/processed/oakland --extract path/to/norcal-latest.osm.pbf
uv run python -m bike_safety_ca.model --config config/oakland.yaml --walking \
  --processed data/processed/oakland --crashes data/processed/oakland/crashes
```

The first writes `nearby.parquet` beside the city's tables. The second writes
`intersection_ranking_walking.csv` and `.geojson`, which give crash counts for
single corners and go to `output/`, as the bike ranking's files do. Run the
first again after rebuilding the streets: a table made for other corners is
refused.

### The map

The walking map is the crash map drawn again for pedestrian crashes, and the two
are switched between with Biking and Walking. Each is given the other's ranking:

```bash
uv run python -m bike_safety_ca.report map --config config/oakland.yaml \
  --ranking output/ranking/intersection_ranking.csv \
  --other-ranking output/ranking/intersection_ranking_walking.csv
uv run python -m bike_safety_ca.report map --walking --config config/oakland.yaml \
  --ranking output/ranking/intersection_ranking_walking.csv \
  --other-ranking output/ranking/intersection_ranking.csv
```

For a city with too few pedestrian crashes to rank, give the first `--other-unranked`
in place of `--other-ranking`, and leave `--ranking` out of the second. Its walking map
then has the recorded crashes and Streets, and no Risky or Stand-out view.

`walking_notes`, a list in the city's settings, holds what a reader of the walking map
should know first, such as years with reports missing. The notes come before the ones
the reporting check writes, and a phone shows the first note's first sentence.

Both commands take `--processed`, `--crashes` and `--out` as for the crash map. The second writes
`walking_map.html` beside the first's `crash_movement_map.html`, and the site
publishes both or neither. An address may start with the word: `#walking` or
`#walking,37.80,-122.26,15` opens the walking map from either file, and an address
without it opens the crash map as before.

Biking and Walking keep the reader where they are: the view, the filters both maps have,
the place, and the corner whose pop-up is open. A pop-up for a corner on a list of the
other map has a link to its pop-up there. A corner that has no pop-up of its own in the
view it is opened in gets the one of the list it is on or, on no list, a short one that
gives its recorded crashes; among the recorded crashes its address says `open=2`.

The walking map has no collision diagrams, since reports do not say which leg of
the intersection a pedestrian was crossing. Its timelines leave out bike projects,
except those that also changed the street for people walking.

### Changed corners

A corner rebuilt for people walking follows the same rule as the biking list
([Changed corners](changed_corners.md)): it leaves "More crashes than similar
intersections" for four years, shown as "Changed, still watching", and after that its
pedestrian crashes since the change decide whether it is listed again. "Still seeing
crashes" and the line for a serious crash since the change use pedestrian crashes too.

Which changes count is a separate question from biking, answered for every change in
`config/streets/walking_answers.yaml` with the reason:

- **It counts** when a source confirms something built for people on foot: new or
  upgraded signals, a head start for the walk signal, beacons, new or raised crosswalks,
  islands, corner extensions, wider sidewalks, fewer driving lanes, lighting, turn
  restrictions or roundabouts.
- **It is a dated note only** when no source confirms that. Protected bike lanes alone,
  paint, crosswalk markings and signal timing alone are notes. The corner keeps its place,
  and its pop-up says what was changed and when, with "no change confirmed for people
  walking". A change marked paint only, or one that only ends at the corner, is a note
  here as it is for biking.
- **Events in the city's `walking_events` file** are notes too: Oakland's Tempo bus line
  on International Boulevard is the one there now.

A change with no answer stops the check, so a new entry in a change list has to say
whether it counts for walking. Run it before drawing the maps, since the biking map also
shows which corners are on the walking list:

```bash
uv run python -m bike_safety_ca.checks.rough_change --walking \
  --config config/oakland.yaml --processed data/processed --out output
```

It writes `rough_change_walking.json` beside the biking file. `make redraw` runs it for
each city with a walking ranking and changed corners, and the site build stops when a
walking map was made from other lists or answers than the ones there now.

Its Streets view (`?view=streets`) shows the 10 streets with the most recorded
pedestrian crashes in the city. It is not the crash map's "Streets to study",
which ranks streets by an estimate made from bike crashes: nobody has made or
tested one for walking. So long, busy streets tend to come first. Its rules are:

- A crash at an intersection counts for each street that meets there, as on the
  crash map, so the streets' counts add up to more than the city's.
- A crash between intersections counts for the street its report names first.
- Streets of one name are one street, a leading compass word aside: Oakland's
  12th Street and East 12th Street are counted and drawn together.
- The list, the shading and the pop-ups use the same crashes. "Streets in view",
  beside the recorded crashes, goes by the street names in the reports and the
  crashes inside the city line, so it can differ by a few. International Boulevard
  has 449 in this view and 443 there: some reports misspell it or call it Route 185.

The test's own scripts are not in the repository, so the figures above cannot be
rerun from it. A test (`tests/test_walking_model.py`) checks that Oakland's
lists are the validated ones, on a machine that has the crash tables.

## Data credits

Crash figures here are built from two sources:

- Transportation Injury Mapping System (TIMS), Safe Transportation Research
  and Education Center, University of California, Berkeley.
- California Crash Reporting System (CCRS), California Highway Patrol, via
  data.ca.gov.

Street data © OpenStreetMap contributors, ODbL 1.0. See "Crash
records" in `docs/guide.md` for each source's terms.
