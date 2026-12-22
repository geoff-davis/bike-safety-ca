# Crash map pop-ups: links to the route studies

Geoff, 2026-12-21: "adding links to the detailed intersection pop-ups that would
let you switch from the crash map variants to the different route studies", and
yes to both suggestions: a link only where that study has a route through the
corner, and the estimated daily trips beside it.

## What the reader sees

On the crash map of a city with route studies, in these pop-ups:

- stand-out corners
- risky intersections
- an intersection's crashes
- changed corners still being watched

The line reads (as built):

> Estimated walking and cycling routes here: Mountain View schools (112 students a
> school day) · Downtown Mountain View (at least 129 people a day) · Mountain View
> Caltrain stations (at least 74 people a day)

A school study gives its students a school day, in the mode with more
(`facts.school_students`, as the reports' school figures); any other study the
most people on routes to one destination or one `nearest` group in one mode
(`RouteUse.busiest`, "at least", as the reports' trips). The label is the
study's name as the city page heads it.

There is one link for each route study with a route through the corner. The
study's label is the city page's name for it. A crash away from an
intersection gets no line, and nothing changes for cities without route
studies.

## Where the figures come from

- **Source.** The figures come from `facts.route_use`, the source the reports
  and corner pages use. It reads each study's flows from the walkbike run
  folders and keeps a figure for each study and destination.
- **Through the corner.** A route passes through a corner if it is within
  `facts.NEAR_M` (30 m), the reports' own test.
- **Counting rules.** These are the reports' rules:
  - Walking and cycling are never added together. School trips use the larger
    of the two.
  - Destinations are not added together, except stations within one
    `nearest` group.
  - A count under `facts.SHOWN_TRIPS` (10) is left out, but the link is still
    shown.

## The route maps' own pop-ups

The route maps' own pop-ups leave the line out entirely.
`crash-map-popups.json` (#477) does not carry it, so the route-map and
crash-map pop-ups still match line for line, apart from the crash map's own
links.

## The link

The link opens the route map at that corner with the crash mark's pop-up open.
It needs no walkbike-routes change or re-export.

- **Address.** A route map's address hash is
  `#lat,lon,zoom,run,place,layers,bg`. Its `place` opens a mark's pop-up, and
  its `layers` turns layers on (`showLinked`).
- **Mark keys.** A crash mark's key from the pop-up file is
  `<tag>:<lat>:<lon>:<n>` (`placeKeys`). The tag is `S` for a stand-out or
  changed corner, `R` for a risky intersection and `C` for crashes. `lat` and
  `lon` are written as JavaScript writes the file's numbers, and `n` counts
  repeats of the same place.
- **If the key is not found.** The link still centres the map on the corner at
  a close zoom with that layer on.

## How it is built (preferred)

The site build already dresses each published crash map (`dress_crash_map`)
and reads the route studies (`route_studies`, `corner_states.schools_from`).
For a city with route studies, the site build adds two things to
`crash-map.html`:

- `<script type="application/json" id="route-links">`, a table keyed by
  corner. The key is `lat,lon` written to five places, the crash map's key
  (`toFixed(5)`). Each value lists `{label, href, words}` entries, one for each
  study with a route there.
- A small script that runs on Leaflet's `popupopen`. It takes the pop-up
  source's latlng to the same key. When the table has that key and the pop-up
  is one of the four kinds, it appends the line once.

The crash map template stays as it is, so no `report map` reruns are needed.
The change goes live with a site build alone: a reviewed PR, then one publish.
The other 11 cities get no table, so their pages are unchanged.

Fallback: put the hook in the crash map template (`report map` rerun for the
11 cities into new folders, then a pointer PR), if the site-build hook proves
fragile.

## Going live

1. A reviewed PR (Codex loop), not merged without Geoff's word.
2. A site rebuild and one publish, on Geoff's word.

## Implementation notes (for picking up after a context reset)

- **Hook point.** `build.py`, in the per-city loop, right after
  `local_crash_links(out / city.id / "crash-map.html", ...)` and before
  `for study in route_studies(city):`. The new step should be called something
  like `add_route_links(page, city, studies)`. It does nothing for a city with
  no studies.
- **Route map address.**
  - The folder is `out/<city>/routes-{_slug(study['study'])}/`.
  - The page is `map.html`, linked as `routes-<slug>/map` relative to the
    crash map. Check how the city page links to it and use the same form.
  - The label should be the city page's own name for the study. Find where
    `city_page` lists the route studies and reuse that wording.
- **Corners to look up.**
  - Read the points from the pop-up file written by #477
    (`route_popups.FILE`, beside the crash map): the `at` and the tag of every
    standout, changed, risky and intersection-crash entry. An entry whose
    `link` has `crash=` is a crash away from an intersection, so skip it.
  - Run `facts.route_use(studies, points)` once for all the points.
  - Take each study's figure the way `_trips`/`busiest` do in
    `city_report.py`.
  - Only school studies say "student trips a day". The words for the other
    kinds should follow `city_report._trips`.
- **Route-map link.** The hash is `#<lat>,<lon>,17,,<tag>:<lat>:<lon>:0,<layer>`.
  - Write `lat` and `lon` as JSON writes the file's numbers, as `json.dumps`
    does.
  - `<layer>` is the route map's layer name for that tag. Confirm the names in
    the `linked`/`showLayers` code of walkbike's `map.html`.
- **The pop-up hook.** It runs on `map.on("popupopen", e => ...)`.
  - The key is `e.popup._source.getLatLng()`, with each coordinate written to
    five places.
  - It appends `<div class="rl">Who rides and walks here: ...</div>` once,
    marked by a class so a second opening doesn't add it again.
  - The crash map's global is `map`. Check that it is visible from an added
    `<script>`.
- **Tests.**
  - Made-up studies in `tests/test_site.py`, built the way the existing
    route-study tests build them.
  - Cover: a link only where the study has a route; a count under 10 left out
    but the link kept; no table for a city with no studies; and the pop-up file
    not changed.
