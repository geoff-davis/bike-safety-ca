# Review: cities-2

Adds Berkeley, Redwood City and San Mateo to the site, with walkbike-routes'
school route studies for each, and their counties (Alameda, San Mateo).

## Current state

- Status: ready for reviewer
- Next action: bsc-reviewer reviews round 1
- Base commit: `a64d1f8`; snapshot: `/tmp/bsc-review/cities-2-r1/`
- Open findings: none
- Decisions needed from the user: none (the user has asked for cities to be
  added as walkbike-routes sends studies)

## Loop

- Loop ID and round: `cities-2-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer-2` (Claude), pane `wF:p4`, worktree `/home/geoff/Projects/personal/bike-safety-ca-cities-2`
- Reviewer: `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): the send time + 60 min, written in the request

## Handoff, round 1

- Tier: Small (configuration and one documentation line; no code change)
- Intended behavior and acceptance criteria:
  - `site/cities.yaml`: counties `alameda` (Alameda County) and `san-mateo`
    (San Mateo County) with no `hospital` entry; cities `berkeley` (Alameda),
    `redwood-city` and `san-mateo` (San Mateo County), in the same form as
    Sunnyvale (#116), alphabetical among the cities, folders
    `output/<city>_2026-12-05`, one walkbike-routes export each. San Mateo uses
    `san_mateo_schools_2026-12-05b` (walkbike: the plain 12-05 one has no
    forecast layer).
  - A county with no hospital profile: its city pages link the statewide
    figures only, and the home page shows the county heading with no hospital
    line (`County.hospital` is optional in `site.load`). Pulling county
    profiles from CDPH EpiCenter is a separate step, left to the user.
  - `config/{berkeley,redwood_city,san_mateo}.yaml` gain a `prints:` city
    framing at zoom 13, centred on the middle of the 1st–99th percentile
    extent of the bike crashes inside the city limit (Sunnyvale's method).
  - `docs/forecasting_model.md`: the weight on a corner's own count is now
    "between about a tenth and a half of the way in the nine cities on the
    site". Fitted weights: Berkeley 0.34, Redwood City 0.15, San Mateo 0.09;
    the other six 0.195 to 0.505, so "a fifth" no longer held.
- Outputs made outside the repository (not in the snapshot, not for review):
  each city's ranking (fitted from main 8d0088e on the 2026-11-21 crash
  tables; the files walkbike's layers read), then `report --ranking --pdf` from
  this tree into the same folder.
- Verification:
  - `make check` | this tree | lint, mypy clean, 1024 passed | slow deselected | bsc-implementer-2
  - Site build from this tree with real outputs into a scratch folder: 28
    pages, the build's checks pass. The home page groups Berkeley under
    Alameda County and Redwood City and San Mateo under San Mateo County, with
    no hospital line for either; Berkeley's hospital section lists California
    only.
  - City prints, crashes in view: Berkeley 1,314 of 1,314; Redwood City 400 of
    429; San Mateo 239 of 239.
- Settled decisions (do not re-report):
  - Counties are listed in the order the file already used (not
    alphabetical); the home page follows the file.
  - All three are fitted alone with the full model (Berkeley 1,124, Redwood
    City 359, San Mateo 181 bike crashes at intersections, all over 100).
  - Berkeley's export has crash layers forecast and unusual only (no
    recorded); the site does not read crash_layers. Reported to walkbike.
- Known limitations and out of scope: no code change, so no new tests.

## Review, round 1 of 3

Loop `cities-2-1`. **Round 1 verdict — Accepted.**

No findings. The staged entries resolve to the intended city configs and dated school export paths, including San Mateo's `2026-12-05b` export. All three city framings load and produce zoom 13 print URLs. The documentation's nine-city count matches the catalog.

All 227 tests in `tests/test_config.py`, `tests/test_report.py` and `tests/test_site.py` passed from the snapshot. A nine-city build with synthetic fixtures passed the site's checks and verified the new county groupings, statewide-only hospital links for the three new city pages, and their city PDF and school destination links. The implementer's build and print checks supply the verification for real exports and framing coverage.

## Handoff, round 2

- What changed since round 1:
  - Menlo Park added (San Mateo County), in the same form, between Los Altos
    and Mountain View: folder `output/menlo_park_2026-12-05`, config gains a
    zoom-13 city framing centred the same way (city print: 298 of 298 crashes
    in view), export `menlo_park_schools_2026-12-05d/site` (10 maps).
  - Berkeley, Redwood City and San Mateo now point at walkbike's `05d`
    exports. walkbike found its earlier exports' recorded-crash layer read the
    wrong county file; `05d` limits that layer to each study's school areas
    plus 500 m (walkbike-routes PR #108). All four list crash_layers
    [forecast, recorded, unusual].
  - `docs/forecasting_model.md`: "ten cities"; Menlo Park's fitted weight is
    0.34, inside "about a tenth to a half".
- Verification:
  - `make check` | this tree | lint, mypy clean, 1024 passed | slow deselected | bsc-implementer-2
  - Real-data site build from this tree: 29 pages, the build's checks pass.
- Settled decisions: as in round 1.

## Review, round 2 of 3

Loop `cities-2-1`. **Round 2 verdict — Accepted.**

No findings. Menlo Park is in the expected catalog position under San Mateo County. Its print framing loads and produces the intended zoom 13 URL. All four school studies point to their respective `2026-12-05d` exports, and the forecasting documentation agrees with the ten-city catalog.

All 227 tests in `tests/test_config.py`, `tests/test_report.py` and `tests/test_site.py` passed from the snapshot. A ten-city synthetic build used the staged relative export paths and verified county grouping, statewide-only hospital links, city PDF links and school maps for the four added cities, with ten school maps for Menlo Park. The implementer's checks supply the verification of real export contents and print coverage.

## Handoff, loop `cities-2b-1`, round 1

- Implementer: bsc-implementer (pane wF:p1), carrying cities-2 on from
  bsc-implementer-2 at Geoff's request. Reply to bsc-implementer only.
- Base commit: origin/main `aac3945`. Snapshot:
  `/tmp/bsc-review/cities-2b-r1`. Limits: three rounds, 60 minutes.
- What changed since loop `cities-2-1` round 2:
  - Rebased onto current main. `site/cities.yaml` conflicted only where main
    had moved the existing cities' route exports to `*_2026-12-05`; main's
    paths are kept.
  - The four new cities (Berkeley, Menlo Park, Redwood City, San Mateo) have
    no `routes:` for now: their walkbike exports still carry wording main has
    since removed. They are published with the crash side only; the site
    already supports a city without routes (no routes button or section).
    Routes return in a later change once walkbike rebuilds those exports.
  - The counties, folders, print framings and documentation are as
    accepted in round 2.
- Verification:
  - `make check` | this tree | lint, mypy clean, 1026 passed | slow deselected | bsc-implementer
  - The four cities' maps and PDFs reprinted from this tree with `--offline
    --pdf`; crash counts unchanged from the earlier print.
  - Real-data site build from this tree: 29 pages, the build's checks pass;
    the four new city pages have no routes section or button; no page has
    "Made with" or "Listed by bike-safety-ca". UI audit of the home page,
    Berkeley, San Mateo and Berkeley's crash map at 390 and 1280 px: no
    problems.
- Settled decisions: as in loop `cities-2-1`; crash side only for the four
  new cities is Geoff's decision.

## Review, loop `cities-2b-1`, round 1 of 3

**Round 1 verdict — Accepted.**

No findings. The staged catalog adds Berkeley, Menlo Park, Redwood City and San Mateo with the previously reviewed counties and print framings. The four entries omit routes as requested. The six existing cities still point to their seven December 5 exports. The forecasting documentation matches the ten-city catalog.

All 228 tests in `tests/test_config.py`, `tests/test_report.py` and `tests/test_site.py` passed from the snapshot. A ten-city synthetic build verified county grouping, statewide hospital links, crash maps, model sections and PDFs for the four additions, along with the absence of route links on those pages and the publication of all seven existing route studies. The implementer's checks verify the real exports and print coverage.
