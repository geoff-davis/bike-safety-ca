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

The line reads:

> Who rides and walks here: School routes (about 60 student trips a day) ·
> Downtown routes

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
