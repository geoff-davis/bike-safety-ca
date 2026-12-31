# Adding a city to the site

The site grows a city at a time, usually when walkbike-routes starts a route
study there and asks for the city's ranking, or when someone asks for the city.
These are the steps, in order,
with the checks that caught problems in the cities added so far. The commands
run in the main checkout, where `data/` and `output/` are; the change itself
(a config framing, a `site/cities.yaml` entry, perhaps a line of the model
document) is made in a worktree and reviewed like any other.

The city's tables, ranking and outputs read crash records: none of them go to
the reviewer, into a commit or into a message to another project. The figures
below (counts, the framing, the weight) may.

## Before you start

- **What a request must say.** Only which city. The crash map and the
  intersection lists are made from public records, so do not ask for crash
  data: the same state records everywhere keep the method the same. The home
  page's "Request a city" link opens an email with the questions below; only
  the first needs an answer.
  - Which California city?
  - The person's role, what they would use the maps for, and any deadline.
  - The schools, stations or streets that matter most.
  - Links to the city's bike or safety plan, and to finished projects with
    their dates (for the city reports and the notes on changed corners).
  - Someone local who could check a draft.
- **What a route study adds.** For each school or station: its entrances, the
  ages it serves and, for a school, its attendance area. walkbike-routes can
  draft these from public sources, but entrances and attendance areas need
  checking by someone local. The city can go on the site before its study.
- **Enough crashes.** The full model needs at least 100 bike crashes at
  intersections (`MIN_CRASHES`). With fewer, fit the city with similar
  neighbors ("Too few crashes to fit the model" in
  [where the ranking helps](where_the_ranking_helps.md)).
- **California only.** The crash tables are built from TIMS and CCRS, which
  cover no other state. A city in a county the site does not have yet also
  needs that county added (step 4).
- **Data rights.** Another California city needs no new check of its crash
  records. A place anywhere else does, before its records are downloaded: see
  [Data usage rights](data_rights.md).

## 1. The city's tables

Look for `data/processed/<city>/` with `crashes/`, `boundaries/` and
`network/` in it. Many California cities already have them, from the
forecasting evaluation. If they are missing, build them as `docs/guide.md`
describes ("Using it for your city: the steps in order"), keeping each city's
downloads and tables in folders of its own:

```bash
uv run --locked python -m bike_safety_ca.network --config config/<city>.yaml \
    --raw data/raw/<city> --out data/processed/<city>
# a TIMS export by hand into data/raw/<city>/crashes/tims/<batch>/, then
uv run --locked python -m bike_safety_ca.crashes download --config config/<city>.yaml \
    --raw data/raw/<city>/crashes --out data/processed/<city>/crashes
uv run --locked python -m bike_safety_ca.crashes --config config/<city>.yaml \
    --raw data/raw/<city>/crashes --out data/processed/<city>/crashes
```

The network command writes `boundaries/` and `network/` under its `--out`;
the crashes command writes its tables directly into its `--out`, so that one
names the `crashes` folder.

The city's config is `config/<city>.yaml`, or under `config/held_back/` for a
city the evaluation held back. Leave a held-back config where it is: the
development checks skip that folder, and `site/cities.yaml` can point into it.

**Crashes at the city line.** A city's own reports miss the crashes a neighbor's
police filed at corners on the line. List the neighbors (and `Unincorporated`,
where county land touches the city) under `ccrs_cities`, set
`area_margin_m: 150`, and have the TIMS export cover those places too. Do this
before building the tables. For a city beside another county, join the two
counties' tables: see `area_margin_m` in `docs/guide.md`. For a held-back city,
put these settings in a copy under `config/held_back/site/` and build it into
`data/processed/<city>_border`, passed to `make city` as `PROCESSED=`
(`config/held_back/README.md`).

**Police reporting.** Check it before believing the ranking:

```bash
uv run --locked python -m bike_safety_ca.checks.reporting --config config/<city>.yaml \
    --crashes data/processed/<city>/crashes --out output/<city>_reporting
```

A year far below an agency's usual count may be missing reports and not fewer
crashes ("Check for changes in police reporting first" in `docs/guide.md`).
Tell the user about any fall it marks, and check that the city's page carries
the "some reports missing" caution where it should.

## 2. Ranking, report and figures

```bash
make city CONFIG=config/<city>.yaml OUT=output/<city>_<date>
```

This fits the ranking into `OUT/ranking/` (the file walkbike-routes reads),
writes the summaries, the crash map and the PDFs into `OUT`, and prints the
figures the next steps use. `PROCESSED=` names the tables when their folder is
not `data/processed/<the config's name>`; always pass the city's own tables,
because the commands' defaults read another area without saying so.

