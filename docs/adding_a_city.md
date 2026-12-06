# Adding a city to the site

The site grows a city at a time, usually when walkbike-routes starts a route
study there and asks for the city's ranking. These are the steps, in order,
with the checks that caught problems in the cities added so far. The commands
run in the main checkout, where `data/` and `output/` are; the change itself
(a config framing, a `site/cities.yaml` entry, perhaps a line of the model
document) is made in a worktree and reviewed like any other.

The city's tables, ranking and outputs read crash records: none of them go to
the reviewer, into a commit or into a message to another project. The figures
below (counts, the framing, the weight) may.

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

The command prints a framing for the printed city map, centred on the middle
of the 1st to 99th percentile of the cyclist crashes the map draws inside the
city limit (centred on the city limit's box instead, Sunnyvale's print lost
118 of its 535 crashes). Add it to the city's config in your worktree, with a
comment if the zoom is not 13:

```yaml
# Framings of the crash map printed by `report map --pdf`, each as <name>.pdf.
prints:
  - {name: city, centre: [37.37436, -122.02636], zoom: 13}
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
514 of 535 crashes in view"). Under 95%, try zoom 12 and say so in the
comment, as Oakland's config does (at 13, 401 of its 1,672 fell off the
page). `make city-check` prints the figures again without refitting or
printing, for instance to check new route exports.

## 4. `site/cities.yaml`

Add the city in id order:

```yaml
  - id: redwood-city              # the page's address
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
model on bikesafetyca.org". An export with the older "bike-safety-ca, "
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
publishing (`make publish PROJECT=bike-safety-ca`, from an up-to-date `main`)
is the user's.
