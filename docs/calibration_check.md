# Calibration check: do listed corners get the crashes the model forecasts?

Crash data: TIMS (SafeTREC, UC Berkeley) and CCRS (California Highway Patrol).

The site lists intersections that have had more bike crashes than similar
intersections. For each one, the model also gives an expected number of crashes: a
blend of the corner's own record and its background, which is what similar
intersections would lead you to expect. This check asks whether those expectations
hold up on crashes the model has not seen. If a listed corner is forecast to have 3
crashes, does it go on to have about 3?

## How it works

1. The crash record is cut in two at a fixed year. The cut comes only from declared
   years that no crash's date can change. The first year is the city config's
   `first_year`; the last is given when the check is run, since no config or
   project setting declares one. The run below uses 2026 as the last year, which
   gives 2015–2020 and 2021–2026 for most cities. San Mateo's config starts at
   2017, so its halves are 2017–2021 and 2022–2026. Crashes outside the years are
   left out. The built ranking's own first and last years are not used, because
   they are the dates of its earliest and latest crash, and one crash can move
   them.
2. The model is fitted on the first half alone. Nothing from the second half is
   used: not its bike crashes, not its car crashes, and not the street averages
   made from them. This covers the backgrounds, the spread (how far corners
   can differ from their background), and the list itself. Corners are listed by
   the same rule as the ranking file, with the chance rounded the way the file
   records it.
3. The corners that half would list, in the city or on its line, are followed
   into the second half. Their bike crashes there are compared with what the model
   forecast for them.
4. The halves then swap roles, and both directions are added up.

One figure does come from the half being forecast: its total bike crashes across
the whole area. The forecast is scaled to match, which allows for a half that is
shorter or has fewer crashes (crashes were fewer after 2020, and 2026 may not yet be
complete). So the check tests where crashes fall, not how many there are in all.

That total includes the listed corners' own later crashes, about 6% of it, which
pulls the ratios a little toward 1. Leaving them out would be worse. The corners not
listed are mostly those with few crashes in the listing half, and they have more
afterwards by chance alone. On the made-up city below, leaving the listed corners out
of the total pushed every ratio down to about 0.86, even with the right model.

The result is a ratio of later crashes to forecast crashes. A ratio near 1 means the
forecasts are right. Under 1 means the model promises more crashes than come; over 1
means it promises fewer. The results are shown two ways: by how many crashes a corner
had when it was listed (2, 3–4, or 5 or more), and by its background (expected
crashes over the half it was listed on). Each background band includes its lower
bound, so a background of exactly 4 is in "4 or more".

The counts are listings: a corner listed by both halves counts once in each
direction. The number of distinct corners is given as well.

Every figure is a sum over a group of corners, never a single crash.

### How sure the figures are

The intervals are 95% city-block bootstrap intervals from 2000 draws. Each draw
picks 22 cities with replacement, as many as were checked. Each city comes with all
its listings from both directions. San Mateo, which listed nothing, is among the 22
and adds nothing to a draw it is picked in.
Corners in one city, and the two directions of one corner, share a city's changes
over time, so they are drawn together. A group with corners in fewer than 5 cities
gets no interval, since drawing from so few cities mostly shows which city came
up. San Francisco holds about half of all listings, so the intervals are wide.

## Running it

```bash
# Every city on the site, from the main checkout (where data/ and output/ are)
uv run python -m bike_safety_ca.checks.calibration --cities site/cities.yaml --last-year 2026

# Some cities only
uv run python -m bike_safety_ca.checks.calibration --cities site/cities.yaml --last-year 2026 \
    --only berkeley oakland

# One city from its config and processed folder
uv run python -m bike_safety_ca.checks.calibration --config config/berkeley.yaml \
    --processed data/processed/berkeley_border --last-year 2026

# The made-up city, which needs no data
uv run python -m bike_safety_ca.checks.calibration --synthetic
```

- Without `--spread-power` the check fits each half the way the ranking does: since
  #445 (December 2026), backgrounds at a power of 1 and the spread refitted at 1.4, and
  since later that month with road size in the backgrounds. The options below keep road
  size in, so they no longer give the old model's figures exactly.
- `--spread-power P` keeps the backgrounds and refits only the spread at `P`.
  `--spread-power 1` checks the model the ranking used before #445, called "the old
  model" below.
- Adding `--refit` refits the backgrounds at that power too, as a sensitivity check.
- `--last-year` is required. Each city's first year is its config's. For one
  city, `--years FIRST LAST` may be given instead.
- `--out <folder>` writes the tables as CSV files.

With `--cities`, the processed folder of each city is found from the name of its
output folder. The check then compares its bike count at every corner with the
city's built ranking, counting corners missing from either one as differences. The
"counts differ from ranking" column should be 0 throughout.

A half the model cannot fit (fewer than 100 bike crashes, or a failed fit) is left
out, with a warning that gives the reason.

## The made-up city

The tests use made-up cities where we know how far corners really differ from their
background (a spread power of 1.4). Four of them added together:

