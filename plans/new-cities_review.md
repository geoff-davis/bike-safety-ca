# Review: new-cities

Adds Cupertino and Sunnyvale to the site, with walkbike-routes' school route
studies for each.

## Current state

- Status: ready for reviewer
- Next action: bsc-reviewer reviews round 1
- Base commit: `8d0088e`; snapshot: `/tmp/bsc-review/new-cities-r1/`
- Open findings: none
- Decisions needed from the user: none (the user chose to add both cities)

## Loop

- Loop ID and round: `new-cities-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer-2` (Claude), pane `wF:p4`, worktree `/home/geoff/Projects/personal/bike-safety-ca-new-cities`
- Reviewer: `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): see the send time + 60 min, written in the request

## Handoff, round 1

- Tier: Small (configuration only; no code change)
- Intended behavior and acceptance criteria:
  - `site/cities.yaml` lists Cupertino (first, alphabetical) and Sunnyvale
    (last), in Santa Clara County, in the same form as Mountain View: folder
    `output/<city>_2026-12-04`, `files`/`summary` names, `config`, and one
    walkbike-routes export each (`cupertino_schools_2026-12-04/site`, 13 maps;
    `sunnyvale_schools_2026-12-04/site`, 11 maps).
  - `config/cupertino.yaml` and `config/sunnyvale.yaml` gain a `prints:` city
    framing at zoom 13, like the other cities. Cupertino's centre is the middle
    of its city limit's bounding box; Sunnyvale's is the middle of its bike
    crashes' 1st–99th percentile extent, because the city limit's box includes
    empty bayland and the box centre left 118 of 535 crashes out of the print.
  - `docs/forecasting_model.md`: "the four cities on the site" becomes six.
    The stated range (a fifth to a half of the way to a corner's own count)
    still holds: the fitted weights are about 0.22 (Sunnyvale) and 0.25
    (Cupertino), inside the other four's 0.195 to 0.505.
- Outputs made outside the repository (not in the snapshot, not for review):
  each city's ranking (fitted from main 8d0088e on the 2026-11-21 crash tables,
  the same vintage as the published cities; the files walkbike's route layers
  read), then `report` with `--ranking` and `--pdf` from this tree into the
  same folder: summaries, crash map, top corners, PDFs.
- Verification:
  - `make check` | this tree | lint, mypy clean, 1023 passed | slow deselected | bsc-implementer-2
  - Site build from this tree with real outputs, into a scratch folder: 25
    pages, the build's own checks pass (including each crash map's count
    against its summary). Both city pages show hospital links, crash map,
    risky intersections, unusual corners (Sunnyvale 18, Cupertino 9) and the
    route study.
  - City prints, crashes in view: Sunnyvale 514 of 535, Cupertino 291 of 291
    (published cities: Mountain View 482 of 489, Palo Alto 479 of 487, Los
    Altos 163 of 166).
- Settled decisions (do not re-report):
  - Both cities are fitted alone (each has over 100 bike crashes at
    intersections: Sunnyvale 368, Cupertino 183), like Mountain View and Palo
    Alto, so the full model is used, not the blend.
  - The config comments still call them test cities for the ranking, as
    Mountain View's and Palo Alto's do.
- Known limitations and out of scope: no code change, so no new tests.

## Review, round 1 of 3

Loop `new-cities-1`. **Round 1 verdict — Accepted.**

No findings. Both city entries point to their respective Santa Clara County configs and school export paths, and each config loads a crash map framing at zoom 13. The documentation now gives the same city count as the catalog.

All 227 tests in `tests/test_config.py`, `tests/test_report.py` and `tests/test_site.py` passed from the snapshot. A six-city build using the staged catalog with paths pointed to synthetic fixtures passed the site's checks and published the two new city pages, their city PDFs, and 13 and 11 school destination maps. The implementer's build and print checks supply the verification for the real exports and framing coverage.