- **Which model.** The fit prints the method ("Method: street-length
  model, fitted on 181 bike crashes ..."). The street-length model is the
  full one; with too few bike crashes the fit falls back to a simpler one and
  says why (the ranking's `fallback_reason` column). Every ranking on the
  site so far used the full model; mention a fallback when you hand the
  ranking over.
- **Hand over the ranking.** walkbike-routes needs only the path,
  `output/<city>_<date>/ranking/intersection_ranking.csv`, and reads the
  `unusual` columns from it.

## 3. The city print

The command prints the framing for the printed city map. With no centre or
zoom, the print is framed on paper on every crash its filters keep, so the
whole city fits whatever its shape (#302). Add it to the city's config in your
worktree:

```yaml
# Framings of the crash map printed by `report map --pdf`, each as <name>.pdf.
prints:
  - {name: city}
```

Then run `make city` again in the main checkout, naming the worktree's
config so the report reads the new framing before it is merged:

```bash
make city CONFIG=../bike-safety-ca-<task>/config/<city>.yaml OUT=output/<city>_<date>
```

`PROCESSED` still defaults to `data/processed/<city>`, from the config's file
name, and `BOUNDARIES` (the Census place outlines the model names a
neighbouring city from, at corners on the city line) to `data/raw/<city>/boundaries`
where step 1 made it, else the shared `data/raw/boundaries`. The command now prints how many crashes the print shows ("city print:
535 of 535 crashes in view"); fewer than all means the framing still has a
centre or zoom. `make city-check` prints the figures again without refitting or
printing, for instance to check new route exports.

## 4. `site/cities.yaml`

Add the city in id order:

```yaml
  - id: redwood-city              # the page's address: /ca/redwood-city/
    name: Redwood City
    county: san-mateo             # an id from counties:
    folder: output/redwood_city_2026-12-05
    files: redwood-city           # prefix of its map and PDFs on the site
    summary: redwood_city         # prefix of its tables in folder/summary/
    config: ../config/redwood_city.yaml
    routes:                       # walkbike-routes exports, if there are any
      - ../walkbike-routes-reports/redwood_city_schools_2026-12-06b/site
```

A new county goes under `counties:`. Without `hospital:` its heading has no
hospital line and its cities link the statewide figures only. A county's
hospital profile comes from CDPH EpiCenter tables, pulled through a browser
under EpiCenter's data-use terms (`docs/guide.md`, "A county's profile");
whether to pull them is the user's decision, so ask.

## 5. Route exports

walkbike-routes writes each export to a new dated folder in
`../walkbike-routes-reports/` and never changes one it has handed over. Pass
the folders to the check:

```bash
make city-check CONFIG=... OUT=... ROUTES="../walkbike-routes-reports/<study>/site"
```

It wants `crash_layers` in `site.json` and crash credits that name "the crash
model on safercorners.org". An export with the older "bike-safety-ca, "
credit, or with none of the crash layers, goes back to walkbike-routes; until
a fixed one arrives the city can go on the site with no `routes:` (as Berkeley,
Menlo Park, Redwood City and San Mateo did in #121).

Two things the check cannot see, and which have gone wrong: an export that
read another county's crash file (its recorded-crash counts are far from this
city's own; compare them with the city's table), and a study whose school
list or settings walkbike-routes later corrected (it then sends a new folder,
`b` after the date). When a new folder replaces an old one, point
`site/cities.yaml` at it and keep the old folder until the site is published.

## 6. The model document

`docs/forecasting_model.md` ("The corner's own record") gives the range of
how far the ranking moves a corner towards its own count, over the cities on
the site, and their number. `make city` prints the city's value as
"own-count weight". If it falls outside the range given there, widen the
range and name the city, and change the number of cities and the month.

## 7. Build, look, review

```bash
uv run --locked python -m bike_safety_ca.site --config site/cities.yaml \
    --root ../bike-safety-ca --out <a scratch folder>
```

from the worktree. The build checks every link, file size and credit, and
stops if a crash map counts different crashes from its summary (a map made
without the city's own tables). Then look at the home page, the city's page,
its crash map and one route map, on a phone-width window and a wide one.

The change gets the usual Codex review (`AGENTS.md`). The handoff can say
which outputs were made outside the repository and what the checks showed,
but not the outputs themselves. Commit, push and merge when the user says so;
publishing (`make publish PROJECT=safer-corners`, from an up-to-date `main`)
is the user's.