| Crashes when listed | Fitted the right way | Fitted with the old model |
| --- | ---: | ---: |
| 2 | 0.95 | 0.73 |
| 3–4 | 0.98 | 0.93 |
| 5 or more | 1.01 | 1.08 |

The check tells a model that fits from one that does not, and the old model shows
the same pattern at the two ends as the real cities. It does not reproduce the real
cities' shortfall at 3–4 crashes. One made-up city alone is not enough: its
two-crash group is small, and its ratio varied from 0.63 to 0.93 across six cities
fitted with the old model.

## Results, 2026-12-18

All 22 cities on the site, from the 2026-12-18 output folders. Counts matched every
built ranking. Alameda and Napa had one half too small to fit. San Mateo had neither
half large enough, so it adds nothing.

The old model (a spread power of 1, the ranking's until #445): 613 listings at 578
distinct corners.

| Crashes when listed | Listings | Later crashes | Forecast | Later / forecast | 95% interval |
| --- | ---: | ---: | ---: | ---: | --- |
| 2 | 263 | 123 | 167.7 | 0.73 | 0.67–0.90 |
| 3–4 | 212 | 215 | 271.2 | 0.79 | 0.69–1.16 |
| 5 or more | 138 | 524 | 477.0 | 1.10 | 0.81–1.20 |
| All | 613 | 862 | 915.9 | 0.94 | 0.84–1.04 |

| Background | Listings | Later crashes | Forecast | Later / forecast | 95% interval |
| --- | ---: | ---: | ---: | ---: | --- |
| under 0.5 | 409 | 273 | 333.1 | 0.82 | 0.74–1.06 |
| 0.5–1 | 102 | 159 | 182.0 | 0.87 | 0.70–1.04 |
| 1–2 | 67 | 215 | 196.4 | 1.09 | 0.48–1.47 |
| 2–4 | 26 | 122 | 119.4 | 1.02 | too few cities |
| 4 or more | 9 | 93 | 84.9 | 1.09 | too few cities |

By city (both directions added; small cities have few listings, so their ratios move
a lot by chance):

| City | Listed | Later | Forecast | Ratio | | City | Listed | Later | Forecast | Ratio |
| --- | ---: | ---: | ---: | ---: | --- | --- | ---: | ---: | ---: | ---: |
| Alameda | 6 | 3 | 2.7 | 1.12 | | Oakland | 51 | 38 | 32.6 | 1.17 |
| Berkeley | 50 | 74 | 69.7 | 1.06 | | Palo Alto | 24 | 24 | 28.5 | 0.84 |
| Concord | 13 | 5 | 7.0 | 0.72 | | Pleasanton | 10 | 7 | 5.9 | 1.20 |
| Cupertino | 14 | 6 | 10.7 | 0.56 | | Redwood City | 7 | 5 | 3.8 | 1.32 |
| Fairfield | 4 | 1 | 2.5 | 0.40 | | Richmond | 12 | 8 | 5.4 | 1.48 |
| Fremont | 18 | 6 | 10.2 | 0.59 | | San Francisco | 306 | 620 | 659.4 | 0.94 |
| Hayward | 4 | 1 | 1.2 | 0.81 | | San Mateo | 0 | 0 | 0 | — |
| Los Altos | 8 | 6 | 3.7 | 1.63 | | San Rafael | 17 | 17 | 14.6 | 1.16 |
| Menlo Park | 15 | 16 | 24.2 | 0.66 | | Santa Clara | 2 | 0 | 0.3 | 0.00 |
| Mountain View | 6 | 6 | 3.9 | 1.56 | | Santa Rosa | 20 | 8 | 11.8 | 0.68 |
| Napa | 12 | 6 | 10.2 | 0.59 | | Sunnyvale | 14 | 5 | 7.7 | 0.65 |

What this says:

- Across all listings the model is close: 0.94, and the interval includes 1.
- Corners listed on two crashes get about three quarters of their forecast. Their
  interval stays below 1.
- The busiest corners come in a little over their forecast, though the interval is
  wide.
- These corners still had more crashes than their backgrounds. The gap is in how far
  the model moves from the background toward the corner's own count.

### The shared-spread version

The ranking since #445 (December 2026) uses one shared spread power of 1.4 and
keeps the old model's backgrounds. Only the spread is refitted, which sets how far each blend
leans on the corner's own count. The backgrounds stay as they are. The ranking is
sorted by the blend, so expected crashes, ranks and which corners stand out can all
change.
`--spread-power 1.4` checks this version: 663 listings at 619 distinct corners. As a
sensitivity check, `--refit` refits the backgrounds at 1.4 too: 654 listings at 613
corners.

| Crashes when listed | Old model | Shared 1.4, backgrounds kept | Shared 1.4, refitted |
| --- | --- | --- | --- |
| 2 | 0.73 (263) | 0.90 (244), 0.78–1.04 | 0.91 (247), 0.75–1.04 |
| 3–4 | 0.79 (212) | 0.80 (255), 0.71–1.07 | 0.80 (251), 0.70–1.06 |
| 5 or more | 1.10 (138) | 0.95 (164), 0.70–1.02 | 0.93 (156), 0.72–1.03 |
| All | 0.94 (613) | 0.90 (663), 0.81–1.00 | 0.89 (654), 0.80–1.00 |

| Background | Old model | Shared 1.4, backgrounds kept | Shared 1.4, refitted |
| --- | ---: | ---: | ---: |
| under 0.5 | 0.82 | 0.94 | 0.93 |
| 0.5–1 | 0.87 | 0.82 | 0.84 |
| 1–2 | 1.09 | 0.96 | 0.98 |
| 2–4 | 1.02 | 0.81 | 0.76 |
| 4 or more | 1.09 | 0.96 | 0.86 |

Each version lists its own corners, so these columns compare somewhat different
sets. For the 593 listings in both the old model's list and the shared-1.4 list, by crashes
at listing:

| Crashes when listed | Listings | Old model | Shared 1.4, backgrounds kept |
| --- | ---: | ---: | ---: |
| 2 | 243 | 0.72 | 0.90 |
| 3–4 | 212 | 0.79 | 0.79 |
| 5 or more | 138 | 1.10 | 0.95 |
| All | 593 | 0.94 | 0.90 |

On the same corners, the shared spread closes most of the gap at both ends.
Corners listed on 3–4 crashes come in at about 0.8 under every version. The
middle background bands go the same way under the shared spread (0.82 at 0.5–1 and
0.81 at 2–4), but not under the old model (0.87 and 1.02).

The spread does not explain the 3–4 shortfall. Whatever does may also move the
two-crash group, which makes its improvement less certain. Possible causes include
the shift around 2020 (see "Limits"), corners rebuilt after listing, and reporting
that is uneven from year to year. Cutting the record in three (listing on 2019–2022
and forecasting the years either side) gave 3–4 ratios over 1 under both powers. So
the shortfall depends on where the record is cut.

### With road size

The ranking since December 2026 also has the size of a corner's roads in its background
(`docs/forecasting_model.md`, section 12.7). The check run on 2026-12-21, on the same
folders, without and with it:

| Crashes when listed | Without road size | With road size (the ranking now) |
| --- | --- | --- |
| 2 | 0.90 (244), 0.78–1.04 | 0.94 (201), 0.78–1.14 |
| 3–4 | 0.80 (255), 0.71–1.07 | 0.84 (236), 0.74–1.07 |
| 5 or more | 0.95 (164), 0.70–1.02 | 0.94 (162), 0.68–1.01 |
| All | 0.90 (663), 0.81–1.00 | 0.91 (599), 0.81–1.01 |

| Background | Without road size | With road size |
| --- | ---: | ---: |
| under 0.5 | 0.94 | 0.91 |
| 0.5–1 | 0.82 | 0.86 |
| 1–2 | 0.96 | 1.00 |
| 2–4 | 0.81 | 0.81 |
| 4 or more | 0.96 | 0.95 |

There are 599 listings at 558 distinct corners, against 663 at 619. The forecasts for corners
listed on 2 and on 3–4 crashes are a little closer, well inside the intervals; the rest barely
moves. The 3–4 shortfall is smaller but still there.

### Two crashes, one of them serious

Among stand-out corners listed on 2 crashes, those with a serious or fatal crash
recorded 0.78 of their forecast later, against 0.93 for those without (46 against 194
corners; the ratio between them, bootstrapped by city, is 0.84, with a 90% range of
0.54–1.12). So a serious crash does not make 2 crashes stronger evidence. Since
December 2026, every corner listed on 2 crashes is said to have too few crashes to be
sure, and a serious or fatal one among them is said as a fact of its own.

## Corrections to earlier figures

- **0.98, 0.87 and 0.99 are withdrawn.** An earlier quick estimate gave these
  ratios for corners listed on 2, 3–4 and 5+ crashes under a changed spread. Its
  backgrounds had been fitted on the whole record, so the half being forecast leaked
  into the fit. This check, fitted on one half only, gives 0.90, 0.80 and 0.95 for
  the shared-spread version.
- **Car crashes now come from the listing half too.** Earlier one-half checks used
  car crashes from the whole record, so a little of the forecast half leaked in
  through them. The old model's 3–4 figure is now 0.79 (was 0.72).
- **586 against 604 listed corners.** The quick estimate said the changed spread would
  list 586 corners across the 22 cities; the built version lists 604 (the old model
  lists 589). The estimate fitted a separate spread power for each city, while the
  build uses one power, 1.4, for all of them. 604 is the count for the version as
  built.

## Limits

- This is one split of the record, and 2020–2021 sit at its seam. Where crashes
  happened in a city shifted around then, most of all in San Francisco. Corners can
  look over- or under-forecast because of that shift and not because of the model.
- 2026 may not be complete in the crash records yet. The second half may then be
  shorter than the first in practice. The scaling to its total allows for that, as
  long as the missing reports are spread evenly over the area.
- Corners rebuilt after they were listed are kept in. A change that worked lowers
  their later crashes, which pulls the ratio down.
- It checks the list's corners only, not the ranking as a whole. For that, see the
  hold-out check (`python -m bike_safety_ca.checks.holdout`).
